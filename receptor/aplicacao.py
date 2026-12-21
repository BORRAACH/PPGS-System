"""As quatro chamadas que o site pode fazer:

  GET  /api/loja       cardápio, horários e se os pedidos estão abertos
  POST /api/entrega    a pizzaria entrega neste endereço? por quanto?
  POST /api/pedidos    entrega ou retirada
  POST /api/reservas   reserva de mesa

Não existe chamada que leia pedidos ou reservas: nada do que entra por aqui
pode ser consultado por aqui. O endereço da consulta vai no corpo, e não na URL,
para não ficar em registro nenhum pelo caminho; aqui ele não é guardado.

Um erro responde {"erro": <código>}, que o site traduz. A ordem das
verificações vai da mais barata para a mais cara, e a contra robôs é a última:
ela só pode ser usada uma vez, e o cliente que precisa corrigir o pedido (item
que acabou, preço que mudou) ainda vai precisar dela."""

import json
import os
import re
import threading
import time
from datetime import datetime

from receptor import agenda, conta, contrato
from receptor.caixa import Cheia, ChaveRepetida, caixa_de_pedidos, caixa_de_reservas
from receptor.entrega import ENTREGA, NAO_ENTREGA, Mapa
from receptor.limites import MINUTO, Limite, origem_da_conexao
from receptor.robos import SemResposta

MAX_CORPO = 64 * 1024
# O PPGS System publica a loja a cada minuto enquanto está aberto. Passado
# disto, não há ninguém para ver o pedido, e ele não entra.
SISTEMA_ABERTO_S = 180

# Muitos celulares saem pela mesma conexão da operadora: por conexão, o limite
# precisa caber uma mesa cheia de amigos pedindo junto.
_POR_CONEXAO = (20, 10 * MINUTO)
# A consulta se repete a cada endereço corrigido, e não passa pela contra robôs.
_CONSULTAS = (120, 10 * MINUTO)
_POR_TELEFONE = (5, 60 * MINUTO)
_NO_TOTAL = (60, 10 * MINUTO)

_STATUS = {
    200: "200 OK", 201: "201 Created", 204: "204 No Content", 400: "400 Bad Request", 403: "403 Forbidden",
    404: "404 Not Found", 405: "405 Method Not Allowed", 409: "409 Conflict", 413: "413 Content Too Large",
    415: "415 Unsupported Media Type", 429: "429 Too Many Requests", 500: "500 Internal Server Error",
    503: "503 Service Unavailable",
}


class Recusa(Exception):
    def __init__(self, status, erro, espera=0, **dados):
        super().__init__(erro)
        self.status, self.espera, self.corpo = status, espera, {"erro": erro, **dados}


class _Publicado:
    """Um documento do PPGS System, relido só quando o arquivo muda."""

    def __init__(self, caminho, preparar=lambda documento: documento):
        self._caminho, self._preparar = caminho, preparar
        self._lido = (None, None)

    def ler(self):
        """(documento, quando foi publicado)."""
        try:
            estado = os.stat(self._caminho)
            versao = (estado.st_mtime_ns, estado.st_size)
            atual, documento = self._lido
            if versao != atual:
                with open(self._caminho, encoding="utf-8") as arquivo:
                    documento = self._preparar(json.load(arquivo))
                self._lido = (versao, documento)
        except (OSError, ValueError, KeyError, TypeError):
            raise Recusa(503, "sem_loja") from None
        return documento, estado.st_mtime


class Aplicacao:
    def __init__(self, pasta, configuracao, robos, agora=datetime.now, registrar=print):
        self._loja = _Publicado(os.path.join(pasta, "publicado", "loja.json"))
        self._mapa = _Publicado(os.path.join(pasta, "publicado", "entrega.json"), Mapa)
        self._pedidos, self._reservas = caixa_de_pedidos(pasta), caixa_de_reservas(pasta)
        self._origens, self._chave_site = configuracao["origens"], configuracao["chaveSite"]
        self._robos, self._agora, self._registrar = robos, agora, registrar
        self._por_conexao, self._por_telefone = Limite(*_POR_CONEXAO), Limite(*_POR_TELEFONE)
        self._no_total, self._consultas = Limite(*_NO_TOTAL), Limite(*_CONSULTAS)
        self._trava = threading.Lock()

    # --- HTTP ---

    def __call__(self, ambiente, iniciar):
        origem = ambiente.get("HTTP_ORIGIN", "")
        espera = 0
        try:
            status, corpo = self._atender(ambiente, origem)
        except Recusa as recusa:
            status, corpo, espera = recusa.status, recusa.corpo, recusa.espera
            self._registrar(f"[receptor] {ambiente.get('PATH_INFO', '')[:40]!r}: {status} {corpo['erro']}")
        except Exception as erro:  # o detalhe fica no log, nunca na resposta
            self._registrar(f"[receptor] Erro inesperado: {type(erro).__name__}: {erro}")
            status, corpo = 500, {"erro": "interno"}

        dados = b"" if corpo is None else json.dumps(corpo, ensure_ascii=False).encode()
        cabecalhos = [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Content-Length", str(len(dados))),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
            ("Vary", "Origin"),
        ]
        if origem in self._origens:
            cabecalhos += [
                ("Access-Control-Allow-Origin", origem),
                ("Access-Control-Allow-Methods", "GET, POST"),
                ("Access-Control-Allow-Headers", "Content-Type"),
                ("Access-Control-Max-Age", "600"),
            ]
        if espera:
            cabecalhos.append(("Retry-After", str(espera)))
        iniciar(_STATUS[status], cabecalhos)
        return [dados]

    def _atender(self, ambiente, origem):
        caminho, metodo = ambiente.get("PATH_INFO", ""), ambiente.get("REQUEST_METHOD", "")
        rotas = {
            "/api/loja": ("GET", self._ler_loja),
            "/api/entrega": ("POST", self._consultar_entrega),
            "/api/pedidos": ("POST", self._receber_pedido),
            "/api/reservas": ("POST", self._receber_reserva),
        }
        if caminho not in rotas:
            raise Recusa(404, "caminho")
        esperado, tratar = rotas[caminho]
        if metodo == "OPTIONS" and origem in self._origens:
            return 204, None
        if metodo != esperado:
            raise Recusa(405, "metodo")
        if metodo == "GET":
            return tratar()
        # Outro site aberto no celular do cliente não pode enviar por ele.
        if origem not in self._origens:
            raise Recusa(403, "origem")
        return tratar(self._corpo(ambiente), self._conexao(ambiente))

    @staticmethod
    def _corpo(ambiente):
        if ambiente.get("CONTENT_TYPE", "").split(";")[0].strip().lower() != "application/json":
            raise Recusa(415, "formato")
        try:
            tamanho = int(ambiente.get("CONTENT_LENGTH") or 0)
        except ValueError:
            raise Recusa(400, "formato") from None
        if not 0 < tamanho <= MAX_CORPO:
            raise Recusa(413 if tamanho > 0 else 400, "tamanho")
        try:
            return json.loads(ambiente["wsgi.input"].read(tamanho))
        except (ValueError, RecursionError):
            raise Recusa(400, "formato") from None

    @staticmethod
    def _conexao(ambiente):
        # Só o túnel, nesta mesma máquina, fala com o receptor, e é ele quem
        # repassa este cabeçalho, escrito pela Cloudflare.
        return origem_da_conexao(ambiente.get("HTTP_CF_CONNECTING_IP") or ambiente.get("REMOTE_ADDR", ""))

    # --- a loja publicada ---

    def _loja_atual(self):
        """(documento, o PPGS System está aberto)."""
        loja, publicado_em = self._loja.ler()
        return loja, time.time() - publicado_em < SISTEMA_ABERTO_S

    def _avaliar_entrega(self, endereco):
        mapa, _ = self._mapa.ler()
        return mapa.avaliar(endereco)

    def _ler_loja(self):
        loja, sistema_aberto = self._loja_atual()
        return 200, {
            **loja,
            "recebendoPedidos": bool(loja["aceitaPedidos"] and sistema_aberto),
            "chaveVerificacao": self._chave_site,
        }

    # --- envios ---

    def _abrir_envelope(self, bruto, ler):
        try:
            chave, verificacao = contrato.envelope(bruto)
            return chave, verificacao, ler(bruto)
        except contrato.ForaDoContrato as motivo:
            raise Recusa(400, "contrato", motivo=str(motivo)) from None

    def _limitar(self, limite, chave):
        espera = limite.espera(chave)
        if espera:
            raise Recusa(429, "muitos_envios", espera=espera)

    def _ja_recebido(self, caixa, chave, conteudo):
        try:
            return caixa.ja_recebido(chave, conteudo)
        except ChaveRepetida:
            raise Recusa(409, "chave_repetida") from None

    def _verificar_e_guardar(self, caixa, acao, chave, verificacao, conteudo, extras):
        try:
            caixa.confere_espaco()
            if not self._robos.confere(verificacao, acao):
                raise Recusa(403, "verificacao")
            # Um de cada vez: o celular pode repetir o envio enquanto o primeiro
            # ainda está na verificação, e a repetição não pode gastar o limite
            # do cliente.
            with self._trava:
                registro = self._ja_recebido(caixa, chave, conteudo)
                if registro is not None:
                    return registro
                # Só contam aqui os envios de gente: um robô não gasta o limite
                # dos outros.
                self._limitar(self._por_telefone, re.sub(r"[^0-9]", "", conteudo["cliente"]["telefone"])[-11:])
                self._limitar(self._no_total, "")
                registro = caixa.guardar(chave, conteudo, extras)
        except SemResposta as erro:
            self._registrar(f"[receptor] A verificação contra robôs não respondeu: {erro}")
            raise Recusa(503, "verificacao_fora") from None
        except Cheia:
            raise Recusa(503, "cheio") from None
        self._registrar(f"[receptor] {acao} {registro['codigo']} recebido")
        return registro

    def _consultar_entrega(self, bruto, conexao):
        self._limitar(self._consultas, conexao)
        try:
            endereco = contrato.consulta_de_entrega(bruto)
        except contrato.ForaDoContrato as motivo:
            raise Recusa(400, "contrato", motivo=str(motivo)) from None
        _, sistema_aberto = self._loja_atual()
        if not sistema_aberto:
            raise Recusa(503, "sistema_fechado")
        avaliada = self._avaliar_entrega(endereco)
        # A probabilidade e o motivo são conversa interna da pizzaria.
        return 200, {campo: avaliada[campo] for campo in ("situacao", "taxa", "bairro")}

    def _receber_pedido(self, bruto, conexao):
        chave, verificacao, pedido = self._abrir_envelope(bruto, contrato.pedido)
        repetido = self._ja_recebido(self._pedidos, chave, pedido)
        if repetido is not None:
            return 200, _confirmacao_do_pedido(repetido)
        self._limitar(self._por_conexao, conexao)

        loja, sistema_aberto = self._loja_atual()
        if not sistema_aberto:
            raise Recusa(503, "sistema_fechado")
        if not loja["aceitaPedidos"]:
            raise Recusa(409, "pausado")
        if not agenda.aberta(loja["horarios"], self._agora()):
            raise Recusa(409, "fechado")
        taxa = 0
        if pedido["tipo"] == "entrega":
            entrega = self._avaliar_entrega(pedido["endereco"])
            if entrega["situacao"] == NAO_ENTREGA:
                raise Recusa(409, "fora_da_area")
            taxa = entrega["taxa"] if entrega["situacao"] == ENTREGA else None
        try:
            calculado = conta.calcular(pedido, loja, taxa)
        except conta.Indisponivel as erro:
            raise Recusa(409, "item_indisponivel", item=erro.nome) from None
        if pedido["tipo"] == "entrega" and calculado["subtotal"] < loja["pedidoMinimo"]:
            raise Recusa(409, "abaixo_do_minimo", minimo=loja["pedidoMinimo"])
        valores = {campo: calculado[campo] for campo in ("subtotal", "desconto", "combo", "taxa", "total")}
        if calculado["total"] != pedido["totalVisto"]:
            # O cliente confirma o valor certo antes, em vez de descobrir na porta.
            raise Recusa(409, "total_mudou", **valores)

        registro = self._verificar_e_guardar(
            self._pedidos, "pedido", chave, verificacao, pedido,
            {"pedido": pedido, "valores": valores, "itensVistos": _itens_vistos(calculado["linhas"])},
        )
        return 201, _confirmacao_do_pedido(registro)

    def _receber_reserva(self, bruto, conexao):
        chave, verificacao, reserva = self._abrir_envelope(bruto, contrato.reserva)
        repetida = self._ja_recebido(self._reservas, chave, reserva)
        if repetida is not None:
            return 200, {"codigo": repetida["codigo"]}
        self._limitar(self._por_conexao, conexao)

        # Com o PPGS System fechado a reserva entra do mesmo jeito: ela é para
        # depois, e só vale quando um atendente confirma pelo WhatsApp.
        loja, _ = self._loja_atual()
        if not loja["aceitaReservas"]:
            raise Recusa(409, "pausado")
        problema = agenda.problema_da_reserva(reserva, loja, self._agora())
        if problema:
            raise Recusa(409, f"reserva_{problema}")
        registro = self._verificar_e_guardar(
            self._reservas, "reserva", chave, verificacao, reserva, {"reserva": reserva},
        )
        return 201, {"codigo": registro["codigo"]}


def _itens_vistos(linhas):
    """Como o cliente viu cada item. Serve se ele sair do cardápio antes de o
    atendente abrir o pedido."""
    vistos = []
    for linha in linhas:
        partes = [linha["pedido"]]
        if linha["borda"]:
            partes.append(linha["borda"]["nome"])
        partes += [f"+ {a['nome']}" + (f" ({a['sabor']})" if a["sabor"] else "") for a in linha["adicionais"]]
        vistos.append({"texto": ", ".join(partes), "observacao": linha["observacao"], "valor": linha["valor"]})
    return vistos


def _confirmacao_do_pedido(registro):
    """`taxa` None: a confirmar com o atendente, e fora do total."""
    valores = registro.get("valores") or {}
    return {"codigo": registro["codigo"], "total": valores.get("total", 0), "taxa": valores.get("taxa")}

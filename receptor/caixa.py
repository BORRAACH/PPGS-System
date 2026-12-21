"""A caixa de entrada em disco. Um envio é um arquivo:

  pedidos_web/<codigo>.json              esperando na tela "Pedidos do site"
  pedidos_web/{aprovados,descartados,recusados}/   já tratados pelo atendente
  pedidos_web/reservas/<codigo>.json     esperando o PPGS System levar à agenda
  pedidos_web/reservas/importadas/       só o recibo, sem dados do cliente

REPETIÇÃO. O código sai da chave que o site sorteia para cada tentativa. Se a
resposta se perder e o celular mandar de novo, a mesma chave leva ao mesmo
código, e o arquivo que já está lá responde por ele, sem pedido em dobro. Não
há índice para ficar fora de sincronia: os arquivos são o índice.

PRAZO. Depois de DIAS_GUARDADOS o envio é apagado, tratado ou não: guardar
dado pessoal sem uso é um risco sem retorno."""

import hashlib
import json
import os
import re
import threading
import time
from datetime import datetime

DIAS_GUARDADOS = 30
MAX_ESPERANDO = 100

# Sem 0/O, 1/I/L: o código é lido em voz alta e digitado.
_ALFABETO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CODIGO = re.compile(r"[A-Z0-9]{5}")
# A reserva sempre começa com R, e o pedido nunca: dá para saber pelo código.
_INICIO_RESERVA = "R"


class Cheia(Exception):
    """Há envios demais esperando o atendente."""


class ChaveRepetida(Exception):
    """A mesma chave chegou com outro conteúdo."""


def codigo_valido(codigo):
    return isinstance(codigo, str) and CODIGO.fullmatch(codigo) is not None


def escrever(caminho, registro):
    """Grava de uma vez: nunca fica um .json pela metade, e o que foi
    confirmado ao cliente já está no disco."""
    os.makedirs(os.path.dirname(caminho), mode=0o700, exist_ok=True)
    temporario = f"{caminho}.{threading.get_ident()}.tmp"
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump(registro, arquivo, ensure_ascii=False)
        arquivo.flush()
        os.fsync(arquivo.fileno())
    os.replace(temporario, caminho)


def ler(caminho):
    """O dicionário gravado, {} se ilegível, None se não existe."""
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            registro = json.load(arquivo)
    except FileNotFoundError:
        return None
    except (OSError, ValueError, RecursionError):
        return {}
    return registro if isinstance(registro, dict) else {}


def codigos(pasta):
    try:
        nomes = os.listdir(pasta)
    except FileNotFoundError:
        return []
    return [nome[:-5] for nome in nomes if nome.endswith(".json") and codigo_valido(nome[:-5])]


def _resumo(conteudo):
    return hashlib.sha256(json.dumps(conteudo, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


class Caixa:
    def __init__(self, pasta, inicio_reserva=False, tratados=()):
        self.pasta = pasta
        self._reserva = inicio_reserva
        self._tratados = tratados
        self._trava = threading.Lock()

    def _codigo(self, chave, tentativa):
        numero = int.from_bytes(hashlib.sha256(f"{chave}:{tentativa}".encode()).digest()[:8], "big")
        letras = []
        for _ in range(5):
            numero, resto = divmod(numero, len(_ALFABETO))
            letras.append(_ALFABETO[resto])
        if self._reserva:
            letras[0] = _INICIO_RESERVA
        elif letras[0] == _INICIO_RESERVA:
            letras[0] = "S"
        return "".join(letras)

    def _existente(self, codigo):
        # Primeiro a espera, depois os tratados: é o sentido em que o arquivo
        # anda, então ele não escapa se for movido no meio da procura.
        for subpasta in ("", *self._tratados):
            registro = ler(os.path.join(self.pasta, subpasta, f"{codigo}.json"))
            if registro is not None:
                return registro
        return None

    def _procurar(self, chave, resumo):
        """(registro já gravado com esta chave ou None, código a usar)."""
        tentativa = 0
        while True:
            codigo = self._codigo(chave, tentativa)
            registro = self._existente(codigo)
            if registro is None:
                return None, codigo
            if registro.get("chave") == chave:
                if registro.get("resumo") != resumo:
                    raise ChaveRepetida
                return registro, codigo
            tentativa += 1

    def ja_recebido(self, chave, conteudo):
        """O registro de um envio que já entrou, ou None."""
        return self._procurar(chave, _resumo(conteudo))[0]

    def confere_espaco(self):
        if len(codigos(self.pasta)) >= MAX_ESPERANDO:
            raise Cheia

    def guardar(self, chave, conteudo, extras):
        """Grava e devolve o registro. Dois envios iguais ao mesmo tempo dão no
        mesmo registro."""
        resumo = _resumo(conteudo)
        with self._trava:
            registro, codigo = self._procurar(chave, resumo)
            if registro is not None:
                return registro
            self.confere_espaco()
            registro = {
                "codigo": codigo,
                "criadoEm": datetime.now().isoformat(timespec="seconds"),
                "chave": chave,
                "resumo": resumo,
                **extras,
            }
            escrever(os.path.join(self.pasta, f"{codigo}.json"), registro)
            return registro


def caixa_de_pedidos(pasta):
    return Caixa(pasta, tratados=("aprovados", "descartados", "recusados"))


def caixa_de_reservas(pasta):
    return Caixa(os.path.join(pasta, "reservas"), inicio_reserva=True, tratados=("importadas",))


def apagar_antigos(pasta, agora=None):
    """Apaga o que passou do prazo e devolve quantos foram. Só mexe nos
    arquivos da própria caixa, pelo nome."""
    limite = (agora or time.time()) - DIAS_GUARDADOS * 86_400
    apagados = 0
    for subpasta in ("", "aprovados", "descartados", "recusados", "reservas", os.path.join("reservas", "importadas")):
        for codigo in codigos(os.path.join(pasta, subpasta)):
            caminho = os.path.join(pasta, subpasta, f"{codigo}.json")
            try:
                # Mover de pasta não muda a data: é sempre a da chegada.
                if os.path.getmtime(caminho) < limite:
                    os.remove(caminho)
                    apagados += 1
            except OSError:
                continue
    return apagados

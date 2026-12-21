"""O que chegou do site, do arquivo que o receptor deixou até virar comanda.

O receptor (ver receptor/__init__.py) é outro processo. Ele grava cada envio em
pedidos_web/ e este serviço olha a pasta a cada INTERVALO_MS. Não há rede entre
os dois: um pedido gravado é visto mesmo que este programa abra só depois.

O pedido do site NÃO vira comanda sozinho. O caminho dele:

  recebido   -> pedidos_web/<codigo>.json, esperando na tela "Pedidos do site";
  em revisão -> "Revisar" cria um rascunho com o pedido e abre a Entrega ou o
                Balcão. O pedido CONTINUA na lista;
  aprovado   -> a comanda foi impressa ou lançada, ou virou mesa: o arquivo vai
                para aprovados/ (ver concluirRascunho);
  descartado -> o atendente recusou: vai para descartados/;
  recusado   -> não cumpre o contrato (ver receptor/contrato.py): vai para
                recusados/ com o motivo, que aparece na tela.

"Em revisão" não é gravado em lugar nenhum: é existir um rascunho deste pedido.
Descartar o rascunho devolve o pedido à lista sozinho, e não há como um pedido
sumir sem ter virado comanda.

As reservas não passam por aqui: vão direto para a agenda, que é de todas as
máquinas (ver controllers/reservasController.py).

O receptor já conferiu tudo, mas é ele que a internet alcança. Por isso o
contrato e a conta são refeitos aqui, com o cardápio desta máquina."""

import os
import re
import time

from PyQt6.QtCore import QObject, QTimer, pyqtSignal, pyqtSlot

from Config import caminhos as _caminhos
from Config.logConfig import protegido
from receptor import caixa, conta, contrato
from receptor.entrega import ENTREGA, NAO_ENTREGA, Mapa
from receptor.texto import brl, limpar
from services import areaEntrega, avisoSonoro, lojaSite, rascunhosPedido
from services.buscaCardapio import normalizar
from services.receptorProcesso import ReceptorProcesso
from services.rede import taxasBairro

INTERVALO_MS = 3_000
PUBLICAR_MS = 60_000
# O receptor dá sinal de vida a cada 30 s.
RECEPTOR_PARADO_S = 90

# O site não pergunta se o cartão é de crédito ou débito: a observação avisa.
_FORMA_PAGAMENTO = {"pix": "Pix", "dinheiro": "Dinheiro", "cartao": "Crédito"}
_ROTULO_TIPO = {"entrega": "Entrega", "retirada": "Retirada"}


def _troco_para_formulario(texto):
    """"100" -> "R$ 100,00"; texto livre ("sem troco") fica como veio."""
    valor = lojaSite.centavos(texto) if re.search(r"[0-9]", texto) else None
    return texto if valor is None else brl(valor)


def _valores(bruto):
    """Os valores que o cliente aceitou, ou {} se o arquivo não os tem."""
    if not isinstance(bruto, dict):
        return {}
    campos = ("subtotal", "desconto", "total")
    # Taxa None: a confirmar.
    if any(type(bruto.get(c)) is not int or not 0 <= bruto[c] <= contrato.MAX_CENTAVOS
           for c in (*campos, *(["taxa"] if bruto.get("taxa") is not None else []))):
        return {}
    return {**{c: bruto[c] for c in campos}, "taxa": bruto.get("taxa")}


def _mapa():
    return Mapa(areaEntrega.montar(lojaSite.ajustes()["cidades"]))


_POR_QUE_CONFIRMAR = {
    "sem_taxa": "ainda não tem taxa",
    "pouco_provavel": "tem taxa, mas vem sendo recusado",
    "bairro_desconhecido": "não é um bairro conhecido",
    "rua_em_outro_bairro": "não parece ser o bairro desta rua",
    "outra_cidade": "fica em outra cidade e ainda não tem taxa",
}


def _aviso_da_entrega(avaliada):
    chance = avaliada["probabilidade"]
    chance = "" if chance is None else f" (chance de entregarmos: {round(chance * 100)}%)"
    if avaliada["situacao"] == NAO_ENTREGA:
        return f"{avaliada['bairro']} está fora da área de entrega{chance}"
    return (f"Taxa a confirmar: {avaliada['bairro']} {_POR_QUE_CONFIRMAR[avaliada['motivo']]}{chance}. "
            "Combine com o cliente no WhatsApp antes de imprimir")


def _linhas_vistas(brutas):
    """Os itens como o cliente viu, para quando um deles saiu do cardápio."""
    linhas = []
    for bruta in brutas if isinstance(brutas, list) else []:
        texto, observacao, valor = (bruta.get(c) if isinstance(bruta, dict) else None
                                    for c in ("texto", "observacao", "valor"))
        if isinstance(texto, str) and isinstance(valor, str) and lojaSite.centavos(valor) is not None:
            linhas.append({
                "pedido": limpar(texto[:600])[:300], "observacao": limpar(str(observacao or "")[:400]),
                "valor": brl(lojaSite.centavos(valor)), "borda": None, "adicionais": [],
            })
    return linhas[:contrato.MAX_UNIDADES]


def _conferir(registro, loja, mapa):
    """{"linhas", "desconto", "combo", "taxa", "total", "avisos"} segundo o
    cardápio e as taxas desta máquina. Sem avisos, o cliente viu exatamente o que
    o sistema cobraria. Taxa None: falta o atendente dizer."""
    pedido, vistos, avisos = registro["pedido"], registro["valores"], []
    nomes = {i["codigo"]: i["nome"] for itens in loja["cardapio"].values() for i in itens}
    usados = {c for i in pedido["itens"]
              for c in (i["codigo"], i["metade"], i["borda"], *(a["codigo"] for a in i["adicionais"])) if c}
    avisos += [f"{nomes.get(c, c)} está marcado como esgotado" for c in sorted(usados & set(loja["esgotados"]))]
    # O aviso basta: o item esgotado ainda precisa aparecer no formulário.
    loja = {**loja, "esgotados": []}

    taxa = 0
    if pedido["tipo"] == "entrega":
        avaliada = mapa.avaliar(pedido["endereco"])
        taxa = avaliada["taxa"]
        if avaliada["situacao"] != ENTREGA:
            avisos.append(_aviso_da_entrega(avaliada))
            # O cliente já tinha uma taxa certa: ela é um bom ponto de partida.
            taxa = vistos.get("taxa")
    try:
        conferido = conta.calcular(pedido, loja, taxa)
    except conta.Indisponivel as erro:
        avisos.append(f"{erro.nome} saiu do cardápio: os itens e preços são os que o cliente viu")
        linhas = registro["linhasVistas"]
        conferido = {"linhas": linhas, "desconto": 0, "combo": "", "comboAmbiguo": False, "taxa": 0, "total": 0, **vistos}
    if conferido["comboAmbiguo"]:
        avisos.append("Mais de um combo serve para este pedido: escolha ao revisar. O cliente viu o preço sem combo")
    visto = vistos.get("total", pedido["totalVisto"])
    if pedido["tipo"] == "entrega" and taxa is not None and vistos and vistos["taxa"] is None:
        avisos.append(f"O cliente ainda não sabe a taxa, que agora é {brl(taxa)}: "
                      f"confirme com ele o total de {brl(conferido['total'])}")
    elif conferido["total"] != visto:
        avisos.append(f"O cliente viu o total de {brl(visto)}; o calculado aqui é {brl(conferido['total'])}")
    return {**conferido, "avisos": avisos}


def rascunho_do_pedido(registro, loja, mapa):
    """O pedido do site no formato de services/rascunhosPedido.salvar, que é o
    que Entrega e Balcão já sabem abrir."""
    pedido, conferido = registro["pedido"], _conferir(registro, loja, mapa)

    # O código vai na observação para o atendente casar com a mensagem do WhatsApp.
    observacoes = [f"Pedido do site #{registro['codigo']}"]
    if pedido["observacoes"]:
        observacoes.append(pedido["observacoes"])
    if pedido["pagamento"] == "cartao":
        observacoes.append("Cartão: crédito ou débito?")

    dados = {
        "cliente": pedido["cliente"]["nome"],
        "telefone": pedido["cliente"]["telefone"],
        "itens": conferido["linhas"],
        "formaPagamento": _FORMA_PAGAMENTO[pedido["pagamento"]],
        "troco": _troco_para_formulario(pedido["troco"]),
        "statusPagamento": "NP",
    }
    if pedido["tipo"] == "entrega":
        endereco = pedido["endereco"]
        # Também na observação: o campo de endereço perde os dois quando a
        # validação não responde (sem internet, por exemplo).
        observacoes.append(" - ".join(filter(None, (endereco["cep"] and f"CEP {endereco['cep']}", endereco["cidade"]))))
        dados.update({
            "endereco": endereco["logradouro"],
            "numero": endereco["numero"],
            "complemento": endereco["complemento"],
            "bairro": endereco["bairro"],
            "cep": endereco["cep"],
            "cidade": endereco["cidade"],
            # Vazia, a Entrega pergunta antes de imprimir.
            "taxaEntrega": "" if conferido["taxa"] is None else brl(conferido["taxa"]),
        })
    dados["observacaoGeral"] = " | ".join(observacoes)
    return {
        "tipo": "Entrega" if pedido["tipo"] == "entrega" else "Balcão",
        "copias": 2 if pedido["tipo"] == "entrega" else 1,
        "dados": dados,
        "pedidoSite": registro["codigo"],
    }


def _resumo_do_bairro(bairro):
    if bairro["nunca"]:
        return "não entrega"
    partes = [f"chance {round(bairro['probabilidade'] * 100)}%"]
    if bairro["minutos"] is not None:
        partes.append(f"{bairro['minutos']:.0f} min")
    if bairro["situacao"] == ENTREGA:
        partes.append(f"taxa {brl(bairro['taxa'])}")
    else:
        partes.append("não entrega" if bairro["situacao"] == NAO_ENTREGA else "taxa a confirmar")
    return ", ".join(partes)


def _agrupar(linhas):
    """"2x Calabresa (Grande), Borda Catupiry" a partir das linhas por unidade."""
    contagem = {}
    for linha in linhas:
        partes = [linha["pedido"]]
        if linha["borda"]:
            partes.append(linha["borda"]["nome"])
        partes += [f"+ {a['nome']}" + (f" ({a['sabor']})" if a["sabor"] else "") for a in linha["adicionais"]]
        if linha["observacao"]:
            partes.append(f"obs.: {linha['observacao']}")
        texto = ", ".join(partes)
        contagem[texto] = contagem.get(texto, 0) + 1
    return "\n".join(f"{quantos}x {texto}" for texto, quantos in contagem.items())


def resumir(registro, loja, mapa, em_revisao=False):
    """Linha da lista da tela: o que o atendente precisa ver antes de abrir."""
    pedido, conferido = registro["pedido"], _conferir(registro, loja, mapa)
    endereco = pedido["endereco"]
    total = brl(conferido["total"])
    if conferido["desconto"]:
        total += f" com o combo {conferido['combo']}" if conferido["combo"] else " com combo"
    if conferido["taxa"] is None:
        total += " + taxa a confirmar"
    return {
        "codigo": registro["codigo"],
        "criadoEm": registro["criadoEm"],
        "hora": registro["criadoEm"][11:16],
        "cliente": pedido["cliente"]["nome"],
        "telefone": pedido["cliente"]["telefone"],
        "tipo": _ROTULO_TIPO[pedido["tipo"]],
        "endereco": f"{endereco['logradouro']}, {endereco['numero']} - {endereco['bairro']}" if endereco else "",
        "bairro": endereco["bairro"] if endereco else "",
        "itens": _agrupar(conferido["linhas"]),
        "observacoes": pedido["observacoes"],
        "total": total,
        "avisos": conferido["avisos"],
        "emRevisao": em_revisao,
    }


class PedidosWebService(QObject):
    """Exposto à QML como `pedidosWebController`."""

    # Para o aviso na tela ("Chegou o pedido do site #AB2CD"), e "a lista ou o
    # estado do receptor mudou".
    chegou = pyqtSignal(str)
    pedidosMudaram = pyqtSignal()

    def __init__(self, pasta=None):
        super().__init__()
        self._pasta = pasta or _caminhos.dados("pedidos_web")
        self._reservas = None
        self._conhecidos = set()
        self._recebendo = None
        self._falhou_reserva = False
        self._timer = QTimer(self)
        self._timer.setInterval(INTERVALO_MS)
        self._timer.timeout.connect(self._olhar)
        self._timer_loja = QTimer(self)
        self._timer_loja.setInterval(PUBLICAR_MS)
        self._timer_loja.timeout.connect(self._publicar)
        self._estado_da_entrega = None
        self._receptor = ReceptorProcesso(self)
        self._receptor.mudou.connect(self.pedidosMudaram)

    # --- ciclo de vida ---

    def iniciar(self, reservas_controller):
        """Só faz algo na máquina que tem o receptor."""
        if not lojaSite.recebe_aqui():
            return
        self._reservas = reservas_controller
        self._publicar()
        self._timer.start()
        self._timer_loja.start()
        self._olhar()
        # Depois de publicar: ele já abre com o cardápio no lugar.
        self._receptor.iniciar()

    def encerrar(self):
        if self._timer.isActive():
            self._timer.stop()
            self._timer_loja.stop()
            lojaSite.retirar()
            self._receptor.encerrar()

    @protegido(None)
    def _publicar(self):
        areaEntrega.atualizar()
        self._estado_da_entrega = areaEntrega.estado()
        lojaSite.publicar()

    # --- o que chegou ---

    @protegido(None)
    def _olhar(self):
        # A taxa digitada por um atendente vale no site em segundos.
        if any(a is not b for a, b in zip(areaEntrega.estado(), self._estado_da_entrega or ())):
            self._publicar()
            self.pedidosMudaram.emit()
        codigos = set(caixa.codigos(self._pasta))
        novos = codigos - self._conhecidos
        mudou = codigos != self._conhecidos
        self._conhecidos = codigos
        avisos = [f"Chegou o pedido do site #{codigo}" for codigo in sorted(novos)]
        avisos += self._levar_reservas_para_a_agenda()
        if len(avisos) > 3:
            avisos = [f"Chegaram {len(avisos)} pedidos e reservas do site"]
        for aviso in avisos:
            self.chegou.emit(aviso)
        if avisos:
            avisoSonoro.tocar()
        recebendo = self.receptorNoAr()
        if mudou or recebendo != self._recebendo:
            self._recebendo = recebendo
            self.pedidosMudaram.emit()

    def _levar_reservas_para_a_agenda(self):
        pasta, avisos = os.path.join(self._pasta, "reservas"), []
        falhou = False
        for codigo in caixa.codigos(pasta):
            origem = os.path.join(pasta, f"{codigo}.json")
            registro = caixa.ler(origem) or {}
            try:
                reserva = contrato.reserva(registro.get("reserva"))
            except contrato.ForaDoContrato as erro:
                self._recusar(codigo, registro, registro.get("reserva"), str(erro))
                os.remove(origem)
                avisos.append(f"Chegou uma reserva que não pôde ser lida (#{codigo})")
                continue
            if self._reservas is None or not self._reservas.receberDoSite(codigo, reserva):
                # Fica na caixa: a próxima volta tenta de novo.
                falhou = True
                continue
            # Só o recibo, sem os dados do cliente: é o que faz o receptor
            # reconhecer um envio repetido.
            caixa.escrever(
                os.path.join(pasta, "importadas", f"{codigo}.json"),
                {campo: registro.get(campo) for campo in ("codigo", "criadoEm", "chave", "resumo")})
            os.remove(origem)
            avisos.append(f"Chegou a reserva #{codigo}, para {reserva['dia'][8:]}/{reserva['dia'][5:7]} às {reserva['hora']}")
        if falhou != self._falhou_reserva:
            self._falhou_reserva = falhou
            self.pedidosMudaram.emit()
        return avisos

    # --- armazenamento ---

    def _caminho(self, codigo, subpasta=""):
        return os.path.join(self._pasta, subpasta, f"{codigo}.json")

    def _recusar(self, codigo, registro, bruto, motivo):
        nome, telefone = contrato.contato(bruto)
        print(f"[pedidosWeb] {codigo} recusado: {motivo}.")
        criado, chave, resumo = (registro.get(c) for c in ("criadoEm", "chave", "resumo"))
        caixa.escrever(self._caminho(codigo, "recusados"), {
            "codigo": codigo, "motivo": motivo, "cliente": nome, "telefone": telefone,
            "criadoEm": criado if isinstance(criado, str) else "", "chave": chave, "resumo": resumo,
        })

    def _ler(self, codigo):
        """O registro com o contrato conferido de novo. O que não servir vai
        para recusados/ em vez de esconder os outros da lista."""
        if not caixa.codigo_valido(codigo):
            return None
        registro = caixa.ler(self._caminho(codigo))
        if registro is None:
            return None
        try:
            pedido = contrato.pedido(registro.get("pedido"))
        except contrato.ForaDoContrato as erro:
            self._recusar(codigo, registro, registro.get("pedido"), str(erro))
            os.remove(self._caminho(codigo))
            return None
        criado = registro.get("criadoEm")
        return {
            "codigo": codigo, "criadoEm": limpar(criado[:40]) if isinstance(criado, str) else "", "pedido": pedido,
            "valores": _valores(registro.get("valores")), "linhasVistas": _linhas_vistas(registro.get("itensVistos")),
        }

    def _arquivar(self, codigo, subpasta, origem=""):
        if not caixa.codigo_valido(codigo) or not os.path.exists(self._caminho(codigo, origem)):
            return False
        os.makedirs(os.path.join(self._pasta, subpasta), exist_ok=True)
        os.replace(self._caminho(codigo, origem), self._caminho(codigo, subpasta))
        self._conhecidos.discard(codigo)
        self.pedidosMudaram.emit()
        return True

    # --- API para a QML ---

    @pyqtSlot(result=bool)
    def configurado(self):
        """Esta é a máquina que recebe os pedidos do site?"""
        return lojaSite.recebe_aqui()

    @pyqtSlot(result=bool)
    def receptorNoAr(self):
        try:
            sinal = os.path.getmtime(os.path.join(self._pasta, "publicado", "receptor.json"))
        except OSError:
            return False
        return time.time() - sinal < RECEPTOR_PARADO_S

    @pyqtSlot(result=str)
    def problema(self):
        """O que impede os pedidos de chegar, ou ""."""
        if not self.configurado():
            return ""
        if not self.receptorNoAr():
            return f"{self._receptor.erro or 'O receptor não está aberto nesta máquina.'} Enquanto isso o site não recebe pedidos."
        if self._falhou_reserva:
            return "Há reservas do site que não puderam ser gravadas na agenda. Reinicie o PPGS System."
        return ""

    @pyqtSlot(result=int)
    @protegido(0)
    def esperando(self):
        """Quantos precisam de um atendente: o número na barra lateral."""
        em_revisao = {r.get("pedidoSite") for r in rascunhosPedido.listar()}
        return len(set(caixa.codigos(self._pasta)) - em_revisao) + len(caixa.codigos(self._caminho_recusados()))

    def _caminho_recusados(self):
        return os.path.join(self._pasta, "recusados")

    @pyqtSlot(result="QVariantList")
    @protegido([])
    def listar(self):
        em_revisao = {r.get("pedidoSite") for r in rascunhosPedido.listar()}
        registros = [r for r in (self._ler(codigo) for codigo in caixa.codigos(self._pasta)) if r]
        if not registros:
            return []
        loja, mapa = lojaSite.montar(), _mapa()
        registros.sort(key=lambda r: (r["criadoEm"], r["codigo"]))
        return [resumir(r, loja, mapa, r["codigo"] in em_revisao) for r in registros]

    @pyqtSlot(result="QVariantList")
    @protegido([])
    def listarRecusados(self):
        """Os que não cumprem o contrato, com o contato que deu para ler: o
        cliente pode ter mandado a mensagem no WhatsApp."""
        registros = []
        for codigo in caixa.codigos(self._caminho_recusados()):
            registro = caixa.ler(self._caminho(codigo, "recusados")) or {}
            registros.append({
                campo: registro[campo] if isinstance(registro.get(campo), str) else ""
                for campo in ("motivo", "cliente", "telefone", "criadoEm")
            } | {"codigo": codigo})
        return sorted(registros, key=lambda r: (r["criadoEm"], r["codigo"]))

    @pyqtSlot(str, result="QVariantMap")
    @protegido({})
    def revisar(self, codigo):
        """{"tipo": "Entrega"|"Balcão", "rascunhoId"} para abrir o formulário.
        Reaproveita o rascunho de uma revisão já começada. Vazio se o pedido não
        existe mais ou o rascunho não pôde ser gravado."""
        registro = self._ler(codigo)
        if registro is None:
            return {}
        rascunho = next((r for r in rascunhosPedido.listar() if r.get("pedidoSite") == codigo), None)
        if rascunho is None:
            rascunho = rascunho_do_pedido(registro, lojaSite.montar(), _mapa())
            rascunho["id"] = rascunhosPedido.salvar(rascunho)
        return {"tipo": rascunho["tipo"], "rascunhoId": rascunho["id"]} if rascunho["id"] else {}

    @pyqtSlot(str, result=bool)
    @protegido(False)
    def concluirRascunho(self, id_rascunho):
        """Chamado pelas telas de venda quando o rascunho virou comanda ou mesa,
        ANTES de apagá-lo. Se ele veio do site, o pedido sai da lista. Para os
        outros rascunhos não faz nada."""
        rascunho = rascunhosPedido.obter(id_rascunho) or {}
        return self._arquivar(rascunho.get("pedidoSite"), "aprovados")

    @pyqtSlot(str, result=bool)
    @protegido(False)
    def descartar(self, codigo):
        return self._arquivar(codigo, "descartados")

    @pyqtSlot(str, result=bool)
    @protegido(False)
    def naoEntregamos(self, codigo):
        """Descarta o pedido e ensina ao site que este bairro foi recusado."""
        registro = self._ler(codigo)
        if registro is None or not registro["pedido"]["endereco"]:
            return False
        endereco = registro["pedido"]["endereco"]
        areaEntrega.registrar_recusa(taxasBairro.com_cidade(endereco["bairro"], endereco["cidade"]))
        lojaSite.publicar()
        return self._arquivar(codigo, "descartados")

    @pyqtSlot(str, result=bool)
    @protegido(False)
    def dispensarRecusado(self, codigo):
        return self._arquivar(codigo, "descartados", origem="recusados")

    # --- A loja no site ---

    @pyqtSlot(result="QVariantMap")
    @protegido({})
    def ajustesDaLoja(self):
        return lojaSite.ajustes()

    @pyqtSlot("QVariantMap", result=str)
    @protegido("Não foi possível salvar.")
    def salvarAjustesDaLoja(self, dados):
        """"" se salvou, ou o motivo. O que a tela não manda continua igual."""
        erro = lojaSite.salvar_ajustes({**lojaSite.ajustes(), **dados})
        if not erro:
            self.pedidosMudaram.emit()
        return erro

    @pyqtSlot(result="QVariantList")
    @protegido([])
    def itensDaLoja(self):
        """Tudo o que pode ser marcado como esgotado."""
        loja = lojaSite.montar()
        esgotados = set(loja["esgotados"])
        rotulos = {
            "pizzas": "Pizza", "bordas": "Borda", "adicionaisPizza": "Adicional de pizza", "lanches": "Lanche",
            "adicionaisLanche": "Adicional de lanche", "acai": "Açaí", "adicionaisAcai": "Adicional de açaí",
            "bebidas": "Bebida", "outros": "Outros",
        }
        return [
            {"codigo": i["codigo"], "nome": i["nome"], "grupo": rotulos[lista], "esgotado": i["codigo"] in esgotados}
            for lista, itens in loja["cardapio"].items() for i in itens
        ]

    @pyqtSlot(result="QVariantList")
    @protegido([])
    def bairrosDaLoja(self):
        """Todo bairro conhecido, com o que o site responde sobre ele."""
        return sorted(
            ({"nome": b["nome"], "nunca": b["nunca"], "resumo": _resumo_do_bairro(b)}
             for b in areaEntrega.bairros().values()),
            key=lambda b: normalizar(b["nome"]))

    @pyqtSlot(str, bool, result=bool)
    @protegido(False)
    def marcarNuncaEntregamos(self, bairro, nunca):
        return areaEntrega.marcar_nunca(bairro, nunca) and lojaSite.publicar()

    @pyqtSlot(str, bool, result=bool)
    @protegido(False)
    def marcarEsgotado(self, codigo, esgotado):
        return lojaSite.marcar_esgotado(codigo, esgotado)


pedidos_web = PedidosWebService()

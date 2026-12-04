"""Pedidos feitos no site, vindos do ppgs_server.

O site registra o pedido no ppgs_server e abre o WhatsApp do cliente. O
ppgs_server fica na nuvem e não alcança a rede local da pizzaria, então é este
serviço que busca a fila (conexão de saída): a cada INTERVALO_MS pergunta
`GET /api/fila`, guarda cada pedido novo em `pedidos_web/<codigo>.json` e só
então avisa o servidor (`POST /api/fila/<codigo>/ack`). Se o app cair entre uma
coisa e outra, o pedido volta na próxima consulta e não é gravado duas vezes.

O pedido do site NÃO vira comanda sozinho: fica pendente até um atendente
aprová-lo na tela "Pedidos do site", que abre a Entrega ou o Balcão já
preenchidos — o resto (sequência, impressão, malha) é o fluxo de sempre.

CONFIGURAÇÃO — sem ela o serviço fica desligado. Variáveis de ambiente
PPGS_WEB_URL e PPGS_WEB_TOKEN, ou o arquivo Config/servidor_web.json (na pasta
de dados) com {"url": "https://...", "token": "..."}.

CONFIGURE O TOKEN EM UMA MÁQUINA SÓ. Os pedidos pendentes moram na máquina que
os buscou; com duas buscando, as duas poderiam receber o mesmo pedido antes do
ack de uma delas e ele seria aprovado duas vezes."""

import json
import os
import re
import threading
from datetime import datetime

from PyQt6.QtCore import QObject, QTimer, pyqtSignal, pyqtSlot

from Config import caminhos as _caminhos
from Config.logConfig import protegido
from services import requisicaoHttp

INTERVALO_MS = 15_000
TIMEOUT_S = 10
# O ppgs_server gera códigos assim (sem 0/O/1/I/L). Validar evita que um valor
# estranho vindo da rede vire nome de arquivo.
_CODIGO = re.compile(r"^[A-Z0-9]{5}$")

_FORMA_PAGAMENTO = {"pix": "Pix", "dinheiro": "Dinheiro", "cartao": "Crédito"}
_ROTULO_TIPO = {"entrega": "Entrega", "retirada": "Retirada", "mesa": "Mesa"}


def _centavos(valor):
    return round(float(valor) * 100)


def _brl(centavos):
    return f"R$ {centavos // 100},{centavos % 100:02d}"


def _troco_para_formulario(texto):
    """"100" -> "R$ 100,00"; texto livre ("sem troco") fica como veio."""
    limpo = str(texto or "").replace("R$", "").strip().replace(",", ".")
    try:
        return _brl(_centavos(limpo))
    except ValueError:
        return str(texto or "").strip()


def item_para_formulario(item):
    """Item do carrinho do site -> item que Entrega.qml/Balcao.qml entendem
    ({pedido, observacao, valor, borda, adicionais}). O site manda texto livre
    (nome, opcao, detalhes), então borda e adicionais vão dentro de
    `observacao`, para o atendente conferir e ajustar no formulário."""
    nome = str(item.get("nome", "")).strip()
    opcao = str(item.get("opcao") or "").strip()
    qtd = max(1, int(item.get("qtd", 1)))
    pedido = f"{nome} ({opcao})" if opcao else nome
    if qtd > 1:
        pedido = f"{qtd}x {pedido}"
    detalhes = [str(d).strip() for d in item.get("detalhes") or [] if str(d).strip()]
    return {
        "pedido": pedido,
        "observacao": "; ".join(detalhes),
        "valor": _brl(_centavos(item.get("preco", 0)) * qtd),
        "borda": None,
        "adicionais": [],
    }


def converter_para_formulario(registro):
    """Registro guardado em pedidos_web/ -> {"tela": "entrega"|"balcao",
    "propriedades": {...}} com as propriedades iniciais do formulário
    (as mesmas que components/EdicaoComanda.js passa ao reabrir uma comanda)."""
    pedido = registro["pedido"]
    tipo = pedido["tipo"]
    cliente = pedido["cliente"]
    itens = [item_para_formulario(i) for i in pedido["itens"]]
    forma = _FORMA_PAGAMENTO.get(pedido["pagamento"], "")
    troco = _troco_para_formulario(pedido.get("troco")) if pedido["pagamento"] == "dinheiro" else ""

    # O código vai na observação para o atendente casar com a mensagem do WhatsApp.
    observacoes = [f"Pedido do site #{registro['codigo']}"]
    if pedido.get("observacoes"):
        observacoes.append(pedido["observacoes"])
    if not registro.get("precosConferidos", True):
        observacoes.append("CONFERIR PREÇOS: item fora do cardápio")

    comum = {
        "formaPagamentoInicial": forma,
        "trocoInicial": troco,
        "statusPagamentoInicial": "NP",
        "itensIniciais": itens,
    }
    if tipo == "entrega":
        e = pedido["endereco"]
        observacoes.append(f"CEP {e['cep']} - {e['cidade']}")
        return {
            "tela": "entrega",
            "propriedades": {
                **comum,
                "clienteNome": cliente["nome"],
                "telefoneInicial": cliente["telefone"],
                "enderecoInicial": e["logradouro"],
                "numeroInicial": e["numero"],
                "bairroInicial": e["bairro"],
                "complementoInicial": e.get("complemento") or "",
                "observacaoInicial": " | ".join(observacoes),
                "taxaEntregaInicial": _brl(_centavos(pedido["taxaEntrega"])),
            },
        }

    nome = cliente["nome"]
    if tipo == "mesa" and pedido.get("mesa"):
        nome = f"{nome} (Mesa {pedido['mesa']})"
    return {"tela": "balcao", "propriedades": {**comum, "clienteNome": nome}}


def resumir(registro):
    """Linha da lista da tela: o que o atendente precisa ver antes de abrir."""
    pedido = registro["pedido"]
    itens = ", ".join(
        f"{i['qtd']}x {i['nome']}" + (f" ({i['opcao']})" if i.get("opcao") else "")
        for i in pedido["itens"]
    )
    endereco = pedido.get("endereco")
    return {
        "codigo": registro["codigo"],
        "criadoEm": registro.get("criadoEm", ""),
        "cliente": pedido["cliente"]["nome"],
        "telefone": pedido["cliente"]["telefone"],
        "tipo": _ROTULO_TIPO.get(pedido["tipo"], pedido["tipo"]),
        "endereco": f"{endereco['logradouro']}, {endereco['numero']} - {endereco['bairro']}" if endereco else "",
        "itens": itens,
        "total": _brl(_centavos(pedido["total"])),
        "precosConferidos": bool(registro.get("precosConferidos", True)),
    }


def carregar_configuracao():
    """(url, token), ou ("", "") se o serviço não está configurado."""
    url = os.environ.get("PPGS_WEB_URL", "").strip()
    token = os.environ.get("PPGS_WEB_TOKEN", "").strip()
    if not (url and token):
        try:
            with open(_caminhos.dados("Config", "servidor_web.json"), encoding="utf-8") as f:
                arquivo = json.load(f)
            url = url or str(arquivo.get("url", "")).strip()
            token = token or str(arquivo.get("token", "")).strip()
        except (OSError, ValueError):
            pass
    if not (url and token):
        return "", ""
    return url.rstrip("/"), token


class PedidosWebService(QObject):
    """Exposto à QML como `pedidosWebController`."""

    # Quantos pedidos novos chegaram (para a notificação) e "a lista mudou".
    pedidosChegaram = pyqtSignal(int)
    pedidosMudaram = pyqtSignal()
    estadoMudou = pyqtSignal()
    _buscaConcluida = pyqtSignal(list, str)

    def __init__(self, pasta=None):
        super().__init__()
        self._pasta = pasta or _caminhos.dados("pedidos_web")
        self._url, self._token = carregar_configuracao()
        self._erro = ""
        self._buscando = False
        self._timer = QTimer(self)
        self._timer.setInterval(INTERVALO_MS)
        self._timer.timeout.connect(self._buscar)
        self._buscaConcluida.connect(self._ao_concluir)

    # --- ciclo de vida ---

    def iniciar(self):
        if not self._url:
            return
        os.makedirs(self._pasta, exist_ok=True)
        self._timer.start()
        QTimer.singleShot(0, self._buscar)

    def encerrar(self):
        self._timer.stop()

    # --- busca no ppgs_server (thread de fundo) ---

    def _buscar(self):
        if self._buscando:
            return
        self._buscando = True
        threading.Thread(target=self._trabalho, daemon=True).start()

    def _trabalho(self):
        cabecalhos = {"Authorization": f"Bearer {self._token}"}
        novos = []
        try:
            fila = requisicaoHttp.obter_json(f"{self._url}/api/fila", cabecalhos=cabecalhos, timeout=TIMEOUT_S)
            for entrada in fila:
                codigo = str(entrada.get("codigo", ""))
                if not _CODIGO.match(codigo):
                    continue
                if not self._ja_conhecido(codigo):
                    self._gravar(codigo, entrada)
                    novos.append(codigo)
                # Só depois de gravar: se o ack falhar, o pedido volta na próxima
                # consulta e `_ja_conhecido` evita duplicar.
                requisicaoHttp.obter_json(
                    f"{self._url}/api/fila/{codigo}/ack",
                    cabecalhos=cabecalhos,
                    corpo_json={},
                    timeout=TIMEOUT_S,
                )
            erro = ""
        except requisicaoHttp.ErroRequisicao as e:
            erro = str(e)
        except Exception as e:  # nunca deixar a thread morrer calada
            erro = f"erro inesperado: {e}"
        self._buscaConcluida.emit(novos, erro)

    def _ao_concluir(self, novos, erro):
        self._buscando = False
        if erro != self._erro:
            self._erro = erro
            self.estadoMudou.emit()
        if novos:
            self.pedidosMudaram.emit()
            self.pedidosChegaram.emit(len(novos))

    # --- armazenamento ---

    def _caminho(self, codigo, subpasta=""):
        return os.path.join(self._pasta, subpasta, f"{codigo}.json")

    def _ja_conhecido(self, codigo):
        return any(os.path.exists(self._caminho(codigo, s)) for s in ("", "aprovados", "descartados"))

    def _gravar(self, codigo, entrada):
        registro = {
            "codigo": codigo,
            "criadoEm": entrada.get("criadoEm", datetime.now().isoformat(timespec="seconds")),
            "precosConferidos": bool(entrada.get("precosConferidos", True)),
            "pedido": entrada["pedido"],
        }
        destino = self._caminho(codigo)
        temporario = destino + ".tmp"
        with open(temporario, "w", encoding="utf-8") as f:
            json.dump(registro, f, ensure_ascii=False)
        os.replace(temporario, destino)  # atômico: nunca fica um .json pela metade

    def _ler(self, codigo):
        if not _CODIGO.match(str(codigo)):
            return None
        try:
            with open(self._caminho(codigo), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def _arquivar(self, codigo, subpasta):
        if not _CODIGO.match(str(codigo)) or not os.path.exists(self._caminho(codigo)):
            return False
        os.makedirs(os.path.join(self._pasta, subpasta), exist_ok=True)
        os.replace(self._caminho(codigo), self._caminho(codigo, subpasta))
        self.pedidosMudaram.emit()
        return True

    # --- API para a QML ---

    @pyqtSlot(result=bool)
    def configurado(self):
        return bool(self._url)

    @pyqtSlot(result=str)
    def erroConexao(self):
        """Vazio quando a última consulta funcionou."""
        return self._erro

    @pyqtSlot(result="QVariantList")
    @protegido([])
    def listar(self):
        if not os.path.isdir(self._pasta):
            return []
        registros = []
        for nome in os.listdir(self._pasta):
            if nome.endswith(".json"):
                registro = self._ler(nome[:-5])
                if registro:
                    registros.append(registro)
        registros.sort(key=lambda r: r.get("criadoEm", ""))
        return [resumir(r) for r in registros]

    @pyqtSlot(str, result="QVariantMap")
    @protegido({})
    def formulario(self, codigo):
        """Propriedades iniciais para abrir a Entrega/Balcão com este pedido.
        Vazio se o pedido não existe mais."""
        registro = self._ler(codigo)
        return converter_para_formulario(registro) if registro else {}

    @pyqtSlot(str, result=bool)
    @protegido(False)
    def marcarAprovado(self, codigo):
        """Chamado ao abrir o formulário: o pedido sai da lista de pendentes.
        Fechar o formulário sem enviar não perde nada, porque o formulário
        guarda rascunho sozinho (ver services/rascunhosPedido.py)."""
        return self._arquivar(codigo, "aprovados")

    @pyqtSlot(str, result=bool)
    @protegido(False)
    def descartar(self, codigo):
        return self._arquivar(codigo, "descartados")


pedidos_web = PedidosWebService()

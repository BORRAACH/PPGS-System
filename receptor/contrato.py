"""O que o site pode mandar. Qualquer pessoa pode escrever um pedido à mão, com
ou sem o site; por isso nada aqui "conserta" o que veio torto: ou tem a forma
combinada, ou vira ForaDoContrato com um motivo que o atendente entende.

As funções devolvem um dicionário NOVO, só com os campos conhecidos. É o que
impede um campo inventado de atravessar o sistema.

O pedido não traz nomes nem preços de itens, só códigos do cardápio publicado.
Quem diz o preço é `conta`. O `totalVisto` serve só para descobrir que o
cliente estava vendo um preço antigo."""

import re
from datetime import date, time

from receptor.texto import limpar

VERSAO = 2

TIPOS = ("entrega", "retirada")
PAGAMENTOS = ("pix", "dinheiro", "cartao")
PARTES = ("inteira", "primeira", "segunda")

MAX_ITENS = 60
MAX_UNIDADES = 100
MAX_ADICIONAIS = 30
MAX_CENTAVOS = 1_000_000
# O token do Turnstile tem no máximo 2048 caracteres.
MAX_VERIFICACAO = 2048

_CHAVE = re.compile(r"[0-9a-f]{32}")
_CODIGO_ITEM = re.compile(r"[a-z]{2,20}(?:-[a-z]{2,20})?/[a-z0-9-]{1,80}")
_OPCAO = re.compile(r"[a-z_]{0,30}")


class ForaDoContrato(ValueError):
    """A mensagem aparece na tela do atendente."""


def _objeto(valor, campo):
    if not isinstance(valor, dict):
        raise ForaDoContrato(f"falta {campo}")
    return valor


def _texto(valor, campo, maximo, obrigatorio=True):
    if valor is None:
        valor = ""
    if not isinstance(valor, str):
        raise ForaDoContrato(f"{campo} não é um texto")
    # Antes de limpar: um texto enorme não deve nem ser percorrido.
    if len(valor) > maximo * 2:
        raise ForaDoContrato(f"{campo} é grande demais")
    limpo = limpar(valor)
    if len(limpo) > maximo:
        raise ForaDoContrato(f"{campo} é grande demais")
    if obrigatorio and not limpo:
        raise ForaDoContrato(f"falta {campo}")
    return limpo


def _inteiro(valor, campo, minimo, maximo):
    # bool é int no Python.
    if isinstance(valor, bool) or not isinstance(valor, int) or not minimo <= valor <= maximo:
        raise ForaDoContrato(f"{campo} não serve")
    return valor


def _codigo(valor, campo):
    if not isinstance(valor, str) or len(valor) > 130 or not _CODIGO_ITEM.fullmatch(valor):
        raise ForaDoContrato(f"{campo} não é um código do cardápio")
    return valor


def _telefone(valor):
    telefone = _texto(valor, "o telefone", 30)
    # Celular ou fixo com DDD. É por ele que a pizzaria acha o cliente.
    if not 10 <= len(re.sub(r"[^0-9]", "", telefone)) <= 13:
        raise ForaDoContrato("o telefone precisa do DDD")
    return telefone


def _versao(bruto):
    if _objeto(bruto, "o conteúdo").get("versao") != VERSAO:
        raise ForaDoContrato("o site está em outra versão")


def envelope(bruto):
    """(chave, verificacao): o que identifica o envio e prova que veio de um
    navegador. Não vai para o disco junto com o pedido."""
    bruto = _objeto(bruto, "o conteúdo")
    chave, verificacao = bruto.get("chave"), bruto.get("verificacao")
    if not isinstance(chave, str) or not _CHAVE.fullmatch(chave):
        raise ForaDoContrato("a chave do envio não serve")
    if verificacao is None:
        verificacao = ""
    if not isinstance(verificacao, str) or len(verificacao) > MAX_VERIFICACAO:
        raise ForaDoContrato("a verificação não serve")
    return chave, verificacao


def _adicional(bruto, rotulo, tem_metade):
    adicional = _objeto(bruto, f"um adicional do {rotulo}")
    parte = adicional.get("parte", "inteira")
    if parte not in PARTES or (parte != "inteira" and not tem_metade):
        raise ForaDoContrato(f"a parte de um adicional do {rotulo} não serve")
    return {"codigo": _codigo(adicional.get("codigo"), f"um adicional do {rotulo}"), "parte": parte}


def _item(bruto, numero):
    rotulo = f"item {numero}"
    item = _objeto(bruto, f"o {rotulo}")
    opcao = item.get("opcao", "")
    if not isinstance(opcao, str) or not _OPCAO.fullmatch(opcao):
        raise ForaDoContrato(f"a opção do {rotulo} não serve")
    adicionais = item.get("adicionais") or []
    if not isinstance(adicionais, list) or len(adicionais) > MAX_ADICIONAIS:
        raise ForaDoContrato(f"os adicionais do {rotulo} não servem")
    metade, borda = item.get("metade"), item.get("borda")
    return {
        "codigo": _codigo(item.get("codigo"), f"o {rotulo}"),
        "opcao": opcao,
        "metade": _codigo(metade, f"o segundo sabor do {rotulo}") if metade else "",
        "borda": _codigo(borda, f"a borda do {rotulo}") if borda else "",
        "adicionais": [_adicional(a, rotulo, bool(metade)) for a in adicionais],
        "observacao": _texto(item.get("observacao"), f"a observação do {rotulo}", 200, obrigatorio=False),
        "qtd": _inteiro(item.get("qtd"), f"a quantidade do {rotulo}", 1, MAX_UNIDADES),
    }


def _endereco(bruto):
    endereco = _objeto(bruto, "o endereço de entrega")
    # Opcional: a pizzaria trabalha com rua e bairro.
    cep = re.sub(r"[^0-9]", "", _texto(endereco.get("cep"), "o CEP", 12, obrigatorio=False))
    if len(cep) not in (0, 8):
        raise ForaDoContrato("o CEP não tem 8 números")
    return {
        "cep": f"{cep[:5]}-{cep[5:]}" if cep else "",
        "logradouro": _texto(endereco.get("logradouro"), "a rua", 120),
        "numero": _texto(endereco.get("numero"), "o número do endereço", 20),
        "complemento": _texto(endereco.get("complemento"), "o complemento", 80, obrigatorio=False),
        "bairro": _texto(endereco.get("bairro"), "o bairro", 80),
        "cidade": _texto(endereco.get("cidade"), "a cidade", 80),
    }


def consulta_de_entrega(bruto):
    """O endereço de quem pergunta a taxa, ou ForaDoContrato."""
    _versao(bruto)
    return _endereco(bruto.get("endereco"))


def pedido(bruto):
    """O pedido limpo, ou ForaDoContrato."""
    _versao(bruto)
    tipo, pagamento = bruto.get("tipo"), bruto.get("pagamento")
    if tipo not in TIPOS:
        raise ForaDoContrato("a modalidade não é entrega nem retirada")
    if pagamento not in PAGAMENTOS:
        raise ForaDoContrato("a forma de pagamento não é conhecida")

    itens = bruto.get("itens")
    if not isinstance(itens, list) or not itens:
        raise ForaDoContrato("o pedido não tem itens")
    if len(itens) > MAX_ITENS:
        raise ForaDoContrato("o pedido tem itens demais")
    itens = [_item(item, numero) for numero, item in enumerate(itens, start=1)]
    if sum(item["qtd"] for item in itens) > MAX_UNIDADES:
        raise ForaDoContrato("o pedido tem itens demais")

    cliente = _objeto(bruto.get("cliente"), "o cliente")
    return {
        "versao": VERSAO,
        "tipo": tipo,
        "cliente": {
            "nome": _texto(cliente.get("nome"), "o nome do cliente", 80),
            "telefone": _telefone(cliente.get("telefone")),
        },
        "endereco": _endereco(bruto.get("endereco")) if tipo == "entrega" else None,
        "pagamento": pagamento,
        "troco": _texto(bruto.get("troco"), "o troco", 30, obrigatorio=False) if pagamento == "dinheiro" else "",
        "observacoes": _texto(bruto.get("observacoes"), "a observação", 500, obrigatorio=False),
        "itens": itens,
        "totalVisto": _inteiro(bruto.get("totalVisto"), "o total", 0, MAX_CENTAVOS),
    }


def reserva(bruto):
    """A reserva limpa, ou ForaDoContrato. Se o dia e a hora servem para a loja
    quem diz é `agenda`."""
    _versao(bruto)
    dia, hora = bruto.get("dia"), bruto.get("hora")
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", dia):
            raise ValueError
        date.fromisoformat(dia)
    except (TypeError, ValueError):
        raise ForaDoContrato("o dia da reserva não existe") from None
    try:
        if not re.fullmatch(r"[0-9]{2}:[0-9]{2}", hora):
            raise ValueError
        time.fromisoformat(hora)
    except (TypeError, ValueError):
        raise ForaDoContrato("o horário da reserva não existe") from None
    cliente = _objeto(bruto.get("cliente"), "o cliente")
    return {
        "versao": VERSAO,
        "cliente": {
            "nome": _texto(cliente.get("nome"), "o nome do cliente", 80),
            "telefone": _telefone(cliente.get("telefone")),
        },
        "dia": dia,
        "hora": hora,
        "pessoas": _inteiro(bruto.get("pessoas"), "o número de pessoas", 1, 500),
        "observacoes": _texto(bruto.get("observacoes"), "a observação", 300, obrigatorio=False),
    }


def contato(bruto):
    """(nome, telefone) de algo que NÃO cumpriu o contrato, para o atendente
    ainda achar o cliente no WhatsApp. Vazios quando não dá para ler."""
    cliente = bruto.get("cliente") if isinstance(bruto, dict) else None
    if not isinstance(cliente, dict):
        return "", ""
    return tuple(
        limpar(cliente[campo][:160])[:80] if isinstance(cliente.get(campo), str) else ""
        for campo in ("nome", "telefone")
    )

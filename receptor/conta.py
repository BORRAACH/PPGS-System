"""Quanto custa um pedido, segundo os dados publicados da loja.

`loja` é o documento que services/lojaSite.py publica. Todo dinheiro é inteiro,
em centavos. As linhas saem no formato das telas de venda (nome, borda e
adicionais em campos próprios, uma por unidade), o mesmo que
qml/pages/pedidos/MontagemItem.js monta: é o que faz a cozinha, o combo e o
relatório tratarem o item do site como qualquer outro."""

from receptor.texto import brl

_TAMANHOS = {"mini": "Mini", "broto": "Broto", "grande": "Grande"}
# O pão de hambúrguer é o padrão e não aparece no nome da comanda.
_PAES = {"pao_hamburguer": "", "pao_frances": "frances", "pao_baby": "baby"}


class Indisponivel(Exception):
    """O item saiu do cardápio, acabou, ou a combinação não existe."""

    def __init__(self, nome):
        super().__init__(nome)
        self.nome = nome


class Cardapio:
    def __init__(self, loja):
        self._listas = {lista: {item["codigo"]: item for item in itens} for lista, itens in loja["cardapio"].items()}
        self._esgotados = set(loja.get("esgotados") or [])
        self.combos = loja.get("combos") or []

    def achar(self, lista, codigo):
        item = self._listas.get(lista, {}).get(codigo)
        if item is None:
            raise Indisponivel(codigo.split("/")[-1].replace("-", " "))
        if codigo in self._esgotados:
            raise Indisponivel(item["nome"])
        return item


def _preco(item, opcao):
    preco = (item.get("precos") or {}).get(opcao)
    if preco is None:
        raise Indisponivel(item["nome"])
    return preco


def _extras(adicionais, lista, sabor, cardapio):
    soma, extras = 0, []
    for adicional in adicionais:
        achado = cardapio.achar(lista, adicional["codigo"])
        soma += achado["preco"]
        extras.append({"sabor": sabor, "nome": achado["nome"], "valor": brl(achado["preco"])})
    return soma, extras


def _pizza(item, cardapio):
    sabores = [cardapio.achar("pizzas", item["codigo"])]
    if item["metade"]:
        sabores.append(cardapio.achar("pizzas", item["metade"]))
    if item["opcao"] not in _TAMANHOS:
        raise Indisponivel(sabores[0]["nome"])
    # Meio a meio custa o sabor mais caro.
    base = max(_preco(sabor, item["opcao"]) for sabor in sabores)

    extra, borda, adicionais = 0, None, []
    if item["borda"]:
        achada = cardapio.achar("bordas", item["borda"])
        borda = {"nome": achada["nome"], "valor": brl(achada["preco"])}
        extra += achada["preco"]
    for adicional in item["adicionais"]:
        achado = cardapio.achar("adicionaisPizza", adicional["codigo"])
        if adicional["parte"] == "inteira":
            # Sabor vazio = pizza inteira (ver SUFIXO_ADICIONAL_INTEIRA).
            sabor, valor = "", achado["preco"]
        else:
            sabor = sabores[0 if adicional["parte"] == "primeira" else 1]["nome"]
            valor = achado["precoMetade"]
        adicionais.append({"sabor": sabor, "nome": achado["nome"], "valor": brl(valor)})
        extra += valor
    nome = " / ".join(s["nome"] for s in sabores) + f" ({_TAMANHOS[item['opcao']]})"
    return nome, base, extra, borda, adicionais


def _lanche(item, cardapio):
    lanche = cardapio.achar("lanches", item["codigo"])
    if item["opcao"] not in _PAES:
        raise Indisponivel(lanche["nome"])
    soma, extras = _extras(item["adicionais"], "adicionaisLanche", lanche["nome"], cardapio)
    sufixo = _PAES[item["opcao"]]
    nome = f"{lanche['nome']} ( {sufixo} )" if sufixo else lanche["nome"]
    return nome, _preco(lanche, item["opcao"]), soma, None, extras


def _acai(item, cardapio):
    copo = cardapio.achar("acai", item["codigo"])
    soma, extras = _extras(item["adicionais"], "adicionaisAcai", "Açaí", cardapio)
    return f"Açaí ({copo['nome']})", copo["preco"], soma, None, extras


def _simples(lista):
    def montar(item, cardapio):
        achado = cardapio.achar(lista, item["codigo"])
        if item["adicionais"]:
            raise Indisponivel(achado["nome"])
        return achado["nome"], achado["preco"], 0, None, []
    return montar


_MONTADORES = {
    "pizza": _pizza, "lanche": _lanche, "acai": _acai,
    "bebida": _simples("bebidas"), "outro": _simples("outros"),
}


def _desconto_de_combo(combos, pizzas):
    """(desconto, nome, ambiguo). A mesma conta de services/combosService.py:
    grupos com as pizzas elegíveis mais caras primeiro; borda e adicionais
    ficam de fora. Com dois combos possíveis quem escolhe é o atendente."""
    candidatos = []
    for combo in combos:
        elegiveis = set(combo["pizzas"])
        bases = sorted(
            (base for codigos, tamanho, base in pizzas if tamanho == combo["tamanho"] and codigos <= elegiveis),
            reverse=True,
        )
        quantidade = combo["quantidade"]
        grupos = [bases[i:i + quantidade] for i in range(0, len(bases) - quantidade + 1, quantidade)]
        desconto = sum(max(sum(grupo) - combo["valor"], 0) for grupo in grupos)
        if desconto:
            candidatos.append((desconto, combo["nome"]))
    if len(candidatos) == 1:
        return (*candidatos[0], False)
    return 0, "", bool(candidatos)


def calcular(pedido, loja, taxa=0):
    """{"linhas", "subtotal", "desconto", "combo", "comboAmbiguo", "taxa",
    "total"} de um pedido que cumpriu o contrato. `taxa` é a da entrega (ver
    receptor/entrega.py); None é "a confirmar", e o total fica sem ela."""
    cardapio = Cardapio(loja)
    linhas, pizzas, subtotal = [], [], 0
    for item in pedido["itens"]:
        montar = _MONTADORES.get(item["codigo"].split("/")[0])
        if montar is None:
            raise Indisponivel(item["codigo"])
        nome, base, extra, borda, adicionais = montar(item, cardapio)
        if montar is not _pizza and (item["metade"] or item["borda"]):
            raise Indisponivel(nome)
        for _ in range(item["qtd"]):
            # Linhas novas: viram itens independentes no formulário.
            linhas.append({
                "pedido": nome,
                "observacao": item["observacao"],
                "valor": brl(base + extra),
                "borda": dict(borda) if borda else None,
                "adicionais": [dict(a) for a in adicionais],
            })
            if montar is _pizza:
                pizzas.append(({c for c in (item["codigo"], item["metade"]) if c}, item["opcao"], base))
        subtotal += (base + extra) * item["qtd"]

    desconto, combo, ambiguo = _desconto_de_combo(cardapio.combos, pizzas)
    return {
        "linhas": linhas, "subtotal": subtotal, "desconto": desconto, "combo": combo,
        "comboAmbiguo": ambiguo, "taxa": taxa, "total": subtotal - desconto + (taxa or 0),
    }

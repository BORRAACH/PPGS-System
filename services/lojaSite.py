"""O que o site sabe da loja: cardápio, horários, esgotados e onde entregamos.

Esta é a única ponte entre o sistema e o receptor (ver receptor/__init__.py): a
cada minuto, e a cada ajuste, `publicar` grava pedidos_web/publicado/loja.json,
e o receptor só lê esse arquivo. Tudo o que está nele é público.
Ao lado vai entrega.json, que não é: o receptor responde por ele um endereço de
cada vez (ver services/areaEntrega.py).

A data do arquivo também conta: é por ela que o receptor sabe que o PPGS System
está aberto, com alguém para ver os pedidos.

Os ajustes que só existem por causa do site (WhatsApp, horários, pedido mínimo,
esgotados) ficam em Config/loja_site.json. O cardápio, as promoções, os combos e
as taxas dos bairros são os mesmos das telas de venda."""

import os
import re
from datetime import date, datetime, time

from Config import caminhos as _caminhos
from receptor import caixa
from receptor.entrega import NAO_ENTREGA
from receptor.texto import chave, limpar
from services import areaEntrega, buscaCardapio, cardapioService, combosService
from services.buscaCardapio import normalizar
from services.rede import caminhos, localizacaoServidor

_ROTULO = "lojaSite"
_TAMANHOS = {"valorMini": "mini", "valorBroto": "broto", "valorGrande": "grande"}
_PAES = {"valor.pao_hamburguer": "pao_hamburguer", "valor.pao_frances": "pao_frances", "valor.pao_baby": "pao_baby"}

# lista publicada -> (categoria do cardápio, começo do código). O código vem do
# nome porque o "id" do cardápio é renumerado a cada gravação.
_LISTAS = {
    "pizzas": ("pizzas", "pizza"),
    "bordas": ("pizzaBordas", "borda"),
    "adicionaisPizza": ("pizzaAdicionais", "adicional-pizza"),
    "lanches": ("lanches", "lanche"),
    "adicionaisLanche": ("lanchesAdicionais", "adicional-lanche"),
    "acai": ("acaiTamanhos", "acai"),
    "adicionaisAcai": ("acaiAdicionais", "adicional-acai"),
    "bebidas": ("bebidas", "bebida"),
    "outros": ("outros", "outro"),
}

# Valores de partida. O envio de pedidos começa desligado: só liga quando
# alguém confere estes dados e informa o WhatsApp.
PADRAO = {
    "nome": "Pequena Pizza Grande Sabor",
    "whatsapp": "",
    "aceitaPedidos": False,
    "aceitaReservas": False,
    "pedidoMinimo": "0,00",
    # Além da cidade da pizzaria.
    "cidades": [],
    "horarios": {str(dia): {"abre": "19:00", "fecha": "00:00"} for dia in range(7)},
    "reserva": {"antecedenciaMin": 60, "dias": 30, "pessoas": 30},
    "esgotados": [],
}


def centavos(valor):
    """Centavos inteiros de um número (12.5) ou de um preço ("R$ 12,50").
    None quando não há preço legível."""
    if isinstance(valor, str):
        limpo = valor.replace("R$", "").strip().replace(".", "").replace(",", ".")
        try:
            valor = float(limpo)
        except ValueError:
            return None
    return None if valor is None else round(valor * 100)


# ---------- Ajustes ----------


def _caminho_ajustes():
    return _caminhos.dados("Config", "loja_site.json")


def _hora(texto):
    if not isinstance(texto, str) or not re.fullmatch(r"[0-9]{2}:[0-9]{2}", texto):
        return None
    try:
        time.fromisoformat(texto)
    except ValueError:
        return None
    return texto


def _horario(bruto):
    if not isinstance(bruto, dict):
        return None
    abre, fecha = _hora(bruto.get("abre")), _hora(bruto.get("fecha"))
    return {"abre": abre, "fecha": fecha} if abre and fecha and abre != fecha else None


def _inteiro(valor, minimo, maximo, padrao):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return padrao
    return numero if minimo <= numero <= maximo else padrao


def _normalizar(bruto):
    """Os ajustes com a forma certa. O que veio errado do disco volta ao
    padrão, sem derrubar o resto."""
    bruto = bruto if isinstance(bruto, dict) else {}
    horarios = bruto.get("horarios") if isinstance(bruto.get("horarios"), dict) else PADRAO["horarios"]
    reserva = bruto.get("reserva") if isinstance(bruto.get("reserva"), dict) else {}
    limites = PADRAO["reserva"]
    whatsapp = re.sub(r"[^0-9]", "", str(bruto.get("whatsapp") or ""))
    # Digitado com DDD e sem o 55 do Brasil, que o link do WhatsApp exige.
    if len(whatsapp) in (10, 11):
        whatsapp = "55" + whatsapp
    cidades = bruto.get("cidades") if isinstance(bruto.get("cidades"), list) else []
    esgotados = bruto.get("esgotados") if isinstance(bruto.get("esgotados"), list) else []
    return {
        "nome": limpar(str(bruto.get("nome") or PADRAO["nome"]))[:80],
        "whatsapp": whatsapp if 12 <= len(whatsapp) <= 13 else "",
        "aceitaPedidos": bruto.get("aceitaPedidos") is True,
        "aceitaReservas": bruto.get("aceitaReservas") is True,
        "pedidoMinimo": cardapioService.normalizar_preco(bruto.get("pedidoMinimo", PADRAO["pedidoMinimo"])) or "0,00",
        "cidades": [c for c in (limpar(str(c))[:80] for c in cidades[:50]) if c],
        "horarios": {str(dia): _horario(horarios.get(str(dia))) for dia in range(7)},
        "reserva": {
            "antecedenciaMin": _inteiro(reserva.get("antecedenciaMin"), 0, 1440, limites["antecedenciaMin"]),
            "dias": _inteiro(reserva.get("dias"), 1, 365, limites["dias"]),
            "pessoas": _inteiro(reserva.get("pessoas"), 1, 500, limites["pessoas"]),
        },
        "esgotados": sorted({c for c in esgotados if isinstance(c, str) and len(c) <= 130}),
    }


def ajustes():
    return _normalizar(caminhos.carregar_json(_caminho_ajustes(), _ROTULO) or PADRAO)


def problema_dos_ajustes(dados):
    """Por que estes ajustes, como digitados, não podem ser salvos, ou ""."""
    whatsapp = re.sub(r"[^0-9]", "", str(dados.get("whatsapp") or ""))
    if whatsapp and not 10 <= len(whatsapp) <= 13:
        return "O WhatsApp precisa do DDD, como (12) 99999-9999."
    if (dados.get("aceitaPedidos") or dados.get("aceitaReservas")) and not whatsapp:
        return "Informe o WhatsApp da loja antes de ligar o site: é por ele que o cliente confirma."
    minimo = str(dados.get("pedidoMinimo") or "").strip()
    if minimo and cardapioService.normalizar_preco(minimo) is None:
        return f'O pedido mínimo não é um preço: "{minimo}".'
    nomes = ["domingo", "segunda", "terça", "quarta", "quinta", "sexta", "sábado"]
    for dia, horario in (dados.get("horarios") or {}).items():
        if horario and _horario(horario) is None:
            return f"O horário de {nomes[int(dia)]} precisa de abertura e fechamento, como 19:00 e 23:30."
    return ""


def salvar_ajustes(dados):
    """"" se salvou, ou o motivo."""
    problema = problema_dos_ajustes(dados)
    if problema:
        return problema
    try:
        caixa.escrever(_caminho_ajustes(), _normalizar(dados))
    except OSError as erro:
        return f"Não foi possível salvar: {erro}"
    publicar()
    return ""


def marcar_esgotado(codigo, esgotado):
    atual = ajustes()
    itens = set(atual["esgotados"])
    itens.add(codigo) if esgotado else itens.discard(codigo)
    return salvar_ajustes({**atual, "esgotados": sorted(itens)}) == ""


# ---------- Documento publicado ----------


def _itens(lista):
    categoria, prefixo = _LISTAS[lista]
    usados, saida = set(), []
    for item in cardapioService.carregar(categoria):
        nome = " ".join(str(item.get("nome") or "").split())
        if not chave(nome):
            continue
        base = codigo = f"{prefixo}/{chave(nome)[:70]}"
        repeticao = 2
        while codigo in usados:
            codigo, repeticao = f"{base}-{repeticao}", repeticao + 1
        usados.add(codigo)
        saida.append((codigo, nome, item))
    return saida


def _pizza(codigo, nome, item, promocoes):
    tabela = {rotulo: centavos(str(item.get(campo) or "")) for campo, rotulo in _TAMANHOS.items()}
    tabela = {rotulo: preco for rotulo, preco in tabela.items() if preco is not None}
    # A promoção do dia troca o preço do sabor (ver Pizzas.qml).
    promocao = promocoes.get(normalizar(nome)) or {}
    precos = dict(tabela)
    for campo, rotulo in _TAMANHOS.items():
        preco = centavos(str(promocao.get(campo) or ""))
        if rotulo in precos and preco is not None:
            precos[rotulo] = preco
    publicado = {"codigo": codigo, "nome": nome, "descricao": str(item.get("ingredientes") or ""), "precos": precos}
    if precos != tabela:
        publicado["precosTabela"] = tabela
    return publicado if precos else None


def _lanche(codigo, nome, item):
    precos = {rotulo: centavos(str(item.get(campo) or "")) for campo, rotulo in _PAES.items()}
    precos = {rotulo: preco for rotulo, preco in precos.items() if preco is not None}
    descricao = str(item.get("ingredientes") or "")
    return {"codigo": codigo, "nome": nome, "descricao": descricao, "precos": precos} if precos else None


def _de_preco_unico(codigo, nome, item):
    preco = centavos(str(item.get("valor") or ""))
    return None if preco is None else {"codigo": codigo, "nome": nome, "preco": preco}


def _adicional_de_pizza(codigo, nome, item):
    publicado = _de_preco_unico(codigo, nome, item)
    if publicado:
        metade = centavos(str(item.get("valorMetade") or ""))
        publicado["precoMetade"] = publicado["preco"] if metade is None else metade
    return publicado


def _cardapio():
    promocoes = {normalizar(nome): item for nome, item in buscaCardapio._carregar_promocoes().items()}
    montadores = {
        "pizzas": lambda *partes: _pizza(*partes, promocoes),
        "lanches": _lanche,
        "adicionaisPizza": _adicional_de_pizza,
    }
    return {
        lista: [p for p in (montadores.get(lista, _de_preco_unico)(*partes) for partes in _itens(lista)) if p]
        for lista in _LISTAS
    }


def _combos(cardapio):
    codigos = {normalizar(p["nome"]): p["codigo"] for p in cardapio["pizzas"]}
    tamanhos = {"mini", "broto", "grande"}
    publicados = []
    for combo in combosService.carregar():
        tamanho, valor = normalizar(combo["tamanho"]), centavos(combo["valor"])
        if tamanho in tamanhos and valor is not None and combosService.combo_disponivel_em(combo, date.today()):
            publicados.append({
                "nome": combo["nome"], "valor": valor, "quantidade": combo["quantidade"], "tamanho": tamanho,
                "pizzas": [codigos[normalizar(p)] for p in combo["pizzas"] if normalizar(p) in codigos],
            })
    return publicados


def montar(conhecidos=None):
    """O documento de agora. `conhecidos`: areaEntrega.bairros(), se quem chama
    já o tem."""
    atual, cardapio = ajustes(), _cardapio()
    conhecidos = areaEntrega.bairros() if conhecidos is None else conhecidos
    atendidos = [b for b in conhecidos.values() if b["situacao"] != NAO_ENTREGA]
    return {
        "versao": 2,
        "geradoEm": datetime.now().isoformat(timespec="seconds"),
        **{campo: atual[campo] for campo in ("nome", "whatsapp", "aceitaPedidos", "aceitaReservas", "horarios",
                                             "reserva", "esgotados")},
        "pedidoMinimo": centavos(atual["pedidoMinimo"]),
        "cidade": localizacaoServidor.carregar().get("cidade", ""),
        # Só os nomes, para o cliente escolher em vez de escrever errado. A taxa
        # de um endereço ele pergunta em POST /api/entrega.
        "bairros": sorted({b["nome"] for b in atendidos if b["publico"]}),
        "menorTaxa": min((b["taxa"] for b in atendidos if b["taxa"] is not None), default=None),
        "cardapio": cardapio,
        "combos": _combos(cardapio),
    }


def recebe_aqui():
    """Só a máquina que tem o receptor configurado publica e recebe."""
    return os.path.isfile(_caminhos.dados("Config", "receptor.json"))


def publicar():
    """True se o documento está no disco."""
    if not recebe_aqui():
        return False
    try:
        conhecidos = areaEntrega.bairros()
        # A loja por último: é a data dela que diz que está tudo publicado.
        caixa.escrever(_caminhos.dados("pedidos_web", "publicado", "entrega.json"),
                       areaEntrega.montar(ajustes()["cidades"], conhecidos))
        caixa.escrever(_caminhos.dados("pedidos_web", "publicado", "loja.json"), montar(conhecidos))
    except OSError as erro:
        print(f"[{_ROTULO}] Não foi possível publicar os dados da loja: {erro}")
        return False
    return True


def retirar():
    """Ao fechar o PPGS System: envelhece o documento, para o receptor parar de
    aceitar pedidos agora, e não daqui a três minutos."""
    caminho = _caminhos.dados("pedidos_web", "publicado", "loja.json")
    if recebe_aqui() and os.path.isfile(caminho):
        try:
            os.utime(caminho, (0, 0))
        except OSError as erro:
            print(f"[{_ROTULO}] {erro}")


if __name__ == "__main__":
    # A cópia que vai dentro do site, para o cardápio aparecer mesmo na primeira
    # visita com o PC da loja desligado:
    #   python -m services.lojaSite > ../PPGS-Site/src/loja/copia.json
    import json

    print(json.dumps({**montar(), "recebendoPedidos": False}, ensure_ascii=False, separators=(",", ":")))

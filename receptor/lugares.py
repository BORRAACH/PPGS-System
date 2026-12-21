"""Nomes de rua e de bairro comparáveis: "Jd. Garcez" e "JARDIM GARCEZ" são o
mesmo lugar.

É a regra do sistema inteiro (ver services/enderecoFormatado.py, que a explica e
a usa daqui). Mora no receptor porque ele também compara bairros e não importa
nada de fora do pacote."""

import re
import unicodedata

_APOSTROFO = re.compile(r"['’`´]")
_PONTUACAO = re.compile(r"[-.,/;:()]+")

# Só na primeira palavra.
_TIPOS_VIA = {
    "r": "rua", "av": "avenida", "al": "alameda", "pc": "praca", "pca": "praca",
    "rod": "rodovia", "tv": "travessa", "trav": "travessa", "est": "estrada",
}
_TIPOS_BAIRRO = {
    "jd": "jardim", "jdm": "jardim", "vl": "vila", "pq": "parque", "res": "residencial",
    "cj": "conjunto", "conj": "conjunto", "ch": "chacara", "chac": "chacara",
    "lot": "loteamento", "cond": "condominio",
}
# Por extenso: servem para ignorar o tipo quando o cliente não o escreve.
TIPOS_DE_VIA = frozenset(_TIPOS_VIA.values())
# Em qualquer posição.
_TITULOS = {
    "dr": "doutor", "dra": "doutora", "prof": "professor", "profa": "professora",
    "sto": "santo", "sta": "santa", "pe": "padre", "cel": "coronel", "mal": "marechal",
    "eng": "engenheiro", "pres": "presidente", "sr": "senhor", "sra": "senhora",
}

# Palavras que não distinguem um bairro de outro com o mesmo nome.
_PALAVRAS_DE_TIPO = {
    "jardim", "vila", "parque", "residencial", "conjunto", "habitacional", "chacara",
    "chacaras", "loteamento", "condominio", "nucleo", "recanto", "sitio", "estancia",
}
_PARTICULAS = {"de", "da", "das", "do", "dos", "e"}


def _sem_acento(texto):
    decomposto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn").casefold()


def normalizar_endereco(texto):
    """Forma comparável de rua ou bairro: sem caixa, acento e pontuação, e com
    as abreviações comuns por extenso."""
    base = _PONTUACAO.sub(" ", _sem_acento(_APOSTROFO.sub("", str(texto or ""))))
    saida = []
    for posicao, palavra in enumerate(base.split()):
        if posicao == 0 and palavra in _TIPOS_VIA:
            saida.append(_TIPOS_VIA[palavra])
            continue
        if posicao == 0 and palavra in _TIPOS_BAIRRO:
            saida.append(_TIPOS_BAIRRO[palavra])
            continue
        if palavra == "ns":
            saida.extend(("nossa", "senhora"))
            continue
        palavra = _TITULOS.get(palavra, palavra)
        if palavra == "senhora" and saida and saida[-1] in ("n", "nsa"):
            saida[-1] = "nossa"
        saida.append(palavra)
    return " ".join(saida)


def palavras_distintivas(texto):
    return frozenset(
        palavra for palavra in normalizar_endereco(texto).split()
        if palavra not in _PALAVRAS_DE_TIPO and palavra not in _PARTICULAS
    )


def bairros_equivalentes(a, b):
    """Mesmo bairro escrito de dois jeitos: iguais depois de normalizar, ou as
    palavras que distinguem um estão todas no outro ("Arco Iris" e "Parque
    Arco Íris"; "Vila das Graças" e "Vila Nossa Senhora das Graças"). Só faz
    sentido entre bairros da mesma rua (ver o topo)."""
    normal_a, normal_b = normalizar_endereco(a), normalizar_endereco(b)
    if not normal_a or not normal_b:
        return False
    if normal_a == normal_b:
        return True
    distintivas_a, distintivas_b = palavras_distintivas(a), palavras_distintivas(b)
    return bool(distintivas_a) and bool(distintivas_b) and (
        distintivas_a <= distintivas_b or distintivas_b <= distintivas_a
    )

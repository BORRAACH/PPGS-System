"""Limpeza do texto que o cliente escreveu."""

import re
import unicodedata

_PONTUACAO = re.compile(r"[^a-z0-9]+")


def limpar(valor):
    """Uma linha de texto comum, segura para a tela, a comanda e o disco.

    - caracteres de controle saem: ESC e GS são o começo dos comandos da
      impressora (cortar papel, abrir a gaveta), e uma quebra de linha no nome
      permitiria escrever uma linha falsa na comanda ("Status: PG");
    - "<" e ">" saem: o Text da QML interpreta HTML sozinho quando o texto
      parece HTML, e um <img> no nome faria o programa acessar a internet."""
    limpo = []
    for caractere in unicodedata.normalize("NFC", valor):
        categoria = unicodedata.category(caractere)
        if caractere in "<>" or categoria == "Cf":
            continue
        limpo.append(" " if categoria[0] in "CZ" else caractere)
    return " ".join("".join(limpo).split())


def chave(valor):
    """Nome comparável: "Jardim dos Estados" e "JARDIM  DOS ESTADOS" são
    iguais. É o que forma o código de um item; para bairro e rua, ver lugares."""
    base = unicodedata.normalize("NFD", str(valor or "")).encode("ascii", "ignore").decode().lower()
    return _PONTUACAO.sub("-", base).strip("-")


def brl(centavos):
    sinal = "-" if centavos < 0 else ""
    return f"{sinal}R$ {abs(centavos) // 100},{abs(centavos) % 100:02d}"

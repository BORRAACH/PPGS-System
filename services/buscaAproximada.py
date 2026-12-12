"""Busca aproximada: o plano B quando o termo digitado não casa com nada.

Espelho de qml/components/BuscaAproximada.js — a explicação completa do
algoritmo está lá. As duas implementações têm que dar a mesma ordem: senão
"farngo" acha uma coisa na tela de Pizzas e outra no Ctrl+S.

Resumo: para cada palavra do termo, a palavra mais parecida do alvo, por
(letras em comum com repetição, maior subsequência comum, posição da palavra
no alvo, diferença de tamanho). Uma palavra do termo sem ao menos 60% das
letras em alguma palavra do alvo tira o item da lista. Só é chamada quando a busca exata ficou vazia,
então não pesa no caminho comum.

Recebe textos JÁ normalizados (buscaCardapio.normalizar): normalizar de novo
a cada item, a cada tecla, seria o custo que o índice existe para evitar.
"""

import math
from collections import Counter

MINIMO_LETRAS = 3
FRACAO_MINIMA = 0.6


def _palavras(texto):
    return (texto or "").split()


def aciona(termo):
    """O termo (normalizado) tem letras suficientes para aproximar?"""
    return sum(len(p) for p in _palavras(termo)) >= MINIMO_LETRAS


def _lcs(a, b):
    """Maior subsequência comum, com uma linha só de DP."""
    linha = [0] * (len(a) + 1)
    for c in b:
        diagonal = 0
        for j in range(1, len(a) + 1):
            acima = linha[j]
            if a[j - 1] == c:
                linha[j] = diagonal + 1
            elif linha[j - 1] > acima:
                linha[j] = linha[j - 1]
            diagonal = acima
    return linha[len(a)]


def _pontuar_palavras(palavras_termo, palavras_alvo):
    if not palavras_termo or not palavras_alvo:
        return None

    comuns = ordem = palavra = distancia = 0
    for termo in palavras_termo:
        contagem = Counter(termo)
        minimo = math.ceil(len(termo) * FRACAO_MINIMA)
        melhor = None  # (comuns, ordem, posição da palavra no alvo, distancia)

        for posicao, alvo in enumerate(palavras_alvo):
            # str.count roda em C: um laço por letra distinta do termo sai bem
            # mais barato que montar um Counter por palavra do alvo.
            c = sum(min(n, alvo.count(letra)) for letra, n in contagem.items())
            # A etapa barata decide se a cara roda.
            if c < minimo or (melhor is not None and c < melhor[0]):
                continue
            o = _lcs(termo, alvo)
            # Com letras e ordem empatadas fica a palavra que veio antes (o
            # laço anda do começo para o fim e só troca quando melhora) —
            # mesma regra do lado JS.
            if melhor is None or (c, o) > melhor[:2]:
                melhor = (c, o, posicao, abs(len(alvo) - len(termo)))

        # Uma palavra do termo sem par derruba o item inteiro.
        if melhor is None:
            return None

        comuns += melhor[0]
        ordem += melhor[1]
        palavra += melhor[2]
        distancia += melhor[3]

    return (comuns, ordem, palavra, distancia)


def pontuar(termo, alvo):
    """(comuns, ordem, palavra, distancia) de `alvo` contra `termo`, ou None abaixo do
    limiar. Os dois já normalizados."""
    return _pontuar_palavras(_palavras(termo), _palavras(alvo))


def ordenar(itens, termo, texto_de):
    """Os `itens` que passam no limiar, do mais parecido para o menos; o
    empate fica na ordem em que vieram (o sort do Python é estável)."""
    if not aciona(termo):
        return []

    palavras_termo = _palavras(termo)
    achados = []
    for item in itens:
        pontos = _pontuar_palavras(palavras_termo, _palavras(texto_de(item)))
        if pontos is not None:
            achados.append((pontos, item))

    achados.sort(key=lambda par: (-par[0][0], -par[0][1], par[0][2], par[0][3]))
    return [item for _, item in achados]

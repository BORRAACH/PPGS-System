"""A probabilidade de a pizzaria aceitar uma entrega em cada bairro.

Não existe uma distância exata a partir da qual não se entrega: quem decide é o
atendente, pensando em quanto tempo o motoboy ficaria fora. Este modelo aprende
com essas decisões. A conta tem dois passos.

1. SÓ PELO TEMPO DE VIAGEM. Com t = minutos da pizzaria até o bairro:

       p0(t) = média de 1 / (1 + e^((t - T) / S))

   T é o tempo em que a chance é de 50%, e S o quanto a passagem de "sim" para
   "não" é gradual. Nenhum dos dois é digitado: cada par (T, S) de uma grade
   pesa conforme explica os bairros que se sabe que aceitam ou recusam
   (regressão logística bayesiana). Os dois grupos pesam igual, para dezenas de
   bairros aceitos não abafarem os poucos recusados.

2. PELO QUE JÁ ACONTECEU ALI E NOS VIZINHOS:

       p(b) = (K p0 + soma de v(b,j) A(j)) / (K + soma de v(b,j) (A(j) + R(j)))

   A(j) e R(j) são as entregas e as recusas do bairro j. As antigas valem menos
   (metade a cada MEIA_VIDA_DIAS) e o total satura em SATURACAO, porque a
   centésima entrega não ensina tanto quanto a terceira. v(b,j) vale 1 no
   próprio bairro e cai com a distância até o vizinho: é o que distingue dois
   lugares igualmente longes em direções diferentes. K é quantas entregas vale a
   opinião do passo 1: com poucos dados manda o tempo; com muitos, o histórico.

   É a média de uma distribuição Beta, que também diz o quanto se tem certeza.

Um bairro da lista "nunca entregamos" tem probabilidade zero, e ainda ensina os
dois passos sobre os outros.

Só contas: não lê arquivos nem conhece a interface."""

import math
from dataclasses import dataclass

# Quantas entregas vale a opinião do tempo de viagem.
K = 4.0
SATURACAO = 12.0
MEIA_VIDA_DIAS = 180.0
# Até onde um bairro fala pelo vizinho: a 1 km vale 1/3; a 2 km, quase nada.
ALCANCE_KM = 0.7
# Quantas recusas vale estar na lista "nunca entregamos".
PESO_NUNCA = 8.0

_TEMPOS = [x * 0.5 for x in range(2, 81)]  # T, de 1 a 40 min
_SUAVIDADES = [0.4, 0.6, 0.9, 1.3, 1.9]  # S, em minutos
# Antes de qualquer dado: perto de 12 min, com muita incerteza.
_T_INICIAL, _T_DESVIO = 12.0, 6.0

# Abaixo disto o site já diz que não entrega; acima, quem decide é o atendente.
# É baixo de propósito: um "não" errado perde a venda, e um "a confirmar" custa
# só uma mensagem.
LIMIAR_RECUSA = 0.15


@dataclass(frozen=True)
class Bairro:
    """Posição em km num plano local; minutos de viagem desde a pizzaria
    (infinito: não há caminho). Os três None quando não se sabe onde ele fica."""

    x: float | None
    y: float | None
    minutos: float | None
    entregas: float = 0.0
    recusas: float = 0.0
    nunca: bool = False


@dataclass(frozen=True)
class Resultado:
    probabilidade: float
    # Só pelo tempo de viagem, antes do histórico.
    pelo_tempo: float
    # Desvio da Beta: perto de 0 é certeza; 0.2 é palpite.
    incerteza: float


def peso_no_tempo(dias):
    """Quanto ainda vale algo que aconteceu há tantos dias."""
    return 0.5 ** (max(dias, 0.0) / MEIA_VIDA_DIAS)


def _saturar(bairro):
    """(A, R) do bairro, com o total limitado e a proporção mantida."""
    a = 0.0 if bairro.nunca else bairro.entregas
    r = bairro.recusas + (PESO_NUNCA if bairro.nunca else 0.0)
    total = a + r
    if total <= 0:
        return 0.0, 0.0
    fator = SATURACAO / (SATURACAO + total)
    return a * fator, r * fator


def _logistica(x):
    # Longe do zero a exponencial estoura; o valor já é 0 ou 1.
    return 1 / (1 + math.exp(min(max(x, -60.0), 60.0)))


def _vizinhanca(um, outro):
    if um is outro:
        return 1.0
    if um.x is None or outro.x is None:
        return 0.0
    return math.exp(-0.5 * ((um.x - outro.x) ** 2 + (um.y - outro.y) ** 2) / ALCANCE_KM ** 2)


def _curva(bairros, evidencias):
    """[(peso, T, S)]: o quanto cada curva explica os bairros conhecidos."""
    # Cada bairro é um voto, dividido entre "aceita" e "recusa"; um com uma
    # entrega só vota com menos força.
    votos = []
    for bairro, (a, r) in zip(bairros, evidencias):
        if a + r > 0 and bairro.minutos is not None and math.isfinite(bairro.minutos):
            forca = (a + r) / (a + r + 1)
            votos.append((bairro.minutos, forca * a / (a + r), forca * r / (a + r)))
    sim, nao = sum(v[1] for v in votos), sum(v[2] for v in votos)
    # O grupo menor pesa como se fosse metade dos votos, até este limite: um
    # bairro sozinho não pode valer por cinquenta.
    reforco = 8.0
    peso_sim = min(max(nao / sim, 1.0), reforco) if sim else 1.0
    peso_nao = min(max(sim / nao, 1.0), reforco) if nao else 1.0

    curvas = []
    for t50 in _TEMPOS:
        inicial = -0.5 * ((t50 - _T_INICIAL) / _T_DESVIO) ** 2
        for suavidade in _SUAVIDADES:
            log = inicial
            for minutos, a, r in votos:
                p = min(max(_logistica((minutos - t50) / suavidade), 1e-4), 1 - 1e-4)
                log += peso_sim * a * math.log(p) + peso_nao * r * math.log(1 - p)
            curvas.append((log, t50, suavidade))
    maior = max(log for log, _, _ in curvas)
    pesos = [(math.exp(log - maior), t50, s) for log, t50, s in curvas]
    soma = sum(peso for peso, _, _ in pesos)
    # As que não explicam nada só gastariam tempo.
    return [(peso / soma, t50, s) for peso, t50, s in pesos if peso > 1e-4]


def calcular(bairros):
    """Um Resultado para cada Bairro, na mesma ordem."""
    evidencias = [_saturar(b) for b in bairros]
    curva = _curva(bairros, evidencias)
    total_da_curva = sum(peso for peso, _, _ in curva)
    com_dados = [(b, a, r) for b, (a, r) in zip(bairros, evidencias) if a + r > 0]

    resultados = []
    for bairro in bairros:
        if bairro.minutos is None:
            p0 = 0.5
        elif math.isinf(bairro.minutos):
            p0 = 0.0
        else:
            p0 = sum(p * _logistica((bairro.minutos - t) / s) for p, t, s in curva) / total_da_curva
        sim, nao = K * p0, K * (1 - p0)
        for outro, a, r in com_dados:
            vizinhanca = _vizinhanca(bairro, outro)
            sim += vizinhanca * a
            nao += vizinhanca * r
        total = sim + nao
        p = 0.0 if bairro.nunca else sim / total
        desvio = 0.0 if bairro.nunca else math.sqrt(p * (1 - p) / (total + 1))
        resultados.append(Resultado(p, p0, desvio))
    return resultados


def tempo_de_meio(bairros):
    """O T mais provável: os minutos em que a chance, só pelo tempo, é 50%."""
    curva = _curva(bairros, [_saturar(b) for b in bairros])
    return sum(peso * t for peso, t, _ in curva) / sum(peso for peso, _, _ in curva)

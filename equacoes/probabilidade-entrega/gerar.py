"""Refaz os números, as tabelas e as figuras do documento, com o código real do
modelo (services/probabilidadeEntrega.py). Na raiz do projeto:

    .venv/bin/python equacoes/probabilidade-entrega/gerar.py           # dos dados guardados
    .venv/bin/python equacoes/probabilidade-entrega/gerar.py --medir   # mede a cidade de novo

--medir usa o cadastro do IBGE, o mapa de ruas e a localização da pizzaria desta
máquina. Rode-o depois de definir o endereço certo na tela Rede. Depois deste,
monte o PDF (ver equacoes/README.md)."""

import base64
import csv
import math
import os
import random
import re
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, RAIZ)

from services import probabilidadeEntrega as m  # noqa: E402

ENTREGUES = ["Estiva", "Areao", "Jardim Garcez", "Jardim California"]
NUNCA = ["Cecap", "Cecap I", "Cecap II", "Cecap III"]
MOSTRADOS = ["Centro", "Estiva", "Jardim California", "Areao", "Jardim Garcez", "Parque Tres Marias",
             "Jardim Gurilandia", "Sao Goncalo", "Jardim Marlene Miranda", "Barreiro", "Quiririm", "Cecap", "Registro"]
# O cadastro do IBGE vem sem acentos.
ACENTOS = {
    "Areao": "Areão", "Jardim California": "Jardim Califórnia", "Parque Tres Marias": "Parque Três Marias",
    "Jardim Gurilandia": "Jardim Gurilândia", "Sao Goncalo": "São Gonçalo",
}
JANELA_KM = 8.0

TINTA, TINTA2, GRADE, FUNDO = "#191919", "#666666", "#e2e2e2", "#ffffff"
AZUL, LARANJA, VERDE = "#257de0", "#f47230", "#00b894"
RAMPA = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0", "#2370cd",
         "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]


def nome(b):
    return ACENTOS.get(b, b)


def num(x, casas=1):
    return f"{x:.{casas}f}".replace(".", ",").replace("-", "\N{MINUS SIGN}")


# ---------- Dados ----------

def medir():
    from PyQt6.QtCore import QLineF, Qt
    from PyQt6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen
    from services import areaEntrega, cnefe, grafoRuas
    from services.enderecoFormatado import normalizar_endereco

    marca = areaEntrega._marca()
    levantado = areaEntrega._levantar(marca)["bairros"]
    if not levantado:
        sys.exit("Faltam a localização, o cadastro do IBGE ou o mapa de ruas nesta máquina.")
    casas = {}
    for b, lista in cnefe.casas_por_bairro().items():
        casas[normalizar_endereco(b)] = len(lista)
    linhas = sorted(((b["nome"], casas[c], round(b["x"], 2), round(b["y"], 2), round(b["minutos"], 2))
                     for c, b in levantado.items() if math.isfinite(b["minutos"])), key=lambda linha: linha[4])
    with open(os.path.join(AQUI, "dados", "bairros.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([("bairro", "casas", "x_km", "y_km", "minutos"), *linhas])

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QGuiApplication.instance() or QGuiApplication([])  # noqa: F841
    grafo, lado = grafoRuas.ler_cache(*marca[:2]), 1300
    escala, por_lon = lado / (2 * JANELA_KM), 110.574 * math.cos(math.radians(marca[0]))
    px = [(lado / 2 + (lo - marca[1]) * por_lon * escala, lado / 2 - (la - marca[0]) * 110.574 * escala)
          for la, lo in zip(grafo.lat, grafo.lon)]
    imagem = QImage(lado, lado, QImage.Format.Format_Grayscale8)
    imagem.fill(Qt.GlobalColor.white)
    pintor = QPainter(imagem)
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
    pintor.setPen(QPen(QColor("#c9c9c9"), 1.4))
    for v, a in enumerate(px):
        for i in range(grafo.inicio[v], grafo.inicio[v + 1]):
            b = px[grafo.destino[i]]
            if max(abs(a[0] - lado / 2), abs(a[1] - lado / 2)) < lado * 0.55:
                pintor.drawLine(QLineF(*a, *b))
    pintor.end()
    imagem.save(os.path.join(AQUI, "figuras", "ruas.png"))


def ler():
    with open(os.path.join(AQUI, "dados", "bairros.csv"), encoding="utf-8") as f:
        return [{"b": r["bairro"], "n": int(r["casas"]), "x": float(r["x_km"]), "y": float(r["y_km"]),
                 "t": float(r["minutos"])} for r in csv.DictReader(f)]


def gravar(arquivo, cabecalho, linhas):
    with open(os.path.join(AQUI, "dados", arquivo), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([cabecalho, *linhas])


# ---------- Figuras ----------

class Svg:
    def __init__(self, largura, altura):
        self.l, self.a, self.p = largura, altura, []

    def add(self, texto):
        self.p.append(texto)

    def texto(self, x, y, t, tam=12, cor=TINTA2, ancora="start", peso="normal", halo=False, giro=0):
        estilo = f' stroke="{FUNDO}" stroke-width="3.5" stroke-linejoin="round" paint-order="stroke"' if halo else ""
        girado = f' transform="rotate({giro} {x:.1f} {y:.1f})"' if giro else ""
        t = str(t).replace("&", "&amp;").replace("<", "&lt;")
        if halo:  # o rsvg ignora paint-order: o contorno vai antes
            self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tam}" fill="{FUNDO}" text-anchor="{ancora}" '
                     f'font-weight="{peso}"{estilo}{girado}>{t}</text>')
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tam}" fill="{cor}" text-anchor="{ancora}" '
                 f'font-weight="{peso}"{girado}>{t}</text>')

    def linha(self, pontos, cor, largura=2.0, traco=""):
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pontos)
        tr = f' stroke-dasharray="{traco}"' if traco else ""
        self.add(f'<polyline points="{d}" fill="none" stroke="{cor}" stroke-width="{largura}" '
                 f'stroke-linejoin="round" stroke-linecap="round"{tr}/>')

    def ponto(self, x, y, cor, r=5):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{cor}" stroke="{FUNDO}" stroke-width="1.6"/>')

    def xis(self, x, y, cor, r=5):
        for largura, c in ((5, FUNDO), (2.4, cor)):
            self.add(f'<path d="M{x-r:.1f} {y-r:.1f}L{x+r:.1f} {y+r:.1f}M{x-r:.1f} {y+r:.1f}L{x+r:.1f} {y-r:.1f}" '
                     f'stroke="{c}" stroke-width="{largura}" stroke-linecap="round"/>')

    def salvar(self, arquivo):
        base = os.path.join(AQUI, "figuras", arquivo)
        with open(base + ".svg", "w", encoding="utf-8") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                    f'width="{self.l}" height="{self.a}" viewBox="0 0 {self.l} {self.a}" font-family="Noto Sans, '
                    f'DejaVu Sans, sans-serif"><rect width="100%" height="100%" fill="{FUNDO}"/>' + "".join(self.p) + "</svg>")
        subprocess.run(["rsvg-convert", "-f", "pdf", "-o", base + ".pdf", base + ".svg"], check=True)


class Eixos:
    """Um par de eixos dentro de um Svg."""

    def __init__(self, svg, caixa, x, y, xs, ys, rotulo_x="", rotulo_y="", fx=num, fy=num):
        self.s, (self.x0, self.y0, self.x1, self.y1), self.x, self.y = svg, caixa, x, y
        for v in ys:
            svg.add(f'<line x1="{self.x0}" x2="{self.x1}" y1="{self.py(v):.1f}" y2="{self.py(v):.1f}" '
                    f'stroke="{GRADE}" stroke-width="1"/>')
            svg.texto(self.x0 - 7, self.py(v) + 4, fy(v), 11, ancora="end")
        svg.add(f'<line x1="{self.x0}" x2="{self.x1}" y1="{self.y1}" y2="{self.y1}" stroke="#9a9a9a" stroke-width="1"/>')
        for v in xs:
            svg.texto(self.px(v), self.y1 + 17, fx(v), 11, ancora="middle")
        svg.texto((self.x0 + self.x1) / 2, self.y1 + 36, rotulo_x, 12, TINTA, "middle")
        if rotulo_y:
            svg.texto(self.x0, self.y0 - 12, rotulo_y, 12, TINTA)

    def px(self, v):
        return self.x0 + (v - self.x[0]) / (self.x[1] - self.x[0]) * (self.x1 - self.x0)

    def py(self, v):
        return self.y1 - (v - self.y[0]) / (self.y[1] - self.y[0]) * (self.y1 - self.y0)

    def curva(self, f, cor, traco="", passos=240):
        xs = [self.x[0] + i * (self.x[1] - self.x[0]) / passos for i in range(passos + 1)]
        self.s.linha([(self.px(x), self.py(f(x))) for x in xs], cor, 2.2, traco)


def inteiro(v):
    return num(v, 0)


def pct(v):
    return f"{v * 100:.0f}%"


def legenda(svg, x, y, itens):
    for cor, forma, texto in itens:
        if forma == "linha":
            svg.linha([(x, y - 4), (x + 20, y - 4)], cor, 2.4)
        elif forma == "traco":
            svg.linha([(x, y - 4), (x + 20, y - 4)], cor, 1.8, "6 4")
        elif forma == "xis":
            svg.xis(x + 10, y - 4, cor, 4)
        elif forma == "barra":
            svg.add(f'<rect x="{x+6}" y="{y-10}" width="12" height="12" rx="2" fill="{cor}"/>')
        else:
            svg.ponto(x + 10, y - 4, cor)
        svg.texto(x + 27, y, texto, 12, TINTA)
        x += 27 + 6.6 * len(texto) + 22


def mapa(arquivo, bairros, valor, minimo, maximo, titulo, rotulos, formatar, nunca):
    lado = 560
    s = Svg(lado + 120, lado)
    with open(os.path.join(AQUI, "figuras", "ruas.png"), "rb") as f:
        png = base64.b64encode(f.read()).decode()
    s.add(f'<image x="0" y="0" width="{lado}" height="{lado}" xlink:href="data:image/png;base64,{png}"/>')
    p = lambda km, sinal: lado / 2 + sinal * km * lado / (2 * JANELA_KM)  # noqa: E731
    dentro = [b for b in bairros if max(abs(b["x"]), abs(b["y"])) < JANELA_KM - 0.15]
    for b in sorted(dentro, key=lambda b: -b["n"]):
        v = min(max((valor(b) - minimo) / (maximo - minimo), 0), 1)
        s.ponto(p(b["x"], 1), p(b["y"], -1), RAMPA[round(v * (len(RAMPA) - 1))], 3.2 + min(b["n"], 3500) ** 0.5 / 11)
    for b in dentro:
        if b["b"] in nunca:
            s.xis(p(b["x"], 1), p(b["y"], -1), TINTA, 5)
    for b in dentro:
        if b["b"] in rotulos:
            dx, dy, ancora = rotulos[b["b"]]
            s.texto(p(b["x"], 1) + dx, p(b["y"], -1) + dy, nome(b["b"]), 12, TINTA, ancora, "bold", halo=True)
    s.add(f'<path d="M{lado/2-7} {lado/2}h14M{lado/2} {lado/2-7}v14" stroke="{FUNDO}" stroke-width="5"/>'
          f'<path d="M{lado/2-7} {lado/2}h14M{lado/2} {lado/2-7}v14" stroke="{TINTA}" stroke-width="2.2"/>')
    km = 2 * lado / (2 * JANELA_KM)
    s.add(f'<rect x="10" y="{lado-34}" width="{km+20}" height="28" fill="{FUNDO}"/>')
    s.linha([(20, lado - 12), (20 + km, lado - 12)], TINTA, 2)
    s.texto(20 + km / 2, lado - 18, "2 km", 11, TINTA, "middle")
    x, alto = lado + 18, 16
    for i, linha in enumerate(titulo):
        s.texto(x, 16 + 15 * i, linha, 12, TINTA)
    topo = 16 + 15 * len(titulo)
    for i, cor in enumerate(reversed(RAMPA)):
        s.add(f'<rect x="{x}" y="{topo+i*alto}" width="16" height="{alto-1}" fill="{cor}"/>')
    fim = topo + len(RAMPA) * alto
    for fracao in (0, 0.5, 1):
        s.texto(x + 23, fim - fracao * (fim - topo - alto) - 4, formatar(minimo + fracao * (maximo - minimo)), 11)
    s.add(f'<path d="M{x+1} {fim+26}h14M{x+8} {fim+19}v14" stroke="{TINTA}" stroke-width="2.2"/>')
    s.texto(x + 23, fim + 30, "referência", 11, TINTA)
    s.xis(x + 8, fim + 48, TINTA, 5)
    s.texto(x + 23, fim + 52, "“nunca”", 11, TINTA)
    s.texto(x, fim + 76, "Tamanho do", 11)
    s.texto(x, fim + 90, "ponto: casas", 11)
    s.salvar(arquivo)


# ---------- Exemplo ----------

def exemplo(dados):
    return [m.Bairro(b["x"], b["y"], b["t"], entregas=1.0 if b["b"] in ENTREGUES else 0.0, nunca=b["b"] in NUNCA)
            for b in dados]


def densidade_beta(a, b):
    c = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    return lambda p: 0.0 if not 0 < p < 1 else math.exp(c + (a - 1) * math.log(p) + (b - 1) * math.log(1 - p))


# ---------- Simulação ----------

def simular(G, semente, pedidos, registradas):
    """Uma pizzaria inventada: um limite gradual de tempo, exceções por região,
    e os pedidos que ela recebeu. Devolve os erros, ou None se ela não teria
    nenhum bairro "nunca"."""
    g = random.Random(semente)
    T, S = g.uniform(6, 11), g.uniform(0.3, 1.2)
    centros = [(g.choice(G), g.uniform(-3, 3)) for _ in range(5)]
    verdade = []
    for r in G:
        z = (T - r["t"]) / S + sum(
            f * math.exp(-0.5 * ((c["x"] - r["x"]) ** 2 + (c["y"] - r["y"]) ** 2) / 0.8 ** 2) for c, f in centros)
        verdade.append(m._logistica(-z))
    nunca = set(sorted((i for i, p in enumerate(verdade) if p < 0.03 and G[i]["t"] < T + 5), key=lambda i: -G[i]["n"])[:6])
    if not nunca:
        return None
    aceitas, recusas = [0] * len(G), [0] * len(G)
    for i in g.choices(range(len(G)), [r["n"] for r in G], k=pedidos):
        if i in nunca:
            continue
        if g.random() < verdade[i]:
            aceitas[i] += 1
        elif g.random() < registradas:
            recusas[i] += 1
    x = m.calcular([m.Bairro(r["x"], r["y"], r["t"], aceitas[i], recusas[i], i in nunca) for i, r in enumerate(G)])
    casas, corte = sum(r["n"] for r in G), min(G[i]["t"] for i in nunca)

    def parte(condicao):
        return sum(r["n"] for i, r in enumerate(G) if condicao(i)) / casas
    return {
        "modelo": parte(lambda i: (x[i].probabilidade >= 0.5) != (verdade[i] >= 0.5)),
        "raio": parte(lambda i: (G[i]["t"] < corte) != (verdade[i] >= 0.5)),
        "brier": sum(r["n"] * (x[i].probabilidade - verdade[i]) ** 2 for i, r in enumerate(G)) / casas,
        "auto": parte(lambda i: x[i].probabilidade < m.LIMIAR_RECUSA),
        "perdidas": parte(lambda i: x[i].probabilidade < m.LIMIAR_RECUSA and verdade[i] >= 0.5),
    }


def media(G, pedidos, registradas, lojas=80):
    r = [e for e in (simular(G, s, pedidos, registradas) for s in range(lojas)) if e]
    return {c: sum(e[c] for e in r) / len(r) for c in r[0]}, len(r)


# ---------- Tudo ----------

def tabela(arquivo, colunas, cabecalho, linhas):
    corpo = [" & ".join(linha) + r" \\" for linha in linhas]
    with open(os.path.join(AQUI, "tabelas", arquivo), "w", encoding="utf-8") as f:
        f.write("% Gerado por gerar.py\n" + rf"\begin{{tabular}}{{{colunas}}}" + "\n\\toprule\n" + " & ".join(cabecalho)
                + " \\\\\n\\midrule\n" + "\n".join(corpo) + "\n\\bottomrule\n\\end{tabular}\n")


def main():
    if "--medir" in sys.argv:
        medir()
    dados = ler()
    G = [b for b in dados if b["n"] >= 20]
    indice = {b["b"]: i for i, b in enumerate(dados)}
    bairros = exemplo(dados)
    evidencias = [m._saturar(b) for b in bairros]
    curva = m._curva(bairros, evidencias)
    resultado = m.calcular(bairros)
    T = m.tempo_de_meio(bairros)
    S = sum(p * s for p, _, s in curva) / sum(p for p, _, _ in curva)
    soma = sum(p for p, _, _ in curva)
    p0 = lambda t: sum(p * m._logistica((t - a) / s) for p, a, s in curva) / soma  # noqa: E731
    sem_dados = m._curva([], [])
    p0_antes = lambda t: sum(p * m._logistica((t - a) / s) for p, a, s in sem_dados) / sum(p for p, _, _ in sem_dados)  # noqa: E731
    v = {}

    # Mapas
    lugares = {"Centro": (-11, 16, "end"), "Estiva": (-9, -8, "end"), "Areao": (-10, 4, "end"),
               "Jardim Garcez": (-10, 13, "end"), "Jardim California": (9, 14, "start"), "Cecap": (10, 16, "start"),
               "Quiririm": (10, -8, "start"), "Barreiro": (9, 14, "start"), "Jardim Gurilandia": (10, -6, "start"),
               "Parque Tres Marias": (12, 18, "start"), "Jardim Marlene Miranda": (10, 12, "start")}
    mapa("mapa-tempo", dados, lambda b: b["t"], 0, 16, ["Minutos", "de carro"], lugares, inteiro, NUNCA)
    chance = {b["b"]: r.probabilidade for b, r in zip(dados, resultado)}
    mapa("mapa-chance", dados, lambda b: chance[b["b"]], 0, 1, ["Chance de", "aceitar, no", "exemplo"], lugares, pct, NUNCA)

    # O caminho da conta
    s = Svg(760, 250)
    caixas = {"casas": (0, 0, "Casas e ruas", "IBGE e OpenStreetMap"), "min": (1, 0, "Minutos", "t, de carro"),
              "curva": (2, 0, "Curva do tempo", "passos 1 e 2: p₀"), "hist": (0, 1, "Histórico", "entregas, recusas,", "lista “nunca”"),
              "evid": (1, 1, "Evidência", "passo 3: a e r"), "pos": (0, 2, "Posição", "centro do bairro"),
              "viz": (2, 2, "Vizinhança", "passo 4: v"), "beta": (3, 1, "Distribuição Beta", "passo 5: p e ±"),
              "dec": (4, 1, "Decisão", "taxa, a confirmar", "ou não entrega")}
    lugar = lambda c: (caixas[c][0] * 156, 8 + caixas[c][1] * 84)  # noqa: E731
    for de, para in (("casas", "min"), ("min", "curva"), ("hist", "evid"), ("evid", "curva"), ("evid", "beta"), ("pos", "viz"),
                     ("viz", "beta"), ("curva", "beta"), ("beta", "dec")):
        (ax, ay), (bx, by) = lugar(de), lugar(para)
        x1, y1, x2, y2 = ax + 132, ay + 32, bx - 2, by + 32 + (ay > by) * 16
        if para == "beta" and de != "evid":
            y2 = by + (14 if de == "curva" else 50)
        meio = bx - 12
        s.linha([(x1, y1), (meio, y1), (meio, y2), (x2 - 5, y2)], "#8a8a8a", 1.5)
        s.add(f'<path d="M{x2} {y2}l-7 -4v8z" fill="#8a8a8a"/>')
    for c, (_, _, t, *sub) in caixas.items():
        x, y = lugar(c)
        passo = c in ("curva", "evid", "viz", "beta")
        s.add(f'<rect x="{x}" y="{y}" width="132" height="64" rx="5" fill="{"#dcebfc" if passo else "#f1f1f1"}"/>')
        s.texto(x + 66, y + (22 if len(sub) > 1 else 28), t, 12.5, TINTA, "middle", "bold")
        for k, linha in enumerate(sub):
            s.texto(x + 66, y + (38 if len(sub) > 1 else 46) + 14 * k, linha, 11, TINTA2, "middle")
    s.salvar("caminho")

    # Distância x tempo
    s = Svg(640, 330)
    e = Eixos(s, (48, 34, 620, 280), (0, 10), (0, 18), range(0, 11, 2), range(0, 19, 3), "Distância em linha reta (km)",
              "Minutos de carro", inteiro, inteiro)
    reta = {b["b"]: math.hypot(b["x"], b["y"]) for b in dados}
    for b in G:
        if reta[b["b"]] < 10 and b["t"] < 18:
            s.ponto(e.px(reta[b["b"]]), e.py(b["t"]), AZUL, 4)
    faixa = [b for b in G if 3.5 <= reta[b["b"]] <= 4.5]
    rapido, lento = min(faixa, key=lambda b: b["t"]), max(faixa, key=lambda b: b["t"])
    for b, dy in ((rapido, 26), (lento, -12)):
        s.ponto(e.px(reta[b["b"]]), e.py(b["t"]), LARANJA, 6)
        s.texto(e.px(reta[b["b"]]), e.py(b["t"]) + dy, f"{nome(b['b'])}: {num(b['t'])} min", 12, TINTA, "middle", halo=True)
    s.salvar("distancia-tempo")
    v |= {"vRapidoNome": nome(rapido["b"]), "vRapidoKm": num(reta[rapido["b"]]), "vRapidoMin": num(rapido["t"]),
          "vLentoNome": nome(lento["b"]), "vLentoKm": num(reta[lento["b"]]), "vLentoMin": num(lento["t"])}

    # Logística
    s = Svg(640, 320)
    e = Eixos(s, (48, 48, 620, 270), (0, 20), (0, 1), range(0, 21, 5), (0, .25, .5, .75, 1), "Minutos de carro (t)", "", inteiro, pct)
    for largura, cor in zip((0.6, 1.3, 3.0), (AZUL, LARANJA, VERDE)):
        e.curva(lambda t, largura=largura: m._logistica((t - 10) / largura), cor)
    s.linha([(e.px(10), e.y0), (e.px(10), e.y1)], TINTA2, 1.5, "6 4")
    s.texto(e.px(10) + 8, e.y0 + 12, "T = 10 min", 12, TINTA, halo=True)
    legenda(s, 48, 20, [(AZUL, "linha", "S = 0,6 min"), (LARANJA, "linha", "S = 1,3 min"), (VERDE, "linha", "S = 3,0 min")])
    s.salvar("logistica")

    # T antes e depois dos dados
    def marginal(c):
        total, saida = sum(p for p, _, _ in c), {t: 0.0 for t in m._TEMPOS}
        for p, t, _ in c:
            saida[t] += p / total
        return saida
    antes, depois = marginal(sem_dados), marginal(curva)
    s = Svg(640, 320)
    topo = math.ceil(max(depois.values()) * 20) / 20
    e = Eixos(s, (48, 48, 620, 270), (0, 25), (0, topo), range(0, 26, 5), [i * .05 for i in range(round(topo / .05) + 1)],
              "T, o tempo em que a chance é de 50% (min)", "", inteiro, pct)
    s.linha([(e.px(t), e.py(p)) for t, p in antes.items() if t <= 25], LARANJA, 2.2)
    s.linha([(e.px(t), e.py(p)) for t, p in depois.items() if t <= 25], AZUL, 2.2)
    legenda(s, 48, 20, [(LARANJA, "linha", "Antes dos dados"), (AZUL, "linha", "Depois dos dados do exemplo")])
    s.salvar("posterior-t")

    # Curva ajustada
    s = Svg(640, 340)
    e = Eixos(s, (48, 48, 620, 290), (0, 20), (0, 1), range(0, 21, 5), (0, .25, .5, .75, 1), "Minutos de carro (t)", "", inteiro, pct)
    e.curva(p0_antes, TINTA2, "6 4")
    e.curva(p0, AZUL)
    for b in dados:
        if b["b"] in ENTREGUES:
            s.ponto(e.px(b["t"]), e.py(1), LARANJA)
        elif b["b"] in NUNCA:
            s.xis(e.px(b["t"]), e.py(0), TINTA)
    legenda(s, 48, 20, [(AZUL, "linha", "Ajustada ao exemplo"), (TINTA2, "traco", "Sem dado nenhum"), (LARANJA, "ponto", "Entregamos"),
                        (TINTA, "xis", "Nunca entregamos")])
    s.salvar("curva-ajustada")

    # Os três pesos
    s = Svg(680, 250)
    for i, (f, fim, marcas, rx, ry, fy, ymax, ys) in enumerate((
        (lambda d: math.exp(-0.5 * d * d / m.ALCANCE_KM ** 2), 2.5, (0, 1, 2), "Distância (km)", "Peso do vizinho, v", pct, 1, (0, .5, 1)),
        (m.peso_no_tempo, 720, (0, 180, 360, 540, 720), "Idade (dias)", "Peso da idade, w", pct, 1, (0, .5, 1)),
        (lambda x: x * m.SATURACAO / (m.SATURACAO + x), 60, (0, 20, 40, 60), "Registros no bairro", "Evidência que conta", inteiro, 12, (0, 4, 8, 12)),
    )):
        x0 = 42 + i * 228
        e = Eixos(s, (x0, 36, x0 + 168, 196), (0, fim), (0, ymax), marcas, ys, rx, ry, inteiro, fy)
        e.curva(f, AZUL)
    s.salvar("pesos")

    # Conta completa do Areão
    i = indice["Areao"]
    partes = sorted(((m._vizinhanca(bairros[i], b), a, r, d["b"]) for b, (a, r), d in zip(bairros, evidencias, dados) if a + r > 0),
                    key=lambda q: -q[0])
    alfa0, beta0 = m.K * resultado[i].pelo_tempo, m.K * (1 - resultado[i].pelo_tempo)
    alfa, beta = alfa0 + sum(w * a for w, a, _, _ in partes), beta0 + sum(w * r for w, _, r, _ in partes)
    assert abs(alfa / (alfa + beta) - resultado[i].probabilidade) < 1e-9
    tabela("conta-areao.tex", "lrrrr", ["Origem", "$v$", "$a$", "$r$", "Soma a $\\alpha$ / $\\beta$"], [
        ["Tempo de viagem ($K = 4$)", "--", "--", "--", f"{num(alfa0, 3)} / {num(beta0, 3)}"],
        *[[nome(b), num(w, 3), num(a, 3), num(r, 3), f"{num(w * a, 3)} / {num(w * r, 3)}"] for w, a, r, b in partes[:4]],
        ["Os outros " + str(len(partes) - 4), "$<$ 0,001", "--", "--", "0,000 / 0,000"],
        ["\\textbf{Total}", "", "", "", f"\\textbf{{{num(alfa, 3)} / {num(beta, 3)}}}"],
    ])
    assert partes[4][0] < 0.001
    v |= {"vAreaoTempo": num(dados[i]["t"]), "vAreaoPzero": num(resultado[i].pelo_tempo, 3), "vAreaoAlfa": num(alfa, 3),
          "vAreaoBeta": num(beta, 3), "vAreaoSoma": num(alfa + beta, 3), "vAreaoP": num(resultado[i].probabilidade, 3),
          "vAreaoDesvio": num(resultado[i].incerteza, 3)}

    s = Svg(640, 310)
    q = indice["Sao Goncalo"]
    pares = [(alfa, beta, AZUL, "Areão"), (m.K * resultado[q].pelo_tempo, m.K * (1 - resultado[q].pelo_tempo), LARANJA, "São Gonçalo")]
    e = Eixos(s, (48, 48, 620, 258), (0, 1), (0, 10), (0, .25, .5, .75, 1), (0, 5, 10), "Chance de aceitar", "", pct, inteiro)
    for a, b, cor, _ in pares:
        f = densidade_beta(a, b)
        e.curva(lambda p, f=f: min(f(min(max(p, .002), .998)), 10), cor)
    legenda(s, 48, 20, [(cor, "linha", n) for _, _, cor, n in pares])
    s.salvar("beta")
    v |= {"vSgP": pct(resultado[q].probabilidade).replace("%", r"\%"), "vSgDesvio": num(resultado[q].incerteza, 2)}

    # Resultado por bairro
    linhas = [(dados[indice[b]], resultado[indice[b]]) for b in MOSTRADOS if b in indice]

    def situacao(b, r):
        if b["b"] in NUNCA:
            return "não entrega (nunca)"
        return "não entrega" if r.probabilidade < m.LIMIAR_RECUSA else "taxa a confirmar"
    tabela("resultado.tex", "lrrrrl", ["Bairro", "Minutos", "$p_0$", "$p$", "$\\pm$", "Sem taxa, o site diz"], [
        [nome(b["b"]), num(b["t"]), num(r.pelo_tempo, 2), num(r.probabilidade, 2), num(r.incerteza, 2), situacao(b, r)]
        for b, r in linhas])
    ordem = sorted(linhas, key=lambda par: -par[1].probabilidade)
    s = Svg(640, 48 + 25 * len(ordem))
    x0, x1, fim = 178, 590, 30 + 25 * len(ordem)
    for k, (b, r) in enumerate(ordem):
        y, w = 30 + 25 * k, r.probabilidade * (x1 - x0)
        s.texto(x0 - 9, y + 13, nome(b["b"]), 12, TINTA, "end")
        if w > 1:
            c = min(4, w)
            s.add(f'<path d="M{x0} {y+1}h{w-c:.1f}q{c} 0 {c} {c}v{16-2*c}q0 {c} -{c} {c}h-{w-c:.1f}z" fill="{AZUL}"/>')
        s.texto(x0 + max(w, 0) + 7, y + 13, pct(r.probabilidade), 12, TINTA)
    s.add(f'<line x1="{x0}" x2="{x0}" y1="26" y2="{fim}" stroke="#9a9a9a"/>')
    xl = x0 + m.LIMIAR_RECUSA * (x1 - x0)
    s.linha([(xl, 22), (xl, fim)], TINTA2, 1.5, "6 4")
    s.texto(xl, 14, "exemplo; limite de recusa: 15%", 12, TINTA, "middle")
    s.salvar("chance-bairros")

    gravar("resultado.csv", ("bairro", "minutos", "so_pelo_tempo", "probabilidade", "desvio"),
           [(b["b"], b["t"], round(r.pelo_tempo, 4), round(r.probabilidade, 4), round(r.incerteza, 4)) for b, r in zip(dados, resultado)])

    # Simulação
    cenarios = [(0, 0.0), (30, 0.1), (300, 0.1), (1800, 0.1), (1800, 0.5), (1800, 1.0)]
    feitos = [(p, r, *media(G, p, r)) for p, r in cenarios]
    gravar("simulacao.csv", ("pedidos", "recusas_registradas", "lojas", "erro_modelo", "erro_raio", "brier", "recusa_automatica", "recusa_automatica_errada"),
           [(p, r, n, *(round(x[c], 5) for c in ("modelo", "raio", "brier", "auto", "perdidas"))) for p, r, x, n in feitos])
    P = lambda x, casas=1: num(100 * x, casas) + r"\%"  # noqa: E731
    tabela("simulacao.tex", "rrrrrr", ["Pedidos", "Recusas anotadas", "Erro do raio", "Erro do modelo", "Brier", "Recusa automática errada"],
           [[str(p), "--" if not p else pct(r).replace("%", r"\%"), P(x["raio"]), P(x["modelo"]), num(x["brier"], 3), P(x["perdidas"], 2)]
            for p, r, x, n in feitos])
    s = Svg(640, 330)
    e = Eixos(s, (48, 48, 620, 262), (0, len(feitos)), (0, .2), [], (0, .05, .1, .15, .2), "", "", inteiro, pct)
    for k, (p, r, x, _) in enumerate(feitos):
        meio = e.px(k + 0.5)
        for valor, cor, dx in ((x["raio"], LARANJA, -23), (x["modelo"], AZUL, 1)):
            alto = e.y1 - e.py(valor)
            s.add(f'<path d="M{meio+dx:.1f} {e.y1}v-{alto-4:.1f}q0 -4 4 -4h14q4 0 4 4v{alto-4:.1f}z" fill="{cor}"/>')
            s.texto(meio + dx + 11, e.py(valor) - 6, num(100 * valor), 11, TINTA, "middle")
        s.texto(meio, e.y1 + 18, f"{p} pedidos", 11, TINTA, "middle")
        s.texto(meio, e.y1 + 34, f"{pct(r)} anotadas" if p else "só os “nunca”", 11, ancora="middle")
    s.texto(334, e.y1 + 58, "Histórico simulado, e quantas recusas foram anotadas", 12, TINTA, "middle")
    legenda(s, 48, 20, [(LARANJA, "barra", "Raio até o “nunca” mais próximo"), (AZUL, "barra", "Modelo")])
    s.salvar("simulacao")
    modelos = [x["modelo"] for p, _, x, _ in feitos if p]
    v |= {"vLojas": str(feitos[0][3]), "vErroRaio": P(feitos[0][2]["raio"]), "vErroZero": P(feitos[0][2]["modelo"]),
          "vErroMin": P(min(modelos)), "vErroMax": P(max(modelos)), "vErroTrezentos": P(feitos[2][2]["modelo"]),
          "vErroMil": P(feitos[3][2]["modelo"]), "vErroMeia": P(feitos[4][2]["modelo"]), "vErroToda": P(feitos[5][2]["modelo"])}

    # Sensibilidade, com 300 pedidos e 10% das recusas anotadas
    linhas = []
    for campo, simbolo, valores, unidade in (("K", "$K$", (2.0, 4.0, 8.0), ""), ("ALCANCE_KM", "$\\ell$", (0.35, 0.7, 1.4), " km"),
                                             ("SATURACAO", "$C$", (6.0, 12.0, 24.0), ""), ("PESO_NUNCA", "$N$", (4.0, 8.0, 16.0), "")):
        original = getattr(m, campo)
        for x in valores:
            setattr(m, campo, x)
            r, _ = media(G, 300, 0.1)
            casas = 0 if x == int(x) else 2 if x == 0.35 else 1
            texto = num(x, casas) + unidade
            linhas.append([simbolo, rf"\textbf{{{texto}}}" if x == original else texto, P(r["modelo"]), num(r["brier"], 3), P(r["perdidas"], 2)])
        setattr(m, campo, original)
    tabela("sensibilidade.tex", "lrrrr", ["Constante", "Valor", "Erro do modelo", "Brier", "Recusa automática errada"], linhas)

    # Evidências e votos do exemplo
    a1, rn = evidencias[indice["Estiva"]][0], evidencias[indice["Cecap"]][1]
    fa, fr = a1 / (a1 + 1), rn / (rn + 1)
    na, nn = sum(b["b"] in ENTREGUES for b in dados), sum(b["b"] in NUNCA for b in dados)
    melhor = max(curva)
    v |= {"vBairros": str(len(dados)), "vCasas": f"{sum(b['n'] for b in dados):,}".replace(",", "."), "vEvSim": num(a1, 3),
          "vEvNao": num(rn, 3), "vForcaSim": num(fa, 3), "vForcaNao": num(fr, 3), "vSomaSim": num(na * fa, 2), "vSomaNao": num(nn * fr, 2),
          "vPesoSim": num(min(max(nn * fr / (na * fa), 1), 8), 2), "vPesoNao": num(min(max(na * fa / (nn * fr), 1), 8), 2),
          "vT": num(T), "vS": num(S), "vTmelhor": num(melhor[1]), "vSmelhor": num(melhor[2]), "vTantes": num(sum(t * p for t, p in antes.items())),
          "vCurvas": str(len(m._TEMPOS) * len(m._SUAVIDADES)),
          "vQuiririmP": P(chance["Quiririm"], 0), "vEstivaP": P(chance["Estiva"], 0), "vCecapMin": num(dados[indice["Cecap"]]["t"]),
          "vQuiririmMin": num(dados[indice["Quiririm"]]["t"]), "vGarcezKm": num(math.hypot(
              dados[i]["x"] - dados[indice["Jardim Garcez"]]["x"], dados[i]["y"] - dados[indice["Jardim Garcez"]]["y"]))}
    tabela("evidencias.tex", "lrrrr", ["Bairro", "Minutos", "$a$", "$r$", "Força do voto $f$"],
           [[nome(b["b"]), num(b["t"]), num(a, 3), num(r, 3), num((a + r) / (a + r + 1), 3)]
            for b, (a, r) in zip(dados, evidencias) if a + r > 0])
    with open(os.path.join(AQUI, "tabelas", "valores.tex"), "w", encoding="utf-8") as f:
        f.write("% Gerado por gerar.py: os números citados no texto\n")
        # {,} é a vírgula decimal dentro de uma fórmula; no texto não muda nada
        f.writelines(f"\\newcommand{{\\{c}}}{{{re.sub(r'(?<=[0-9]),(?=[0-9])', '{,}', x)}}}\n" for c, x in v.items())
    print("\n".join(f"{c} = {x}" for c, x in v.items()))


if __name__ == "__main__":
    main()

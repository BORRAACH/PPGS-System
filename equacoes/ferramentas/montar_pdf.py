"""Monta o PDF de um documento .tex sem precisar de LaTeX instalado:

    python3 equacoes/ferramentas/montar_pdf.py equacoes/probabilidade-entrega/probabilidade-entrega.tex

Lê o mesmo .tex que um LaTeX leria, escreve uma página com as fórmulas em MathML
e a imprime pelo Firefox, sem janela e com um perfil temporário. Só precisa do
Python e do Firefox. Entende apenas os comandos que os documentos desta pasta
usam: um desconhecido interrompe a montagem, em vez de sumir do texto."""

import base64
import html
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path


class Erro(Exception):
    pass


# ---------- Leitura ----------

def grupo(s, i):
    """O conteúdo do {grupo} que começa em s[i], e a posição depois dele."""
    while i < len(s) and s[i] in " \n":
        i += 1
    if i >= len(s) or s[i] != "{":
        raise Erro(f"esperava {{ em: {s[max(0, i - 30):i + 30]!r}")
    fundo, j = 0, i
    while j < len(s):
        if s[j] == "\\":
            j += 2
            continue
        fundo += (s[j] == "{") - (s[j] == "}")
        if fundo == 0:
            return s[i + 1:j], j + 1
        j += 1
    raise Erro(f"faltou fechar: {s[i:i + 60]!r}")


def opcional(s, i):
    if i < len(s) and s[i] == "[":
        j = s.index("]", i)
        return s[i + 1:j], j + 1
    return "", i


def ambiente(s, nome, i):
    """O miolo de um ambiente cujo \\begin{nome} termina em i."""
    fundo = 1
    for m in re.finditer(r"\\(begin|end)\{%s\}" % re.escape(nome), s[i:]):
        fundo += 1 if m[1] == "begin" else -1
        if fundo == 0:
            return s[i:i + m.start()], i + m.end()
    raise Erro(f"faltou \\end{{{nome}}}")


def ler(caminho):
    return re.sub(r"(?<!\\)%.*\n?", "", Path(caminho).read_text(encoding="utf-8"))


# ---------- Fórmulas ----------

SIMBOLOS = dict(alpha="α", beta="β", sigma="σ", omega="ω", ell="ℓ", pi="π", theta="θ", infty="∞")
OPERADORES = dict(cdot="·", times="×", propto="∝", sim="∼", approx="≈", geq="≥", leq="≤", ge="≥", le="≤", neq="≠", pm="±",
                  ldots="…", cdots="⋯", mid="∣", to="→", Rightarrow="⇒")
OPERADORES["in"] = "∈"
FUNCOES = ("exp", "ln", "log", "min", "max")
ESPACOS = {",": "0.17em", ";": "0.28em", "quad": "1em", "qquad": "2em", " ": "0.25em"}


def mo(t, extra=""):
    return f"<mo{extra}>{html.escape(t)}</mo>"


class Formula:
    def __init__(self, s):
        self.t = re.findall(r"\\[A-Za-z]+|\\.|\d+(?:(?:\{,\}|\.)\d+)*|\S", s, re.S)
        self.i = 0

    def olhar(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def pegar(self):
        self.i += 1
        return self.t[self.i - 1]

    def texto_do_grupo(self):
        """{texto} de \\text e afins, perdido o espaço: por isso vem de fora."""
        if self.pegar() != "{":
            raise Erro("esperava { na fórmula")
        partes = []
        while (x := self.pegar()) != "}":
            partes.append(x)
        return "".join(partes)

    def lista(self, *fins):
        saida = []
        while (t := self.olhar()) is not None and t not in fins:
            saida.append(self.com_indices())
        return "<mrow>" + "".join(saida) + "</mrow>"

    def argumento(self):
        if self.olhar() == "{":
            self.pegar()
            x = self.lista("}")
            self.pegar()
            return x
        return self.atomo()

    def com_indices(self):
        grande = self.olhar() in ("\\sum", "\\prod")
        base, baixo, cima = self.atomo(), None, None
        while self.olhar() in ("_", "^"):
            if self.pegar() == "_":
                baixo = self.argumento()
            else:
                cima = self.argumento()
        a, b, c = ("munder", "mover", "munderover") if grande else ("msub", "msup", "msubsup")
        if baixo and cima:
            return f"<{c}>{base}{baixo}{cima}</{c}>"
        if baixo:
            return f"<{a}>{base}{baixo}</{a}>"
        return f"<{b}>{base}{cima}</{b}>" if cima else base

    def atomo(self):
        t = self.pegar()
        if t == "{":
            x = self.lista("}")
            self.pegar()
            return x
        if t[0].isdigit():
            return f"<mn>{t.replace('{,}', ',')}</mn>"
        if t[0] != "\\":
            if t.isalpha():
                return f"<mi>{t}</mi>"
            return mo({"-": "−", "*": "∗"}.get(t, t), ' stretchy="false"' if t in "()[]|" else "")
        c = t[1:]
        if c in SIMBOLOS:
            return f"<mi>{SIMBOLOS[c]}</mi>"
        if c in OPERADORES:
            return mo(OPERADORES[c])
        if c in FUNCOES:
            return f'<mi>{c}</mi><mspace width="0.12em"/>' if self.olhar() not in ("(", "\\left", "_") else f"<mi>{c}</mi>"
        if c in ESPACOS:
            return f'<mspace width="{ESPACOS[c]}"/>'
        if c in "{}%":
            return mo(c, ' stretchy="false"')
        if c in ("sum", "prod"):
            return mo("∑" if c == "sum" else "∏")
        if c == "frac":
            a = self.argumento()
            return f"<mfrac>{a}{self.argumento()}</mfrac>"
        if c == "sqrt":
            return f"<msqrt>{self.argumento()}</msqrt>"
        if c == "bar":
            return f'<mover accent="true">{self.argumento()}<mo>¯</mo></mover>'
        if c in ("text", "mathrm"):
            return f"<mtext>{html.escape(self.texto_do_grupo().replace('␣', chr(160)))}</mtext>"
        if c == "left":
            abre = self.pegar()
            x = self.lista("\\right")
            self.pegar()
            fecha = self.pegar()
            lado = lambda d: "" if d == "." else mo(d.lstrip("\\"), ' stretchy="true"')  # noqa: E731
            return f"<mrow>{lado(abre)}{x}{lado(fecha)}</mrow>"
        if c == "begin":
            nome, linhas, linha = self.texto_do_grupo(), [], []
            while True:
                linha.append(self.lista("&", "\\\\", "\\end"))
                fim = self.pegar()
                if fim != "&":
                    linhas.append(linha)
                    linha = []
                if fim == "\\end":
                    self.texto_do_grupo()
                    break
            corpo = "".join("<mtr>" + "".join(f"<mtd>{x}</mtd>" for x in linha) + "</mtr>" for linha in linhas)
            x = f'<mtable class="{nome}" displaystyle="{"true" if nome == "aligned" else "false"}">{corpo}</mtable>'
            return f'<mrow><mo stretchy="true">{{</mo>{x}</mrow>' if nome == "cases" else x
        raise Erro(f"comando desconhecido na fórmula: {t}")


def formula(s, bloco=False):
    # O separador de símbolos joga fora os espaços: os de dentro de \text ficam marcados.
    s = re.sub(r"\\(text|mathrm)\{([^}]*)\}", lambda m: f"\\{m[1]}{{{m[2].replace(' ', '␣')}}}", s)
    f = Formula(s)
    x = f.lista()
    return f'<math display="{"block" if bloco else "inline"}">{x}</math>'


# ---------- Texto ----------

class Documento:
    def __init__(self, caminho):
        self.pasta = Path(caminho).parent
        tudo = ler(caminho)
        self.macros = {}
        for m in re.finditer(r"\\input\{([^}]+)\}", tudo.split(r"\begin{document}")[0]):
            for linha in ler(self.arquivo(m[1])).splitlines():
                nome, i = grupo(linha, len(r"\newcommand"))
                self.macros[nome[1:]] = grupo(linha, i)[0]
        self.titulo = self.cabecalho(tudo, "title")
        self.autor = self.cabecalho(tudo, "author")
        self.data = self.cabecalho(tudo, "date")
        corpo = tudo.split(r"\begin{document}")[1].split(r"\end{document}")[0]
        nomes = "|".join(sorted(self.macros, key=len, reverse=True))
        self.corpo = re.sub(rf"\\({nomes})(?![A-Za-z])(\{{\}})?", lambda m: self.macros[m[1]], corpo) if nomes else corpo
        self.secao = [0, 0]
        self.conta = {"figura": 0, "tabela": 0, "equacao": 0}
        self.rotulos, self.sumario, self.atual = {}, [], ""
        self.citacoes = {c: i for i, c in enumerate(re.findall(r"\\bibitem\{([^}]+)\}", corpo), 1)}

    def arquivo(self, nome):
        return self.pasta / (nome if nome.endswith(".tex") else nome + ".tex")

    def cabecalho(self, s, nome):
        m = re.search(r"\\%s(?=\{)" % nome, s)
        return grupo(s, m.end())[0] if m else ""

    def rotular(self, nome, numero):
        self.rotulos[nome] = numero
        return nome.replace(":", "-")

    def linha(self, s):
        saida, i = [], 0
        while i < len(s):
            c = s[i]
            if c == "$":
                j = s.index("$", i + 1)
                x, i = formula(s[i + 1:j]), j + 1
                # A pontuação não vai sozinha para a linha de baixo.
                if fim := re.match(r"[.,;:)?]+", s[i:]):
                    x, i = f'<span class="junto">{x}{fim[0]}</span>', i + fim.end()
                saida.append(x)
            elif c == "\\":
                m = re.match(r"\\([A-Za-z]+|.)", s[i:], re.S)
                nome, i = m[1], i + m.end()
                if nome in "%&_$#{}":
                    saida.append(html.escape(nome))
                elif nome == ",":
                    saida.append(" ")
                elif nome == "\\":
                    saida.append("<br>")
                elif nome in ("textbf", "emph", "texttt", "textit"):
                    x, i = grupo(s, i)
                    marca = {"textbf": "strong", "texttt": "code"}.get(nome, "em")
                    saida.append(f"<{marca}>{self.linha(x)}</{marca}>")
                elif nome in ("ref", "eqref"):
                    x, i = grupo(s, i)
                    numero = f"⟦{x}⟧"
                    saida.append(f'<a href="#{x.replace(":", "-")}">{f"({numero})" if nome == "eqref" else numero}</a>')
                elif nome == "cite":
                    x, i = grupo(s, i)
                    nums = []
                    for chave in x.split(","):
                        if chave.strip() not in self.citacoes:
                            raise Erro(f"referência inexistente: {chave}")
                        nums.append(f'<a href="#bib-{chave.strip()}">{self.citacoes[chave.strip()]}</a>')
                    saida.append("[" + ", ".join(nums) + "]")
                elif nome == "url":
                    x, i = grupo(s, i)
                    saida.append(f'<a class="url" href="{html.escape(x)}">{html.escape(x)}</a>')
                else:
                    raise Erro(f"comando desconhecido: \\{nome}")
            elif c == "~":
                saida.append(" ")
                i += 1
            elif c in "{}":
                i += 1
            elif s.startswith("---", i):
                saida.append("—")
                i += 3
            elif s.startswith("--", i):
                saida.append("–")
                i += 2
            elif s.startswith("``", i) or s.startswith("''", i):
                saida.append("“" if c == "`" else "”")
                i += 2
            else:
                saida.append(html.escape(c, quote=False))
                i += 1
        return "".join(saida)

    def tabela(self, s):
        m = re.search(r"\\input\{([^}]+)\}", s)
        if m:
            s = ler(self.arquivo(m[1]))
        i = s.index(r"\begin{tabular}") + len(r"\begin{tabular}")
        colunas, i = grupo(s, i)
        miolo, _ = ambiente(s, "tabular", i)
        tipos = re.findall(r"[lrc]|p\{[^}]*\}", colunas)
        saida, cabeca = ["<table>"], True
        for linha in re.split(r"\\\\", miolo):
            if r"\midrule" in linha:
                cabeca = False
            linha = re.sub(r"\\(top|mid|bottom)rule", "", linha).strip()
            if not linha:
                continue
            marca, celulas = ("th" if cabeca else "td"), re.split(r"(?<!\\)&", linha)
            saida.append("<tr>" + "".join(
                f'<{marca} class="{tipos[k][0]}">{self.linha(x.strip())}</{marca}>' for k, x in enumerate(celulas)) + "</tr>")
        return "".join(saida) + "</table>"

    def flutuante(self, tipo, s):
        self.conta[tipo] += 1
        n = str(self.conta[tipo])
        i = s.index(r"\caption") + len(r"\caption")
        legenda, _ = grupo(s, i)
        rotulo = self.rotular(re.search(r"\\label\{([^}]+)\}", s)[1], n)
        legenda = f'<p class="legenda"><strong>{tipo.capitalize()} {n}.</strong> {self.linha(legenda)}</p>'
        if tipo == "tabela":
            return f'<figure id="{rotulo}" class="flutua">{legenda}{self.tabela(s)}</figure>'
        imagens = ""
        for m in re.finditer(r"\\includegraphics\[width=([\d.]*)\\linewidth\]\{([^}]+)\}", s):
            caminho = (self.pasta / (m[2] + ".svg")).resolve()
            if not caminho.exists():
                raise Erro(f"figura inexistente: {caminho}")
            imagens += f'<img src="{caminho.as_uri()}" style="width:{float(m[1] or 1) * 100}%">'
        return f'<figure id="{rotulo}" class="flutua">{imagens}{legenda}</figure>'

    def blocos(self, s):
        """Um trecho do corpo, como uma lista de elementos HTML."""
        saida, i, texto = [], 0, []

        def fechar():
            for p in re.split(r"\n\s*\n", "".join(texto)):
                if p.strip():
                    saida.append(f"<p>{self.linha(p.strip())}</p>")
            texto.clear()

        for_parar = re.compile(r"\\(begin|section|subsection|maketitle|tableofcontents|newpage|label)(?![a-z])(\*?)")
        while m := for_parar.search(s, i):
            texto.append(s[i:m.start()])
            i, nome = m.end(), m[1]
            if nome == "label":
                x, i = grupo(s, i)
                self.rotular(x, self.atual)
                continue
            fechar()
            if nome == "maketitle":
                saida.append(f'<header class="titulo"><h1>{self.linha(self.titulo)}</h1><p>{self.linha(self.autor)}</p>'
                             f"<p>{self.linha(self.data)}</p></header>")
            elif nome == "tableofcontents":
                saida.append("⟦sumario⟧")
            elif nome == "newpage":
                saida.append('<div class="quebra"></div>')
            elif nome in ("section", "subsection"):
                x, i = grupo(s, i)
                nivel = nome == "subsection"
                numero = ""
                if not m[2]:
                    self.secao = [self.secao[0], self.secao[1] + 1] if nivel else [self.secao[0] + 1, 0]
                    numero = f"{self.secao[0]}.{self.secao[1]}" if nivel else str(self.secao[0])
                    self.atual = numero
                alvo = f"sec-{len(self.sumario)}"
                rotulo = re.match(r"\s*\\label\{([^}]+)\}", s[i:])
                if rotulo:
                    i += rotulo.end()
                    alvo = self.rotular(rotulo[1], numero)
                if not nivel:
                    self.sumario.append((alvo, numero, self.linha(x)))
                marca = "h3" if nivel else "h2"
                saida.append(f'<{marca} id="{alvo}"><span class="n">{numero}</span>{self.linha(x)}</{marca}>')
            else:
                nome, i = grupo(s, i)
                saida += self.ambiente(nome, s, i)
                i = ambiente(s, nome, i)[1]
        texto.append(s[i:])
        fechar()
        return saida

    def ambiente(self, nome, s, i):
        miolo, _ = ambiente(s, nome, i)
        if nome in ("figure", "table"):
            return [self.flutuante("figura" if nome == "figure" else "tabela", opcional(miolo, 0) and miolo)]
        if nome == "equation":
            self.conta["equacao"] += 1
            n = str(self.conta["equacao"])
            m = re.search(r"\\label\{([^}]+)\}", miolo)
            alvo = self.rotular(m[1], n) if m else f"eq-{n}"
            miolo = re.sub(r"\\label\{[^}]+\}", "", miolo)
            return [f'<div class="eq" id="{alvo}">{formula(miolo, True)}<span>({n})</span></div>']
        if nome in ("itemize", "enumerate"):
            itens = re.split(r"\\item(?![a-z])", miolo)[1:]
            marca = "ul" if nome == "itemize" else "ol"
            return [f"<{marca}>" + "".join(f"<li>{self.linha(x.strip())}</li>" for x in itens) + f"</{marca}>"]
        if nome == "abstract":
            return ['<section class="resumo"><h4>Resumo</h4>' + "".join(self.blocos(miolo)) + "</section>"]
        if nome == "quadro":
            titulo, j = grupo(miolo, 0)
            return [f'<section class="quadro"><h4>{self.linha(titulo)}</h4>' + "".join(self.blocos(miolo[j:])) + "</section>"]
        if nome == "thebibliography":
            _, j = grupo(miolo, 0)
            self.sumario.append(("referencias", "", "Referências"))
            saida = ['<h2 id="referencias">Referências</h2>']
            for x in re.split(r"\\bibitem", miolo[j:])[1:]:
                chave, k = grupo(x, 0)
                saida.append(f'<p class="bib" id="bib-{chave}"><span>[{self.citacoes[chave]}]</span>{self.linha(x[k:].strip())}</p>')
            return saida
        raise Erro(f"ambiente desconhecido: {nome}")

    def html(self):
        corpo = "\n".join(self.blocos(self.corpo))
        linhas = "".join(f'<a class="s" href="#{alvo}"><span class="n">{n}</span><span class="t">{t}</span><i></i>'
                         f'<b data-de="{alvo}"></b></a>' for alvo, n, t in self.sumario)
        corpo = corpo.replace("⟦sumario⟧", f'<nav><h4>Sumário</h4>{linhas}</nav>')

        def numero(m):
            if m[1] not in self.rotulos:
                raise Erro(f"rótulo inexistente: {m[1]}")
            return self.rotulos[m[1]]
        corpo = re.sub("⟦([^⟧]+)⟧", numero, corpo)
        titulo = html.escape(self.titulo)
        return (f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>{titulo}</title><style>{ESTILO}</style>'
                f'<body data-titulo="{titulo}"><main id="fluxo">{corpo}</main><script>{PAGINAR}</script></body></html>')


ESTILO = """
@page { size: 210mm 297mm; margin: 0 }
* { box-sizing: border-box }
body { margin: 0; font: 10.3pt/1.5 "Noto Serif", "DejaVu Serif", serif; color: #191919; font-variant-ligatures: common-ligatures }
#fluxo, .miolo { width: 160mm }
.folha { width: 210mm; height: 297mm; position: relative; padding: 24mm 25mm 0; break-after: page; overflow: hidden }
.folha:last-child { break-after: auto }
.miolo { height: 246mm; display: flow-root }
.topo, .pe { position: absolute; left: 25mm; right: 25mm; font: 8pt "Noto Sans", sans-serif; color: #666 }
.topo { top: 12mm; padding-bottom: 1.5mm; border-bottom: .2mm solid #d5d5d5 }
.pe { bottom: 13mm; text-align: center }
p { margin: 0 0 2.6mm; text-align: justify; hyphens: auto }
a { color: #1757ac; text-decoration: none }
.junto { white-space: nowrap }
.url { overflow-wrap: anywhere; text-align: left }
code { font: .86em "Noto Sans Mono", "DejaVu Sans Mono", monospace; overflow-wrap: anywhere }
h1 { font: 700 21pt/1.2 "Noto Serif", serif; margin: 0 0 5mm; text-wrap: balance }
h2 { font: 700 14.5pt/1.25 "Noto Serif", serif; margin: 6.5mm 0 2.6mm }
h3 { font: 700 11.3pt/1.3 "Noto Serif", serif; margin: 4.5mm 0 1.8mm }
h4 { font: 700 9.6pt/1.3 "Noto Sans", sans-serif; margin: 0 0 1.6mm }
.miolo > h2:first-child, .miolo > h3:first-child { margin-top: 0 }
h2 .n, h3 .n { display: inline-block; margin-right: 3.2mm; color: #1757ac }
h2 .n:empty, h3 .n:empty { display: none }
.titulo { padding: 8mm 0 5mm } .titulo p { margin: 0; text-align: left; color: #555 }
.resumo { margin: 2mm 0 6mm; padding: 4mm 0 2mm; border-top: .3mm solid #191919; border-bottom: .3mm solid #191919 }
.quadro { margin: 3.5mm 0 4.5mm; padding: 3.6mm 4.5mm 1.4mm; background: #eef5fd; border-radius: 1.5mm }
nav { margin-top: 2mm } nav h4 { font-size: 11pt }
.s { display: flex; align-items: baseline; color: #191919; margin: .9mm 0 } .s .n { width: 7mm; color: #1757ac }
.s i { flex: 1; border-bottom: .25mm dotted #aaa; margin: 0 2mm } .s b { font-weight: 400 }
ul, ol { margin: 0 0 2.8mm; padding-left: 6mm } li { margin-bottom: 1.1mm; text-align: justify; hyphens: auto }
figure { margin: 4mm 0 5mm; text-align: center } figure img { display: block; margin: 0 auto }
.legenda { font: 8.6pt/1.42 "Noto Sans", sans-serif; text-align: left; hyphens: manual; margin: 2mm 0 0; color: #444 }
figure .legenda + table { margin-top: 2mm }
table { border-collapse: collapse; margin: 0 auto; font: 8.8pt/1.4 "Noto Sans", sans-serif; font-variant-numeric: tabular-nums;
  border-top: .35mm solid #191919; border-bottom: .35mm solid #191919; min-width: 70% }
th { font-weight: 600; border-bottom: .2mm solid #191919; vertical-align: bottom }
th, td { padding: .85mm 2.4mm; text-align: left } .r { text-align: right } .c { text-align: center }
.eq { display: flex; align-items: center; margin: 3mm 0 3.8mm; break-inside: avoid } .eq math { flex: 1; font-size: 1em }
math { font-family: "DejaVu Math TeX Gyre", "STIX Two Math", "Cambria Math", math; font-size: .94em } mtext { font-family: "Noto Serif", serif }
.cases mtd { text-align: left; padding: .6mm 3mm .6mm 0 } .aligned mtd { padding: 1mm 0 }
.aligned mtd:nth-child(odd) { text-align: right } .aligned mtd:nth-child(even) { text-align: left }
.bib { position: relative; padding-left: 9mm; text-align: left; hyphens: manual; font-size: 9.4pt; margin-bottom: 2mm } .bib span { position: absolute; left: 0 }
"""

# Distribui os blocos em folhas. Uma figura que não cabe espera a próxima folha
# e o texto segue, como no LaTeX; um título nunca fica sozinho no fim.
PAGINAR = r"""
window.paginar = async () => {
  await document.fonts.ready;
  await Promise.all([...document.images].map(i => i.decode()));
  const fluxo = document.getElementById('fluxo'), espera = [];
  let folha, miolo, n = 0;
  // Abre uma folha. O texto em "junto" (um título e o que vem com ele) entra
  // depois das figuras das seções anteriores e antes das da própria seção.
  const nova = (junto = []) => {
    folha = document.createElement('div'); folha.className = 'folha'; n++;
    folha.innerHTML = (n > 1 ? `<div class="topo">${document.body.dataset.titulo}</div>` : '') +
      `<div class="miolo"></div><div class="pe">${n}</div>`;
    document.body.append(folha); miolo = folha.querySelector('.miolo');
    const inicio = junto.find(e => /^H[23]$/.test(e.tagName)), daqui = inicio ? inicio.secao : Infinity;
    const figuras = limite => {
      while (espera.length && espera[0].secao < limite) {
        miolo.append(espera[0]);
        if (!cabe() && miolo.children.length > 1) { espera[0].remove(); return }
        espera.shift();
      }
    };
    figuras(daqui);
    miolo.append(...junto);
    if (!cabe() && miolo.children.length > junto.length) { junto.forEach(e => e.remove()); nova(junto); return }
    if (!cabe()) grandes.push(junto[0].textContent.slice(0, 60));
    if (inicio) figuras(Infinity);
  };
  const cabe = () => {
    const u = miolo.lastElementChild; if (!u) return true;
    return u.getBoundingClientRect().bottom <= miolo.getBoundingClientRect().bottom + .5;
  };
  const presa = e => e && (/^H[23]$/.test(e.tagName) || (e.tagName === 'P' && /:\s*$/.test(e.textContent)));
  const grandes = [];
  let secao = 0;
  for (const b of fluxo.children) b.secao = /^H2$/.test(b.tagName) ? ++secao : secao;
  nova();
  for (const b of [...fluxo.children]) {
    if (b.className === 'quebra') { while (espera.length) nova(); if (miolo.children.length) nova(); continue }
    if (b.id === 'referencias') while (espera.length) nova();
    if (b.classList.contains('flutua') && espera.length) { espera.push(b); continue }
    miolo.append(b);
    if (cabe()) continue;
    b.remove();
    if (b.classList.contains('flutua')) { espera.push(b); continue }
    const junto = [b];
    while (presa(miolo.lastElementChild) && miolo.children.length > 1) { junto.unshift(miolo.lastElementChild); miolo.lastElementChild.remove() }
    nova(junto);
  }
  while (espera.length) nova();
  fluxo.remove();
  const folhas = [...document.querySelectorAll('.folha')];
  for (const b of document.querySelectorAll('[data-de]'))
    b.textContent = folhas.findIndex(f => f.querySelector('#' + CSS.escape(b.dataset.de))) + 1;
  const largos = [...document.querySelectorAll('.miolo table, .eq math')].filter(e => e.scrollWidth > e.closest('.miolo').clientWidth + 1
    || e.getBoundingClientRect().right > e.closest('.miolo').getBoundingClientRect().right + 1).map(e => e.textContent.slice(0, 60));
  return { folhas: n, grandes, largos };
};
"""


# ---------- Firefox ----------

class Firefox:
    """Conversa com um Firefox sem janela pelo protocolo Marionette, que vem nele."""

    def __init__(self):
        self.perfil = tempfile.mkdtemp(prefix="montar-pdf-")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            porta = s.getsockname()[1]
        Path(self.perfil, "user.js").write_text(
            f'user_pref("marionette.port", {porta});\nuser_pref("browser.shell.checkDefaultBrowser", false);\n'
            'user_pref("datareporting.policy.dataSubmissionEnabled", false);\nuser_pref("app.update.auto", false);\n'
            'user_pref("network.proxy.type", 1);\nuser_pref("network.proxy.http", "127.0.0.1");\n'  # nada sai para a internet
            'user_pref("network.proxy.http_port", 9);\nuser_pref("network.proxy.ssl", "127.0.0.1");\n'
            'user_pref("network.proxy.ssl_port", 9);\n')
        programa = shutil.which("firefox") or r"C:\Program Files\Mozilla Firefox\firefox.exe"
        self.processo = subprocess.Popen([programa, "--headless", "--marionette", "--no-remote", "--profile", self.perfil, "about:blank"],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.n = 0
        for _ in range(120):
            try:
                self.s = socket.create_connection(("127.0.0.1", porta), timeout=120)
                break
            except OSError:
                time.sleep(0.5)
        else:
            self.fechar()
            raise Erro("o Firefox não respondeu")
        self.f = self.s.makefile("rb")
        self.receber()

    def receber(self):
        tamanho = b""
        while (c := self.f.read(1)) != b":":
            if not c:
                raise Erro("o Firefox fechou a conversa")
            tamanho += c
        return json.loads(self.f.read(int(tamanho)))

    def pedir(self, comando, **parametros):
        self.n += 1
        dados = json.dumps([0, self.n, comando, parametros]).encode()
        self.s.sendall(str(len(dados)).encode() + b":" + dados)
        _, _, erro, resposta = self.receber()
        if erro:
            raise Erro(f"{comando}: {erro.get('message')}")
        return resposta

    def fechar(self):
        self.processo.terminate()
        self.processo.wait(20)
        shutil.rmtree(self.perfil, ignore_errors=True)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    origem = Path(sys.argv[1]).resolve()
    pagina = Documento(origem).html()
    with tempfile.TemporaryDirectory() as pasta:
        arquivo = Path(pasta, "documento.html")
        arquivo.write_text(pagina, encoding="utf-8")
        firefox = Firefox()
        try:
            firefox.pedir("WebDriver:NewSession", capabilities={})
            firefox.pedir("WebDriver:Navigate", url=arquivo.as_uri())
            r = firefox.pedir("WebDriver:ExecuteAsyncScript", args=[], script=(
                "const fim = arguments[arguments.length - 1]; window.paginar().then("
                "r => fim(JSON.stringify(r)), e => fim(JSON.stringify({erro: String(e)})))"))
            r = json.loads(r["value"])
            if "erro" in r:
                raise Erro(r["erro"])
            pdf = firefox.pedir("WebDriver:Print", background=True, shrinkToFit=False, page={"width": 21.0, "height": 29.7},
                                margin={"top": 0, "bottom": 0, "left": 0, "right": 0})["value"]
        finally:
            firefox.fechar()
    destino = origem.with_suffix(".pdf")
    destino.write_bytes(base64.b64decode(pdf))
    print(f"{os.path.relpath(destino)}: {r['folhas']} páginas")
    for x in r["grandes"]:
        print(f"AVISO: não cabe em uma página: {x!r}")
    for x in r["largos"]:
        print(f"AVISO: mais largo que a página: {x!r}")


if __name__ == "__main__":
    try:
        main()
    except Erro as e:
        sys.exit(f"Erro: {e}")

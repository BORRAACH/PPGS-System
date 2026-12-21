"""Onde a pizzaria entrega, e por quanto, para o site.

Junta o que o sistema já sabe e prepara o documento que o receptor consulta
(ver receptor/entrega.py):

  - a taxa de cada bairro, que o atendente digita na Entrega (taxasBairro);
  - as entregas feitas (historicoEnderecos), que vêm de todas as máquinas;
  - os bairros marcados "nunca entregamos" (Loja no site);
  - as vezes em que um atendente respondeu "não entregamos aí";
  - onde fica cada bairro, e a quantos minutos de carro: o cadastro do IBGE
    (cnefe) mais o mapa de ruas (grafoRuas).

A probabilidade sai de services/probabilidadeEntrega.py. O que o site responde:

  nunca entregamos .................... não entrega
  com taxa ............................ entrega, com a taxa
  sem taxa, chance razoável ........... a confirmar com o atendente
  sem taxa, chance muito baixa ........ não entrega

A taxa digitada por um atendente vale mais que a estimativa. Só se ele também
vem recusando o bairro (chance muito baixa apesar da taxa) o site volta a
perguntar, em vez de prometer.

O documento fica nesta máquina: o receptor responde um endereço por vez, e o
mapa inteiro não sai para o site."""

import math
import os
import re
import statistics
import threading
from datetime import datetime
from difflib import get_close_matches

from Config import caminhos as _caminhos
from receptor import caixa
from receptor.entrega import CONFIRMAR, ENTREGA, NAO_ENTREGA
from receptor.lugares import normalizar_endereco
from services import cnefe, grafoRuas, probabilidadeEntrega
from services.buscaCardapio import normalizar
from services.rede import caminhos, historicoEnderecos, localizacaoServidor, taxasBairro

_ROTULO = "areaEntrega"
_METROS_POR_GRAU = 110_574.0
# Menos que isto costuma ser bairro escrito errado no cadastro.
_MINIMO_DE_CASAS = 5
_CASAS_MEDIDAS = 60
# Um bairro com taxa já foi entregue ao menos uma vez.
_ENTREGAS_DE_UMA_TAXA = 1.0
MAX_RECUSAS = 50

_VAZIO = {"marca": None, "bairros": {}, "ruas": {}}
_levantado = _VAZIO
_levantando = threading.Lock()


# ---------- Onde fica cada bairro ----------


def _marca():
    """Muda quando a pizzaria, o cadastro de endereços ou o mapa mudam."""
    local = localizacaoServidor.carregar()
    if not local:
        return None
    datas = []
    for caminho in (cnefe.caminho_banco(), grafoRuas.caminho_cache()):
        try:
            datas.append(os.stat(caminho).st_mtime_ns)
        except OSError:
            return None
    return (local["lat"], local["lon"], *datas)


def _levantar(marca):
    lat, lon = marca[:2]
    local = localizacaoServidor.carregar()
    grafo = grafoRuas.ler_cache(lat, lon)
    if grafo is None or normalizar(cnefe.meta().get("cidade")) != normalizar(local.get("cidade")):
        return {**_VAZIO, "marca": marca}
    origem, _ = grafo.encaixar(lat, lon)
    tempos = grafo.tempos_desde(origem) if origem is not None else []
    por_grau_lon = _METROS_POR_GRAU * math.cos(math.radians(lat))

    bairros = {}
    for nome, casas in cnefe.casas_por_bairro().items():
        if len(casas) < _MINIMO_DE_CASAS or not tempos:
            continue
        minutos = []
        for casa_lat, casa_lon in casas[::max(1, len(casas) // _CASAS_MEDIDAS)]:
            vertice, _ = grafo.encaixar(casa_lat, casa_lon)
            minutos.append(math.inf if vertice is None else tempos[vertice] / 60)
        bairros[normalizar_endereco(nome)] = {
            "nome": nome,
            # Em km a partir da pizzaria.
            "x": (statistics.median(c[1] for c in casas) - lon) * por_grau_lon / 1000,
            "y": (statistics.median(c[0] for c in casas) - lat) * _METROS_POR_GRAU / 1000,
            "minutos": statistics.median_high(minutos),
        }
    ruas = {}
    for rua, bairro, minimo, maximo in cnefe.ruas_e_bairros():
        chave = normalizar_endereco(bairro)
        if chave in bairros:
            ruas.setdefault(normalizar_endereco(rua), []).append([chave, minimo, maximo])
    return {"marca": marca, "bairros": bairros, "ruas": ruas}


def atualizar():
    """Refaz o levantamento numa thread quando algo dele mudou. São alguns
    segundos de conta, e acontece raramente."""
    marca = _marca()
    if marca == _levantado["marca"] or not _levantando.acquire(blocking=False):
        return

    def trabalhar():
        global _levantado
        try:
            _levantado = _levantar(marca) if marca else _VAZIO
        except Exception as erro:
            print(f"[{_ROTULO}] Não foi possível medir os bairros: {erro!r}")
            _levantado = {**_VAZIO, "marca": marca}
        finally:
            _levantando.release()

    threading.Thread(target=trabalhar, name="area-entrega", daemon=True).start()


# ---------- O que os atendentes decidem ----------


def _caminho_decisoes():
    return _caminhos.dados("Config", "bairros_do_site.json")


def _decisoes():
    """{chave: {"bairro", "nunca": bool, "recusas": [datas]}}. Só bairros: nada
    sobre o cliente que pediu."""
    limpas = {}
    for registro in caminhos.carregar_json(_caminho_decisoes(), _ROTULO).values():
        if not isinstance(registro, dict) or not isinstance(registro.get("bairro"), str):
            continue
        recusas = registro.get("recusas") if isinstance(registro.get("recusas"), list) else []
        chave = normalizar_endereco(registro["bairro"])
        if chave:
            limpas[chave] = {
                "bairro": registro["bairro"], "nunca": registro.get("nunca") is True,
                "recusas": [r for r in recusas if isinstance(r, str)][-MAX_RECUSAS:],
            }
    return limpas


def _decidir(bairro, mudar):
    bairro = " ".join(str(bairro or "").split())[:80]
    chave = normalizar_endereco(bairro)
    if not chave:
        return False
    decisoes = _decisoes()
    registro = decisoes.setdefault(chave, {"bairro": bairro, "nunca": False, "recusas": []})
    mudar(registro)
    try:
        caixa.escrever(_caminho_decisoes(), {k: r for k, r in decisoes.items() if r["nunca"] or r["recusas"]})
    except OSError as erro:
        print(f"[{_ROTULO}] Não foi possível guardar a decisão: {erro}")
        return False
    return True


def marcar_nunca(bairro, nunca):
    return _decidir(bairro, lambda registro: registro.update(nunca=bool(nunca)))


def registrar_recusa(bairro):
    """Um atendente respondeu "não entregamos aí"."""
    hoje = datetime.now().isoformat(timespec="seconds")
    return _decidir(bairro, lambda registro: registro["recusas"].append(hoje))


# ---------- O documento ----------


def _centavos(taxa):
    """"R$ 8,00" -> 800 (o formato que taxasBairro garante)."""
    partes = re.fullmatch(r"(?:R\$ )?([0-9]+)(?:[.,]([0-9]{1,2}))?", taxa)
    return int(partes[1]) * 100 + int((partes[2] or "0").ljust(2, "0")) if partes else None


def _peso(quando, agora):
    try:
        dias = (agora - datetime.fromisoformat(quando)).total_seconds() / 86_400
    except (TypeError, ValueError):
        return 0.0
    return probabilidadeEntrega.peso_no_tempo(dias)


def _media(valores):
    return sum(valores) / len(valores)


def bairros():
    """{chave: {"nome", "minutos", "probabilidade", "taxa", "situacao",
    "nunca", "publico"}} de todo bairro conhecido. `minutos` None: não se sabe onde
    fica. `publico`: o nome pode aparecer na lista do site; o que só existe no
    histórico de entregas é texto livre, e fica aqui."""
    agora, levantado, decisoes = datetime.now(), _levantado, _decisoes()
    lugares = {chave: dict(lugar) for chave, lugar in levantado["bairros"].items()}
    entregas, vistos_em = {}, {}
    for registro in historicoEnderecos.carregar().values():
        nome = registro.get("bairro") or ""
        chave = normalizar_endereco(nome)
        if not chave:
            continue
        usos = registro.get("usos") if isinstance(registro.get("usos"), int) else 1
        entregas[chave] = entregas.get(chave, 0.0) + usos * _peso(registro.get("ultimoUso"), agora)
        if chave not in levantado["bairros"]:
            # O balcão usa nomes que o IBGE não usa: o bairro fica onde ficam as
            # ruas em que já entregamos com esse nome.
            lugares.setdefault(chave, {"nome": nome})
            trechos = levantado["ruas"].get(normalizar_endereco(registro.get("rua")))
            if trechos:
                vistos_em.setdefault(chave, []).append(levantado["bairros"][trechos[0][0]])
    for chave, achados in vistos_em.items():
        lugares[chave].update({eixo: _media([a[eixo] for a in achados]) for eixo in ("x", "y", "minutos")})

    taxas = {}
    for registro in taxasBairro.carregar().values():
        chave, taxa = normalizar_endereco(registro["bairro"]), _centavos(registro["taxa"])
        if taxa is None:
            continue
        taxas[chave] = taxa
        entregas[chave] = entregas.get(chave, 0.0) + _ENTREGAS_DE_UMA_TAXA
        # O IBGE escreve sem acento: "Areao". Se é só isso, vale a grafia do balcão.
        if chave not in lugares or normalizar(lugares[chave]["nome"]) == normalizar(registro["bairro"]):
            lugares.setdefault(chave, {})["nome"] = registro["bairro"]
        if chave not in levantado["bairros"]:
            # "Jardim Garcês" do balcão é o "Jardim Garcez" do mapa.
            for parecido in get_close_matches(chave, levantado["bairros"], n=1, cutoff=0.9):
                taxas.setdefault(parecido, taxa)
                for campo in ("x", "y", "minutos"):
                    lugares[chave].setdefault(campo, lugares[parecido][campo])
    for chave, decisao in decisoes.items():
        lugares.setdefault(chave, {"nome": decisao["bairro"]})

    sem_decisao = {"nunca": False, "recusas": []}
    chaves = list(lugares)
    resultados = probabilidadeEntrega.calcular([
        probabilidadeEntrega.Bairro(
            lugares[c].get("x"), lugares[c].get("y"), lugares[c].get("minutos"), entregas.get(c, 0.0),
            sum(_peso(r, agora) for r in decisoes.get(c, sem_decisao)["recusas"]),
            decisoes.get(c, sem_decisao)["nunca"])
        for c in chaves
    ])
    saida = {}
    for chave, resultado in zip(chaves, resultados):
        nunca, taxa = decisoes.get(chave, sem_decisao)["nunca"], taxas.get(chave)
        improvavel = resultado.probabilidade < probabilidadeEntrega.LIMIAR_RECUSA
        if nunca or (taxa is None and improvavel):
            situacao = NAO_ENTREGA
        else:
            situacao = ENTREGA if taxa is not None and not improvavel else CONFIRMAR
        minutos = lugares[chave].get("minutos")
        saida[chave] = {
            "nome": lugares[chave]["nome"],
            "minutos": None if minutos is None or math.isinf(minutos) else round(minutos, 1),
            "probabilidade": round(resultado.probabilidade, 3), "taxa": taxa, "situacao": situacao, "nunca": nunca,
            "publico": chave in levantado["bairros"] or taxa is not None,
        }
    return saida


def montar(cidades, conhecidos=None):
    """O documento que o receptor lê. `cidades`: as vizinhas que a pizzaria
    também atende."""
    conhecidos = bairros() if conhecidos is None else conhecidos
    ruas = {rua: list(trechos) for rua, trechos in _levantado["ruas"].items()}
    for registro in historicoEnderecos.carregar().values():
        rua, chave = normalizar_endereco(registro.get("rua")), normalizar_endereco(registro.get("bairro"))
        if rua and chave in conhecidos and all(chave != t[0] for t in ruas.get(rua, ())):
            ruas.setdefault(rua, []).append([chave, None, None])
    return {
        "cidade": localizacaoServidor.carregar().get("cidade", ""),
        "cidades": cidades,
        "bairros": {
            chave: {campo: b[campo] for campo in ("nome", "situacao", "taxa", "probabilidade")}
            for chave, b in conhecidos.items()
        },
        "ruas": ruas,
    }


def estado():
    """Muda de valor quando o documento precisa ser publicado de novo já: uma
    taxa digitada aqui ou em outra máquina, ou um levantamento novo."""
    return taxasBairro.carregar(), _levantado

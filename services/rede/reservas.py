"""Agenda de reservas de mesa, replicada pela malha e cifrada em disco.

Uma reserva feita no site chega ao PC que recebe os pedidos (ver
services/pedidosWebService.py) e daqui vai para todas as máquinas, para quem
está no salão também ver. O atendente pode criar uma à mão: é o que acontece
quando o cliente fala direto no WhatsApp.

ESTADOS:
  aguardando  -> o cliente ainda não confirmou pelo WhatsApp;
  confirmada  -> o atendente confirmou e escolheu a mesa;
  chegou      -> os clientes estão na mesa;
  cancelada / nao_veio.

A chave é o código que o cliente recebe ("R7KQ2"). Mesmo contrato de revisão de
clientes.py: "idEventoRevisao" diz qual versão é a mais recente, e a última
alteração vence.

PRAZO. DIAS_GUARDADOS depois da data, a reserva é apagada em cada máquina. Não
precisa de tombstone: o prazo sai da própria data, então uma máquina que volta
depois de meses tem a reserva antiga recusada pelas outras."""

import json
import os
import re
import secrets
import time as _tempo
from datetime import date, datetime, time, timedelta

from receptor.texto import limpar
from services import cofreLocal
from services.rede import caminhos, relogio

_ROTULO = "reservas"
DOMINIO = "reservas"
DIAS_GUARDADOS = 30
MAX_MESA = 200
ESTADOS = ("aguardando", "confirmada", "chegou", "cancelada", "nao_veio")
# Quanto uma mesa fica ocupada, para avisar de duas reservas na mesma.
_OCUPACAO = timedelta(hours=2)

_CODIGO = re.compile(r"R[A-Z0-9]{4}")
_ALFABETO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"

_cache = None
_arquivo_ilegivel = False


def _caminho_arquivo():
    return os.path.join(caminhos.pasta_sincronizacao(), "reservas.bin")


def _vencida(dia):
    return date.fromisoformat(dia) < date.today() - timedelta(days=DIAS_GUARDADOS)


def _inteiro(valor, minimo, maximo):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or int(valor) != valor:
        raise ValueError
    if not minimo <= valor <= maximo:
        raise ValueError
    return int(valor)


def _normalizar(registro):
    """O registro com os campos conhecidos, ou None se não é uma reserva."""
    if not isinstance(registro, dict):
        return None
    try:
        codigo, dia, hora = (str(registro.get(c) or "") for c in ("codigo", "dia", "hora"))
        if not _CODIGO.fullmatch(codigo) or not re.fullmatch(r"[0-9]{2}:[0-9]{2}", hora):
            return None
        date.fromisoformat(dia)
        time.fromisoformat(hora)
        pessoas = _inteiro(registro.get("pessoas"), 1, 500)
        mesa = _inteiro(registro.get("mesa") or 0, 0, MAX_MESA)
    except ValueError:
        return None
    estado = registro.get("estado")
    nome = limpar(str(registro.get("nome") or ""))[:80]
    if estado not in ESTADOS or not nome or len(dia) != 10:
        return None
    return {
        "codigo": codigo, "dia": dia, "hora": hora, "pessoas": pessoas, "mesa": mesa, "estado": estado, "nome": nome,
        "telefone": limpar(str(registro.get("telefone") or ""))[:30],
        "observacoes": limpar(str(registro.get("observacoes") or ""))[:300],
        "origem": "site" if registro.get("origem") == "site" else "atendente",
        "criadoEm": limpar(str(registro.get("criadoEm") or ""))[:32],
        "idEventoRevisao": limpar(str(registro.get("idEventoRevisao") or ""))[:80],
    }


def carregar():
    global _cache, _arquivo_ilegivel
    if _cache is None:
        _cache = {}
        try:
            with open(_caminho_arquivo(), "rb") as arquivo:
                dados = json.loads(cofreLocal.decifrar(arquivo.read()).decode("utf-8"))
            for registro in dados.get("reservas", []):
                normalizado = _normalizar(registro)
                if normalizado:
                    _cache[normalizado["codigo"]] = normalizado
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError, cofreLocal.ErroCofre) as erro:
            print(f"[{_ROTULO}] A agenda desta máquina não abriu ({erro}); as reservas voltam pela malha.")
            _arquivo_ilegivel = True
    # Aqui, e não só ao abrir: o programa passa dias ligado.
    return {codigo: r for codigo, r in _cache.items() if not _vencida(r["dia"])}


def _salvar(dados):
    global _cache, _arquivo_ilegivel
    caminho = _caminho_arquivo()
    if _arquivo_ilegivel and os.path.isfile(caminho):
        # Posto de lado, e não apagado: pode ser só o chaveiro trancado.
        try:
            os.replace(caminho, f"{caminho}.ilegivel-{int(_tempo.time())}")
        except OSError as erro:
            print(f"[{_ROTULO}] Gravação cancelada: {erro}")
            return False
    try:
        blob = cofreLocal.cifrar(json.dumps({"reservas": list(dados.values())}, ensure_ascii=False).encode("utf-8"))
    except cofreLocal.ErroCofre as erro:
        print(f"[{_ROTULO}] Não foi possível cifrar a agenda: {erro}")
        return False
    if not caminhos.salvar_bytes(caminho, blob, _ROTULO):
        return False
    _arquivo_ilegivel = False
    _cache = dados
    return True


def _gravar(registro):
    registro = _normalizar({**registro, "idEventoRevisao": relogio.novo_id()})
    if registro is None:
        return None
    return dict(registro) if _salvar({**carregar(), registro["codigo"]: registro}) else None


def novo_codigo():
    while True:
        codigo = "R" + "".join(secrets.choice(_ALFABETO) for _ in range(4))
        if codigo not in carregar():
            return codigo


def criar(dados, codigo="", origem="atendente"):
    """O registro para publicar na malha, ou None se não serve ou não gravou.
    Com um `codigo` que já existe devolve o que está lá, sem mexer: a reserva do
    site pode ser lida duas vezes, e o atendente já pode tê-la confirmado."""
    if codigo and codigo in carregar():
        return dict(carregar()[codigo])
    return _gravar({
        "mesa": 0, "estado": "aguardando", **dados, "codigo": codigo or novo_codigo(), "origem": origem,
        "criadoEm": datetime.now().isoformat(timespec="seconds"),
    })


def alterar(codigo, **mudancas):
    atual = carregar().get(codigo)
    return _gravar({**atual, **mudancas}) if atual else None


def na_mesma_mesa(codigo, mesa):
    """Outras reservas confirmadas para a mesma mesa em horário próximo."""
    reserva = carregar().get(codigo)
    if not reserva or not mesa:
        return []

    def momento(r):
        return datetime.combine(date.fromisoformat(r["dia"]), time.fromisoformat(r["hora"]))

    return [
        dict(r) for r in carregar().values()
        if r["codigo"] != codigo and r["mesa"] == mesa and r["estado"] in ("confirmada", "chegou")
        and abs(momento(r) - momento(reserva)) < _OCUPACAO
    ]


def aplicar_remoto(chave, payload):
    """Grava uma reserva vinda de outra máquina. True se algo mudou aqui."""
    registro = _normalizar(payload)
    if registro is None or registro["codigo"] != chave or _vencida(registro["dia"]):
        return False
    relogio.observar(registro["idEventoRevisao"])
    atuais = carregar()
    local = atuais.get(chave)
    if local is not None and not relogio.mais_novo(registro["idEventoRevisao"], local["idEventoRevisao"]):
        return False
    return _salvar({**atuais, chave: registro})


# ---------- Anti-entropy (ver RedeService.registrarDominioSincronizado) ----------

def resumo():
    return {"itens": {chave: registro["idEventoRevisao"] for chave, registro in carregar().items()}}


def obter(chave):
    registro = carregar().get(chave)
    return dict(registro) if registro else None

"""Config/receptor.json, na pasta de dados da máquina:

  {
    "origens": ["https://pedidos.exemplo.com.br"],
    "turnstile": {"chaveSite": "...", "secreta": "..."},
    "porta": 8791
  }

`origens` são os endereços do site que podem enviar. O receptor se recusa a
abrir com uma configuração que o deixaria sem proteção."""

import json
import os
from urllib.parse import urlsplit

PORTA = 8791
_LOCAIS = ("localhost", "127.0.0.1", "::1")
# As chaves de teste da Cloudflare aprovam (1x, 3x) ou recusam (2x) todo mundo.
_CHAVES_DE_TESTE = ("1x0000", "2x0000", "3x0000")


class ConfiguracaoInvalida(ValueError):
    pass


def so_local(hosts):
    """O site é só o de quem desenvolve?"""
    return all(host in _LOCAIS for host in hosts)


def _origem(texto):
    partes = urlsplit(texto) if isinstance(texto, str) else None
    if not partes or partes.scheme not in ("http", "https") or not partes.hostname or partes.path.strip("/"):
        raise ConfiguracaoInvalida(f"A origem {texto!r} não é um endereço de site, como https://pedidos.exemplo.com.br")
    if partes.scheme == "http" and partes.hostname not in _LOCAIS:
        raise ConfiguracaoInvalida(f"A origem {texto} precisa usar https")
    return f"{partes.scheme}://{partes.netloc}", partes.hostname


def ler(dados):
    """{"porta", "origens", "hosts", "chaveSite", "secreta", "url"}."""
    if not isinstance(dados, dict):
        raise ConfiguracaoInvalida("A configuração do receptor não é um objeto JSON")
    origens = dados.get("origens")
    if not isinstance(origens, list) or not origens:
        raise ConfiguracaoInvalida('Falta "origens", com o endereço do site')
    pares = [_origem(origem) for origem in origens]
    hosts = frozenset(host for _, host in pares)

    porta = dados.get("porta", PORTA)
    if isinstance(porta, bool) or not isinstance(porta, int) or not 1024 <= porta <= 65535:
        raise ConfiguracaoInvalida('"porta" precisa ser um número entre 1024 e 65535')

    turnstile = dados.get("turnstile") or {}
    if not isinstance(turnstile, dict):
        raise ConfiguracaoInvalida('"turnstile" precisa ter "chaveSite" e "secreta"')
    chave_site, secreta = str(turnstile.get("chaveSite") or ""), str(turnstile.get("secreta") or "")
    if bool(chave_site) != bool(secreta):
        raise ConfiguracaoInvalida('"turnstile" precisa ter "chaveSite" e "secreta"')
    if not so_local(hosts):
        if not secreta:
            raise ConfiguracaoInvalida("Um site público precisa da verificação contra robôs (turnstile)")
        if secreta.startswith(_CHAVES_DE_TESTE):
            raise ConfiguracaoInvalida("A chave do turnstile é a de teste, que aprova qualquer robô")
        if turnstile.get("url"):
            raise ConfiguracaoInvalida("Só um site local pode trocar o endereço do turnstile")
    return {
        "porta": porta,
        "origens": frozenset(origem for origem, _ in pares),
        "hosts": hosts,
        "chaveSite": chave_site,
        "secreta": secreta,
        "url": turnstile.get("url") or "",
    }


def carregar(caminho):
    if not os.path.isfile(caminho):
        raise ConfiguracaoInvalida(f"Falta o arquivo {caminho}")
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except (OSError, ValueError) as erro:
        raise ConfiguracaoInvalida(f"Não foi possível ler {caminho}: {erro}") from erro
    return ler(dados)

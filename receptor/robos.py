"""Pergunta à Cloudflare se a verificação que veio com o envio é verdadeira.

O teste no celular sozinho não protege nada: um robô pode chamar o receptor
direto, sem abrir o site. O que vale é esta pergunta, feita daqui com a chave
secreta."""

import json
import ssl
import urllib.error
import urllib.parse
import urllib.request

URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
TEMPO_LIMITE_S = 5
_LIMITE_RESPOSTA = 20_000


class SemResposta(Exception):
    """Não deu para perguntar. Não quer dizer que é um robô."""


def _contexto(url):
    if not url.startswith("https://"):
        return None
    try:
        import certifi
    except ImportError:
        return ssl.create_default_context()
    # O Windows desatualizado recusa certificados válidos (ver
    # services/requisicaoHttp.py).
    return ssl.create_default_context(cafile=certifi.where())


class Turnstile:
    def __init__(self, secreta, hosts, url=URL):
        self._secreta, self._hosts, self._url = secreta, frozenset(hosts), url
        self._contexto = _contexto(url)

    def confere(self, verificacao, acao):
        """True só se a Cloudflare confirma, para ESTE site e ESTA ação: uma
        verificação feita em outra página não serve aqui."""
        if not verificacao:
            return False
        corpo = urllib.parse.urlencode({"secret": self._secreta, "response": verificacao}).encode()
        try:
            with urllib.request.urlopen(self._url, corpo, timeout=TEMPO_LIMITE_S, context=self._contexto) as resposta:
                dados = json.loads(resposta.read(_LIMITE_RESPOSTA))
        except (OSError, ValueError, urllib.error.URLError) as erro:
            raise SemResposta(type(erro).__name__) from erro
        if not isinstance(dados, dict):
            raise SemResposta("formato")
        if dados.get("success") is not True:
            erros = dados.get("error-codes") or []
            # Estes são problemas nossos ou da Cloudflare, não do cliente.
            if {"internal-error", "missing-input-secret", "invalid-input-secret"} & set(map(str, erros)):
                raise SemResposta(", ".join(map(str, erros)))
            return False
        return dados.get("hostname") in self._hosts and dados.get("action") == acao


class SemVerificacao:
    """Só para teste nesta máquina (ver configuracao.py)."""

    def confere(self, _verificacao, _acao):
        return True

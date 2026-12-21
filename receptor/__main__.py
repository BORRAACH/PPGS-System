"""Abre o receptor: `python -m receptor`. Na loja quem o abre é o PPGS System
(ver services/receptorProcesso.py).

Ele escuta só em 127.0.0.1: quem está na rede da pizzaria não o alcança, e da
internet só se chega pelo túnel, que também roda nesta máquina."""

import argparse
import logging
import logging.handlers
import os
import sys
import threading
import time

from receptor import configuracao
from receptor.aplicacao import MAX_CORPO, Aplicacao
from receptor.caixa import apagar_antigos, escrever
from receptor.robos import URL, SemVerificacao, Turnstile

_RAIZ_CODIGO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SINAL_DE_VIDA_S = 30
# Cada limite fecha um jeito de travar o receptor: cabeçalho enorme, corpo
# enorme, muitas conexões, conexão que nunca termina.
OPCOES_DO_SERVIDOR = {
    "threads": 8,
    "max_request_header_size": 16 * 1024,
    "max_request_body_size": MAX_CORPO,
    "connection_limit": 100,
    "channel_timeout": 20,
    "cleanup_interval": 10,
    # Não diz que programa é, nem em que versão.
    "ident": "",
}
_LIMPEZA_S = 6 * 3600


def _registrador(pasta_dados):
    """Na tela e em logs/receptor.log. Nunca com dados do cliente."""
    pasta = os.path.join(pasta_dados, "logs")
    os.makedirs(pasta, exist_ok=True)
    registro = logging.getLogger("receptor")
    registro.setLevel(logging.INFO)
    formato = logging.Formatter("%(asctime)s %(message)s", "%Y-%m-%d %H:%M:%S")
    arquivo = logging.handlers.RotatingFileHandler(
        os.path.join(pasta, "receptor.log"), maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    for saida in (logging.StreamHandler(sys.stdout), arquivo):
        saida.setFormatter(formato)
        registro.addHandler(saida)
    return registro.info


def _manter(pasta, porta, registrar):
    """Avisa ao PPGS System que está no ar e apaga o que passou do prazo."""
    ultima_limpeza = 0.0
    while True:
        try:
            escrever(os.path.join(pasta, "publicado", "receptor.json"), {"porta": porta})
            if time.monotonic() - ultima_limpeza > _LIMPEZA_S or not ultima_limpeza:
                ultima_limpeza = time.monotonic()
                apagados = apagar_antigos(pasta)
                if apagados:
                    registrar(f"[receptor] {apagados} envios com mais de 30 dias foram apagados")
        except OSError as erro:
            registrar(f"[receptor] Não foi possível gravar em {pasta}: {erro}")
        time.sleep(SINAL_DE_VIDA_S)


def _sair_com_o_sistema():
    """A entrada padrão é um cano do PPGS System: fecha quando ele fecha, mesmo
    que seja numa falha."""
    while os.read(0, 1024):
        pass
    # Um envio no meio do caminho não se perde: ou já está inteiro no disco, ou
    # o celular fica sem resposta e manda de novo com a mesma chave.
    os._exit(0)


def main():
    argumentos = argparse.ArgumentParser(prog="receptor", description="Recebe os pedidos do site.")
    argumentos.add_argument(
        "--escutar", default="127.0.0.1", metavar="ENDERECO",
        help="só para container de teste, que precisa de outro endereço para ser alcançado")
    argumentos.add_argument("--com-o-sistema", action="store_true", help=argparse.SUPPRESS)
    opcoes = argumentos.parse_args()

    # A mesma regra de Config/caminhos.py, que não é importado de propósito.
    dados = os.path.abspath(os.environ.get("PIZZARIA_DADOS", "").strip() or _RAIZ_CODIGO)
    caminho = os.path.join(dados, "Config", "receptor.json")
    try:
        config = configuracao.carregar(caminho)
    except configuracao.ConfiguracaoInvalida as erro:
        sys.exit(f"O receptor não abriu. {erro}.")
    if opcoes.escutar != "127.0.0.1" and not configuracao.so_local(config["hosts"]):
        sys.exit("O receptor não abriu. Com um site público ele só escuta em 127.0.0.1.")

    try:
        import waitress
    except ImportError:
        sys.exit("O receptor não abriu. Falta o waitress: rode `uv sync`.")

    registrar = _registrador(dados)
    pasta = os.path.join(dados, "pedidos_web")
    if config["secreta"]:
        robos = Turnstile(config["secreta"], config["hosts"], config["url"] or URL)
    else:
        robos = SemVerificacao()
        registrar("[receptor] Sem verificação contra robôs: só serve para teste nesta máquina")

    try:
        servidor = waitress.create_server(
            Aplicacao(pasta, config, robos, registrar=registrar),
            host=opcoes.escutar, port=config["porta"], **OPCOES_DO_SERVIDOR)
    except OSError as erro:
        sys.exit(f"O receptor não abriu. A porta {config['porta']} não está livre: {erro}")

    # Só depois da porta: o sinal de vida diz que ele está recebendo.
    threading.Thread(target=_manter, args=(pasta, config["porta"], registrar), daemon=True).start()
    if opcoes.com_o_sistema:
        threading.Thread(target=_sair_com_o_sistema, daemon=True).start()
    registrar(f"[receptor] Recebendo em http://{opcoes.escutar}:{config['porta']}")
    servidor.run()


if __name__ == "__main__":
    main()

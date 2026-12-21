"""O receptor de verdade, aberto e fechado como o PPGS System faz."""

import json
import os
import signal
import socket
import subprocess
import sys
import time
import unittest
import urllib.request
from unittest import mock

from PyQt6.QtCore import QCoreApplication, QProcess

from Config import caminhos
from services import receptorProcesso
from services.receptorProcesso import ReceptorProcesso
from testes.exemplos import ComLoja

# Do módulo, e não do teste: ao ser destruída ela leva junto os objetos dos outros.
APP = QCoreApplication.instance() or QCoreApplication([])
CAMINHO = caminhos.dados("Config", "receptor.json")
PUBLICO = {"origens": ["https://pedidos.exemplo.com.br"], "turnstile": {"chaveSite": "a", "secreta": "b"}}


def porta_livre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Processo(ComLoja):
    def setUp(self):
        super().setUp()
        self.porta = porta_livre()
        self.addCleanup(lambda: os.path.exists(CAMINHO) and os.remove(CAMINHO))
        for nome, valor in (("TENTAR_DE_NOVO_MS", 100), ("ESTAVEL_MS", 500)):
            intervalo = mock.patch.object(receptorProcesso, nome, valor)
            intervalo.start()
            self.addCleanup(intervalo.stop)
        self.receptor = ReceptorProcesso()
        self.addCleanup(self.receptor.encerrar)

    def configurar(self, **dados):
        os.makedirs(os.path.dirname(CAMINHO), exist_ok=True)
        with open(CAMINHO, "w", encoding="utf-8") as arquivo:
            json.dump({"porta": self.porta, **dados}, arquivo)

    def esperar(self, condicao, limite=15):
        fim = time.monotonic() + limite
        while time.monotonic() < fim:
            APP.processEvents()
            if condicao():
                return
            time.sleep(0.02)
        self.fail(f"não aconteceu; erro do receptor: {self.receptor.erro!r}")

    def responde(self):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.porta}/api/loja", timeout=2) as resposta:
                return resposta.status == 200
        except OSError:
            return False

    def rodando(self):
        return self.receptor._processo.state() != QProcess.ProcessState.NotRunning

    def test_abre_volta_se_cair_e_fecha(self):
        self.configurar(**PUBLICO)
        self.receptor.iniciar()
        self.esperar(self.responde)
        primeiro = self.receptor._processo.processId()
        self.receptor._processo.kill()
        self.esperar(lambda: self.receptor._processo.processId() not in (0, primeiro) and self.responde())
        self.receptor.encerrar()
        self.assertFalse(self.rodando())
        self.assertFalse(self.responde())

    def test_site_local_fica_para_quem_desenvolve(self):
        self.configurar(origens=["http://localhost:5173"])
        self.receptor.iniciar()
        self.assertEqual((self.rodando(), self.receptor.erro), (False, ""))

    def test_diz_o_que_falta_e_abre_quando_corrigem(self):
        self.configurar(origens=PUBLICO["origens"])
        self.receptor.iniciar()
        self.assertIn("verificação contra robôs", self.receptor.erro)
        self.configurar(**PUBLICO)
        self.esperar(lambda: self.responde() and not self.receptor.erro)

    def test_porta_ocupada_nao_conta_como_no_ar(self):
        sinal = os.path.join(self.pasta, "publicado", "receptor.json")
        if os.path.exists(sinal):
            os.remove(sinal)
        self.configurar(**PUBLICO)
        with socket.socket() as ocupada:
            ocupada.bind(("127.0.0.1", self.porta))
            ocupada.listen()
            self.receptor.iniciar()
            self.esperar(lambda: f"A porta {self.porta} não está livre" in self.receptor.erro)
            self.assertFalse(os.path.exists(sinal))

    @unittest.skipIf(os.name == "nt", "usa SIGKILL")
    def test_nao_sobra_quando_o_sistema_morre(self):
        self.configurar(**PUBLICO)
        codigo = ("from PyQt6.QtCore import QCoreApplication; "
                  "from services.receptorProcesso import ReceptorProcesso; "
                  "app = QCoreApplication([]); r = ReceptorProcesso(); r.iniciar(); app.exec()")
        sistema = subprocess.Popen([sys.executable, "-c", codigo], cwd=caminhos.RAIZ_CODIGO)
        self.addCleanup(sistema.wait)
        self.addCleanup(sistema.kill)
        self.esperar(self.responde)
        sistema.send_signal(signal.SIGKILL)
        self.esperar(lambda: not self.responde())


if __name__ == "__main__":
    unittest.main()

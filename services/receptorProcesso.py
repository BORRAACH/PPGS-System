"""Abre o receptor (ver receptor/__init__.py) junto com o PPGS System, e o fecha
junto também.

Ele continua sendo outro processo: aqui só se decide quando ele está de pé. Se
cair, é aberto de novo. Se o PPGS System morrer sem se despedir, o receptor
percebe pela entrada padrão, que fecha, e sai sozinho: um que sobrasse seguraria
a porta e, depois de uma atualização, seria o da versão antiga.

Só é aberto aqui o receptor de um site público. Com um site em localhost, quem
desenvolve o abre à parte (`python -m receptor`), e dois brigariam pela porta."""

import sys

from PyQt6.QtCore import QObject, QProcess, QProcessEnvironment, QTimer, pyqtSignal

from Config import caminhos
from receptor import configuracao

TENTAR_DE_NOVO_MS = 15_000
# De pé por este tempo, ele abriu de verdade. Sem isto, uma falha que se repete
# piscaria na tela e encheria o log.
ESTAVEL_MS = 3_000
_ESPERA_FECHAR_MS = 2_000

# Em vez de `-m receptor`: o Python embutido do instalador ignora a pasta atual
# (ver _CODIGO_ENTRADA em launcher/bootstrap.py).
_ENTRADA = ("import runpy, sys; sys.path.insert(0, sys.argv.pop(1)); "
            "runpy.run_module('receptor', run_name='__main__', alter_sys=True)")


class ReceptorProcesso(QObject):
    # `erro` mudou.
    mudou = pyqtSignal()

    def __init__(self, pai=None):
        super().__init__(pai)
        # Por que ele não está de pé, ou "".
        self.erro = ""
        self._ultima_linha = ""
        self._ligado = False
        self._processo = QProcess(self)
        ambiente = QProcessEnvironment.systemEnvironment()
        ambiente.insert("PYTHONUTF8", "1")
        self._processo.setProcessEnvironment(ambiente)
        # O que ele conta já vai para logs/receptor.log.
        self._processo.setStandardOutputFile(QProcess.nullDevice())
        self._processo.readyReadStandardError.connect(self._ler_erro)
        self._processo.finished.connect(self._caiu)
        self._processo.errorOccurred.connect(self._nao_abriu)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(TENTAR_DE_NOVO_MS)
        self._timer.timeout.connect(self._abrir)
        self._estavel = QTimer(self)
        self._estavel.setSingleShot(True)
        self._estavel.setInterval(ESTAVEL_MS)
        self._estavel.timeout.connect(lambda: self._contar(""))
        self._processo.started.connect(self._estavel.start)

    def iniciar(self):
        self._ligado = True
        self._abrir()

    def encerrar(self):
        self._ligado = False
        self._timer.stop()
        self._estavel.stop()
        if self._processo.state() == QProcess.ProcessState.NotRunning:
            return
        self._processo.closeWriteChannel()
        if not self._processo.waitForFinished(_ESPERA_FECHAR_MS):
            self._processo.kill()
            self._processo.waitForFinished(_ESPERA_FECHAR_MS)

    def _abrir(self):
        try:
            config = configuracao.carregar(caminhos.dados("Config", "receptor.json"))
        except configuracao.ConfiguracaoInvalida as erro:
            # Relido a cada tentativa: corrigir o arquivo basta.
            self._falhar(f"O receptor não abriu. {erro}.")
            return
        if configuracao.so_local(config["hosts"]):
            return
        self._ultima_linha = ""
        self._processo.setWorkingDirectory(caminhos.RAIZ_CODIGO)
        self._processo.start(sys.executable, ["-c", _ENTRADA, caminhos.RAIZ_CODIGO, "--com-o-sistema"])

    def _ler_erro(self):
        texto = bytes(self._processo.readAllStandardError()).decode("utf-8", "replace")
        linhas = [linha.strip() for linha in texto.splitlines() if linha.strip()]
        if linhas:
            self._ultima_linha = linhas[-1]

    def _caiu(self, *_):
        if self._ligado:
            self._ler_erro()
            self._falhar(self._ultima_linha or "O receptor fechou sozinho.")

    def _nao_abriu(self, motivo):
        # Os outros erros vêm acompanhados de `finished`.
        if self._ligado and motivo == QProcess.ProcessError.FailedToStart:
            self._falhar(f"O receptor não abriu. {self._processo.errorString()}")

    def _falhar(self, erro):
        self._estavel.stop()
        self._timer.start()
        self._contar(erro)

    def _contar(self, erro):
        if erro == self.erro:
            return
        self.erro = erro
        if erro:
            print(f"[receptorProcesso] {erro}")
        self.mudou.emit()

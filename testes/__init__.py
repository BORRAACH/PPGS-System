"""Testes automáticos: `python -m unittest` na raiz do projeto.

Tudo roda numa pasta de dados temporária (PIZZARIA_DADOS), definida aqui antes
de qualquer módulo do sistema ser importado: nenhum teste toca nas comandas,
no cardápio editado ou nas preferências da máquina."""

import atexit
import os
import shutil
import tempfile

_pasta = tempfile.mkdtemp(prefix="ppgs-testes-")
atexit.register(shutil.rmtree, _pasta, ignore_errors=True)
os.environ["PIZZARIA_DADOS"] = _pasta
os.environ["QT_QPA_PLATFORM"] = "offscreen"
# Sem isto, a chave que cifra a agenda iria para o chaveiro da sessão.
os.environ["PIZZARIA_COFRE_ARQUIVO"] = os.path.join(_pasta, "chave_local")

from Config import caminhos  # noqa: E402

caminhos.semear_dados()

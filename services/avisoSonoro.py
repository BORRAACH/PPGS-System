"""Toca o aviso de que chegou algo do site. Melhor esforço: sem som na máquina,
o aviso na tela e o número na barra lateral continuam.

Não usa o QtMultimedia, que traz dezenas de MB de codecs para tocar um bipe."""

import os
import shutil
import subprocess
import sys

from Config import caminhos

_ARQUIVO = caminhos.codigo("data", "sons", "pedido_do_site.wav")


def tocar():
    if not os.path.isfile(_ARQUIVO):
        return
    try:
        if sys.platform == "win32":
            import winsound

            winsound.PlaySound(_ARQUIVO, winsound.SND_FILENAME | winsound.SND_ASYNC)
            return
        tocador = next((t for t in ("pw-play", "paplay", "aplay") if shutil.which(t)), None)
        if tocador:
            subprocess.Popen(
                [tocador, _ARQUIVO], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, RuntimeError) as erro:
        print(f"[avisoSonoro] {erro}")

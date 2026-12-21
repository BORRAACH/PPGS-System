"""Verifica a agenda de reservas replicada entre "máquinas" (ver
services/rede/reservas.py): a que entra depois recebe o que já havia, a mesa
escolhida numa aparece na outra, e o disco não tem nome nem telefone legível.

Dois papéis, um por container, com alguns segundos entre eles:

  docker compose -f docker/docker-compose.yml run --rm --no-deps --name res-a maquina-a \\
      python3 docker/reservas_sync_teste.py --cria
  docker compose -f docker/docker-compose.yml run --rm --no-deps --name res-b maquina-b \\
      python3 docker/reservas_sync_teste.py --pede maquina-a

As linhas "RESULTADO" são o que conferir.
"""

import os
import platform
import sys
import time
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QGuiApplication

from controllers.reservasController import ReservasController
from services.rede import caminhos, rede

if len(sys.argv) < 2 or sys.argv[1] not in ("--cria", "--pede"):
    print(__doc__)
    sys.exit(2)

CRIA = sys.argv[1] == "--cria"
CODIGO, MESA = "RTEST", 7
DO_SITE = {
    "cliente": {"nome": "Cliente Teste", "telefone": "(12) 99999-0001"},
    "dia": (date.today() + timedelta(days=1)).isoformat(), "hora": "20:30", "pessoas": 8, "observacoes": "",
}

app = QGuiApplication(sys.argv)
rede.iniciar()
controller = ReservasController()
# A troca do que já havia é periódica (_INTERVALO_RECONCILIACAO_MS).
limite = time.monotonic() + 420
feitos = set()


def uma_vez(nome, valor=True):
    if nome not in feitos:
        feitos.add(nome)
        print(f"[reservas {platform.node()}] RESULTADO {nome} {valor}", flush=True)
        return True
    return False


rede.pedidoEntradaRecebido.connect(
    lambda id_remoto, *_: QTimer.singleShot(1000, lambda: rede.aceitarPedido(id_remoto)))


def terminar():
    with open(os.path.join(caminhos.pasta_sincronizacao(), "reservas.bin"), "rb") as arquivo:
        bruto = arquivo.read()
    uma_vez("disco_sem_texto_claro", not any(t in bruto for t in (b"Cliente", b"99999", CODIGO.encode())))
    # Um instante a mais, para a última alteração sair para a outra.
    QTimer.singleShot(4000, app.quit)


def tick():
    agenda = {r["codigo"]: r for r in controller.listar()}
    reserva = agenda.get(CODIGO)
    if time.monotonic() > limite:
        uma_vez("tempo_esgotado")
        app.quit()
    elif CRIA:
        if "criou" not in feitos:
            rede.criarRede()
            uma_vez("criou", controller.receberDoSite(CODIGO, DO_SITE))
        elif reserva and reserva["estado"] == "confirmada" and uma_vez("confirmacao_chegou", reserva["mesa"]):
            terminar()
    elif not rede.pareada:
        alvo = next((m for m in rede.maquinasParaParear if m["nome"] == sys.argv[2]), None)
        if alvo and uma_vez("pediu_entrada"):
            rede.pedirEntrada(alvo["id"])
    elif reserva and uma_vez("reserva_chegou", reserva["nome"]):
        uma_vez("confirmou", controller.confirmar(CODIGO, MESA) or True)
        terminar()


timer = QTimer()
timer.timeout.connect(tick)
timer.start(1000)
sys.exit(app.exec())

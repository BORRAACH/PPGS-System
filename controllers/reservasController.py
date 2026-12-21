"""Reservas de mesa: a tela Reservas e a ponte com a malha. A agenda mora em
services/rede/reservas.py."""

import re
from datetime import date, timedelta

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

from Config.logConfig import protegido
from services.rede import rede, reservas

_EVENTO_RESERVA_ALTERADA = "reserva_alterada"


class ReservasController(QObject):
    # A agenda mudou, aqui ou em outra máquina.
    reservasMudaram = pyqtSignal()

    def __init__(self):
        super().__init__()
        rede.registrarEvento(_EVENTO_RESERVA_ALTERADA, self._ao_receber_remoto)
        rede.registrarDominioSincronizado(
            reservas.DOMINIO, reservas.resumo, reservas.obter, self._aplicar_remoto)

    def _ao_receber_remoto(self, payload, _socket=None):
        payload = payload or {}
        self._aplicar_remoto(payload.get("codigo", ""), payload)

    def _aplicar_remoto(self, chave, payload):
        if reservas.aplicar_remoto(chave, payload):
            self.reservasMudaram.emit()

    def _publicar(self, registro):
        if registro is None:
            return False
        rede.publicarEvento(_EVENTO_RESERVA_ALTERADA, registro)
        self.reservasMudaram.emit()
        return True

    def receberDoSite(self, codigo, reserva):
        """Leva à agenda uma reserva que o receptor deixou na caixa. False se
        não deu para gravar: ela fica na caixa para a próxima tentativa."""
        return self._publicar(reservas.criar({
            "nome": reserva["cliente"]["nome"],
            "telefone": reserva["cliente"]["telefone"],
            **{campo: reserva[campo] for campo in ("dia", "hora", "pessoas", "observacoes")},
        }, codigo=codigo, origem="site"))

    # ---------- Tela ----------

    @pyqtSlot(result="QVariantList")
    @protegido([])
    def listar(self):
        """As reservas por dia e hora. "passou" marca as de dias anteriores."""
        hoje = date.today().isoformat()
        return [
            {**r, "passou": r["dia"] < hoje}
            for r in sorted(reservas.carregar().values(), key=lambda r: (r["dia"], r["hora"], r["codigo"]))
        ]

    @pyqtSlot(result=int)
    @protegido(0)
    def aguardando(self):
        """Quantas, de hoje em diante, ainda esperam um atendente."""
        hoje = date.today().isoformat()
        return sum(r["estado"] == "aguardando" and r["dia"] >= hoje for r in reservas.carregar().values())

    @pyqtSlot("QVariantMap", result=str)
    @protegido("Não foi possível salvar a reserva.")
    def criar(self, dados):
        """"" se criou, ou o que falta corrigir. O dia vem como DD/MM."""
        dia = self._dia(str(dados.get("dia") or ""))
        if dia is None:
            return "O dia precisa ser uma data de hoje em diante, como 24/12."
        if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", str(dados.get("hora") or "")):
            return "A hora precisa ser como 20:30."
        if not str(dados.get("nome") or "").strip():
            return "Falta o nome."
        criada = reservas.criar({
            "nome": dados.get("nome"), "telefone": dados.get("telefone"), "observacoes": dados.get("observacoes"),
            "dia": dia.isoformat(), "hora": dados["hora"], "pessoas": dados.get("pessoas"),
        })
        return "" if self._publicar(criada) else "Não foi possível salvar a reserva."

    @staticmethod
    def _dia(texto):
        """DD/MM do próximo ano em que a data ainda não passou: em dezembro,
        05/01 é do ano que vem."""
        partes = re.fullmatch(r"([0-9]{1,2})/([0-9]{1,2})(?:/([0-9]{4}))?", texto.strip())
        if not partes:
            return None
        dia, mes, ano = partes.groups()
        hoje = date.today()
        for candidato in ([int(ano)] if ano else [hoje.year, hoje.year + 1]):
            try:
                data = date(candidato, int(mes), int(dia))
            except ValueError:
                continue
            if hoje <= data <= hoje + timedelta(days=366):
                return data
        return None

    @pyqtSlot(str, int, result="QVariantList")
    @protegido([])
    def naMesmaMesa(self, codigo, mesa):
        return reservas.na_mesma_mesa(codigo, mesa)

    @pyqtSlot(str, int, result=bool)
    @protegido(False)
    def confirmar(self, codigo, mesa):
        if not 1 <= mesa <= reservas.MAX_MESA:
            return False
        return self._publicar(reservas.alterar(codigo, estado="confirmada", mesa=mesa))

    @pyqtSlot(str, str, result=bool)
    @protegido(False)
    def mudarEstado(self, codigo, estado):
        return self._publicar(reservas.alterar(codigo, estado=estado))

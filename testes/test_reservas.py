"""A agenda de reservas e a replicação entre as máquinas."""

import os
import unittest
from datetime import date, timedelta
from unittest import mock

from controllers import reservasController
from services.rede import relogio, reservas

AMANHA = (date.today() + timedelta(days=1)).isoformat()


def dados(**mudancas):
    return {"nome": "Bia", "telefone": "(12) 90000-0001", "dia": AMANHA, "hora": "20:30", "pessoas": 8,
            "observacoes": "", **mudancas}


class Base(unittest.TestCase):
    def setUp(self):
        self.esquecer()
        self.addCleanup(self.esquecer)
        rede = mock.patch.object(reservasController, "rede")
        self.rede = rede.start()
        self.addCleanup(rede.stop)
        self.controle = reservasController.ReservasController()

    @staticmethod
    def esquecer():
        reservas._cache, reservas._arquivo_ilegivel = None, False
        if os.path.exists(reservas._caminho_arquivo()):
            os.remove(reservas._caminho_arquivo())


class Agenda(Base):
    def test_do_site_ate_a_mesa(self):
        do_site = {"cliente": {"nome": "Bia", "telefone": "1"}, "dia": AMANHA, "hora": "20:30", "pessoas": 8, "observacoes": ""}
        self.assertTrue(self.controle.receberDoSite("RAAAA", do_site))
        self.assertEqual(self.controle.aguardando(), 1)
        self.assertFalse(self.controle.confirmar("RAAAA", 0))
        self.assertTrue(self.controle.confirmar("RAAAA", 12))
        # A caixa pode ser lida de novo: não volta para "aguardando".
        self.assertTrue(self.controle.receberDoSite("RAAAA", do_site))
        linha = self.controle.listar()[0]
        self.assertEqual((linha["estado"], linha["mesa"], linha["origem"]), ("confirmada", 12, "site"))
        self.assertEqual(self.controle.aguardando(), 0)

    def test_sobrevive_ao_reinicio_sem_dados_legiveis_no_disco(self):
        reservas.criar(dados(nome="Beatriz"))
        with open(reservas._caminho_arquivo(), "rb") as arquivo:
            self.assertNotIn(b"Beatriz", arquivo.read())
        reservas._cache = None
        self.assertEqual(next(iter(reservas.carregar().values()))["nome"], "Beatriz")

    def test_avisa_de_duas_na_mesma_mesa(self):
        codigos = [reservas.criar(dados(nome=n, hora=h))["codigo"] for n, h in (("A", "19:00"), ("B", "20:30"), ("C", "22:30"))]
        self.controle.confirmar(codigos[0], 5)
        self.controle.confirmar(codigos[2], 5)
        self.assertEqual([r["nome"] for r in self.controle.naMesmaMesa(codigos[1], 5)], ["A"])
        self.assertEqual(self.controle.naMesmaMesa(codigos[1], 6), [])

    def test_criar_a_mao(self):
        dia = (date.today() + timedelta(days=1)).strftime("%d/%m")
        self.assertEqual(self.controle.criar(dados(dia=dia)), "")
        self.assertEqual(self.controle.listar()[0]["dia"], AMANHA)
        for trecho, mudancas in (("dia", {"dia": "31/02"}), ("dia", {"dia": "amanhã"}), ("hora", {"hora": "8h"}), ("nome", {"nome": " "})):
            self.assertIn(trecho, self.controle.criar(dados(**{"dia": dia, **mudancas})))


class Malha(Base):
    def remota(self, **mudancas):
        return {"codigo": "RBBBB", "estado": "aguardando", "mesa": 0, "origem": "site", "criadoEm": "",
                **dados(), "idEventoRevisao": relogio.novo_id(), **mudancas}

    def test_a_ultima_alteracao_vence(self):
        antiga, nova = self.remota(), self.remota(estado="confirmada", mesa=3)
        self.assertTrue(reservas.aplicar_remoto("RBBBB", nova))
        self.assertFalse(reservas.aplicar_remoto("RBBBB", antiga))
        self.assertEqual(reservas.obter("RBBBB")["mesa"], 3)

    def test_recusa_o_que_nao_e_uma_reserva(self):
        for ruim in ({"codigo": "../x"}, {"dia": "x"}, {"dia": "2026-1-1"}, {"hora": "99:99"}, {"pessoas": "4"}, {"mesa": 999},
                     {"estado": "outro"}, {"nome": ""}):
            registro = self.remota(**ruim)
            self.assertFalse(reservas.aplicar_remoto(registro["codigo"], registro), ruim)
        self.assertFalse(reservas.aplicar_remoto("RCCCC", self.remota()))
        self.assertFalse(reservas.aplicar_remoto("RBBBB", None))

    def test_30_dias_depois_some_e_nao_volta(self):
        for dias, fica in ((30, True), (31, False)):
            velha = self.remota(dia=(date.today() - timedelta(days=dias)).isoformat())
            self.assertEqual(reservas.aplicar_remoto("RBBBB", velha), fica)
        with mock.patch.object(reservas, "date", mock.Mock(wraps=date, today=lambda: date.today() + timedelta(days=1))):
            self.assertEqual((reservas.resumo(), reservas.obter("RBBBB")), ({"itens": {}}, None))


if __name__ == "__main__":
    unittest.main()

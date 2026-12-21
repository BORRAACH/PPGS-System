"""Onde a pizzaria entrega: o modelo, o mapa publicado e a resposta ao site."""

import math
import unittest
from datetime import datetime, timedelta
from unittest import mock

from receptor.entrega import Mapa
from services import areaEntrega
from services.probabilidadeEntrega import Bairro, calcular, peso_no_tempo
from services.rede import historicoEnderecos, localizacaoServidor, taxasBairro
from testes.exemplos import ComLoja


def chances(*bairros):
    return [r.probabilidade for r in calcular(list(bairros))]


class Modelo(unittest.TestCase):
    # Um bairro a cada 2 km, 2 min cada, com entregas até 6 min.
    perto = [Bairro(2.0 * n, 0.0, 2.0 * n, entregas=5) for n in (1, 2, 3)]

    def test_a_chance_cai_com_o_tempo_de_viagem(self):
        novos = [Bairro(0.0, 20.0 + 5 * m, float(m)) for m in range(1, 20)]
        p = chances(*self.perto, Bairro(20.0, 0.0, 10.0, nunca=True), *novos)[4:]
        self.assertEqual(p, sorted(p, reverse=True))
        self.assertGreater(p[2], 0.9)
        self.assertLess(p[-1], 0.05)

    def test_mais_longe_que_um_nunca_tambem_nao(self):
        nunca = Bairro(20.0, 0.0, 10.0, nunca=True)
        zero, parecido, longe = chances(*self.perto, nunca, Bairro(0.0, 20.0, 10.2), Bairro(0.0, 40.0, 14.0))[3:]
        self.assertEqual(zero, 0.0)
        self.assertLess(parecido, 0.2)
        self.assertLess(longe, parecido)

    def test_um_nunca_perto_nao_fecha_a_outra_direcao(self):
        """O que um raio único erraria: um bairro perto recusado, e outro, igualmente
        longe do outro lado, com entregas."""
        nunca, vizinho = Bairro(5.0, 0.0, 5.0, nunca=True), Bairro(5.3, 0.0, 5.2)
        oposto, vizinho_do_oposto = Bairro(-5.0, 0.0, 5.0, entregas=8), Bairro(-5.3, 0.0, 5.2)
        p = chances(*self.perto, nunca, vizinho, oposto, vizinho_do_oposto)[3:]
        self.assertLess(p[1], 0.5)
        self.assertGreater(p[3], p[1] + 0.25)

    def test_recusas_vencem_o_tempo_e_entregas_vencem_a_distancia(self):
        nunca = Bairro(20.0, 0.0, 10.0, nunca=True)
        recusado, longe = Bairro(0.0, 9.0, 3.0, recusas=15), Bairro(0.0, -30.0, 11.0, entregas=15)
        p = chances(*self.perto, nunca, recusado, longe)
        self.assertLess(p[4], 0.35)
        self.assertGreater(p[5], 0.65)

    def test_mais_dados_menos_incerteza(self):
        poucas, muitas = calcular([Bairro(0.0, 0.0, 4.0, 1, 1), Bairro(50.0, 0.0, 4.0, 30, 30)])
        self.assertGreater(poucas.incerteza, muitas.incerteza)

    def test_o_que_nao_se_sabe(self):
        sem_lugar, sem_caminho = chances(Bairro(None, None, None), Bairro(0.0, 0.0, math.inf))
        self.assertEqual((sem_lugar, sem_caminho), (0.5, 0.0))
        self.assertEqual(calcular([]), [])
        self.assertEqual((peso_no_tempo(0), peso_no_tempo(180)), (1.0, 0.5))


class Resposta(unittest.TestCase):
    def bairro(self, nome, situacao="entrega", taxa=600):
        return {"nome": nome, "situacao": situacao, "taxa": taxa, "probabilidade": 0.5}

    def setUp(self):
        self.mapa = Mapa({
            "cidade": "Taubaté", "cidades": ["Tremembé"],
            "bairros": {
                "centro": self.bairro("Centro", taxa=500), "jardim garcez": self.bairro("Jardim Garcez"),
                "areao": self.bairro("Areão"), "cecap": self.bairro("Cecap", "nao_entrega", None),
                "vila nova": self.bairro("Vila Nova", "confirmar", None),
                "centro tremembe": self.bairro("Centro (Tremembé)", taxa=1500),
            },
            "ruas": {
                "rua a": [["jardim garcez", 1, 500], ["cecap", 501, 900]], "rua b": [["areao", 1, 100]],
                "rua longe": [["cecap", 1, 100]],
            },
        })

    def responder(self, bairro, rua="Rua Nova", numero="10", cidade="Taubaté"):
        r = self.mapa.avaliar({"bairro": bairro, "logradouro": rua, "numero": numero, "cidade": cidade})
        return r["situacao"], r["taxa"], r["motivo"]

    def test_o_nome_escrito_de_outro_jeito(self):
        for nome in ("JD. GARCEZ", "jardim  garcez", "Jardim Garcês"):
            self.assertEqual(self.responder(nome, "R. A")[:2], ("entrega", 600), nome)
        # Sem a rua para confirmar, um nome parecido não vira taxa certa.
        self.assertEqual(self.responder("Jardim Garcês"), ("confirmar", None, "bairro_desconhecido"))

    def test_a_rua_desmente_o_bairro(self):
        self.assertEqual(self.responder("Centro", "Rua Longe"), ("confirmar", None, "rua_em_outro_bairro"))
        self.assertEqual(self.responder("Centro", "Rua B"), ("confirmar", None, "rua_em_outro_bairro"))
        # O balcão chama de Jardim Garcez o que o mapa chama de Areão: mesma taxa.
        self.assertEqual(self.responder("Jardim Garcez", "Rua B")[:2], ("entrega", 600))

    def test_o_numero_diz_em_que_bairro_a_rua_esta(self):
        self.assertEqual(self.responder("Jardim Garcez", "Rua A", "120")[0], "entrega")
        self.assertEqual(self.responder("Jardim Garcez", "Rua A", "700")[0], "confirmar")

    def test_fora_da_area(self):
        self.assertEqual(self.responder("Cecap"), ("nao_entrega", None, "longe"))
        self.assertEqual(self.responder("Nome Inventado", "Rua Longe")[0], "nao_entrega")
        self.assertEqual(self.responder("Vila Nova"), ("confirmar", None, "sem_taxa"))

    def test_cada_cidade_tem_o_seu_centro(self):
        self.assertEqual(self.responder("Centro")[1], 500)
        self.assertEqual(self.responder("Centro", cidade="TREMEMBE")[1], 1500)
        self.assertEqual(self.responder("Areão", cidade="Tremembé"), ("confirmar", None, "outra_cidade"))
        self.assertEqual(self.responder("Centro", cidade="Pindamonhangaba")[0], "nao_entrega")


class Area(ComLoja):
    def setUp(self):
        super().setUp()
        lugar = lambda nome, x, minutos: {"nome": nome, "x": x, "y": 0.0, "minutos": minutos}  # noqa: E731
        levantado = {"marca": 1, "bairros": {
            "jardim garcez": lugar("Jardim Garcez", 2.0, 3.0), "areao": lugar("Areao", 4.0, 5.0),
            "cecap": lugar("Cecap", 8.0, 10.0), "quiririm": lugar("Quiririm", 11.0, 11.0),
            "fazenda": lugar("Fazenda", 30.0, 30.0),
        }, "ruas": {"rua b": [["areao", 1, 100]]}}
        for alvo, nome, valor in (
            (areaEntrega, "_levantado", levantado),
            (localizacaoServidor, "carregar", lambda: {"cidade": "Taubaté", "lat": 0.0, "lon": 0.0}),
        ):
            troca = mock.patch.object(alvo, nome, valor)
            troca.start()
            self.addCleanup(troca.stop)

    def situacoes(self):
        return {c: b["situacao"] for c, b in areaEntrega.bairros().items()}

    def test_o_site_segue_a_taxa_o_nunca_e_a_distancia(self):
        taxasBairro.definir("Jd. Garcez", "R$ 5,00")
        areaEntrega.marcar_nunca("Cecap", True)
        s = self.situacoes()
        self.assertEqual((s["jardim garcez"], s["cecap"], s["fazenda"]), ("entrega", "nao_entrega", "nao_entrega"))
        self.assertEqual(s["areao"], "confirmar")
        areaEntrega.marcar_nunca("CECAP", False)
        self.assertNotEqual(self.situacoes()["cecap"], "nao_entrega")

    def test_a_taxa_do_atendente_vale_mais_que_a_estimativa(self):
        areaEntrega.marcar_nunca("Cecap", True)
        self.assertEqual(self.situacoes()["quiririm"], "nao_entrega")
        for _ in range(3):
            historicoEnderecos.registrar("Rua Q", "Quiririm", "10")
        taxasBairro.definir("Quiririm", "R$ 15,00")
        self.assertEqual(areaEntrega.bairros()["quiririm"]["situacao"], "entrega")

    def test_taxa_com_o_nome_do_balcao(self):
        taxasBairro.definir("Jardim Garcês", "R$ 5,00")
        self.assertEqual(areaEntrega.bairros()["jardim garcez"]["taxa"], 500)

    def test_bairro_do_balcao_fica_onde_ficam_as_ruas_dele(self):
        historicoEnderecos.registrar("R. B", "Morro do Macaco", "12")
        b = areaEntrega.bairros()["morro do macaco"]
        self.assertEqual((b["minutos"], b["publico"]), (5.0, False))
        self.assertIn(["morro do macaco", None, None], areaEntrega.montar([])["ruas"]["rua b"])

    def test_recusas_baixam_a_chance_e_envelhecem(self):
        antes = areaEntrega.bairros()["areao"]["probabilidade"]
        for _ in range(4):
            areaEntrega.registrar_recusa("Areão")
        depois = areaEntrega.bairros()["areao"]["probabilidade"]
        self.assertLess(depois, antes)
        velho = (datetime.now() - timedelta(days=1500)).isoformat()
        self.assertLess(areaEntrega._peso(velho, datetime.now()), 0.01)
        self.assertEqual(areaEntrega._peso("ontem", datetime.now()), 0.0)

    def test_a_taxa_de_outra_cidade_nao_troca_a_daqui(self):
        self.assertEqual(taxasBairro.com_cidade("Centro", "taubate"), "Centro")
        self.assertEqual(taxasBairro.com_cidade("Centro", ""), "Centro")
        taxasBairro.definir(taxasBairro.com_cidade("Centro", "Taubaté"), "R$ 5,00")
        taxasBairro.definir(taxasBairro.com_cidade("Centro", "Tremembé"), "R$ 15,00")
        mapa = Mapa(areaEntrega.montar(["Tremembé"]))
        taxas = [mapa.avaliar({"bairro": "Centro", "logradouro": "Rua Z", "numero": "1", "cidade": c})["taxa"]
                 for c in ("Taubaté", "Tremembé")]
        self.assertEqual(taxas, [500, 1500])


if __name__ == "__main__":
    unittest.main()

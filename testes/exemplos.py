"""Envios do site usados por mais de um teste."""

import copy
import json
import os
import shutil
import unittest
from datetime import date
from unittest import mock

from Config import caminhos
from services import buscaCardapio, combosService, lojaSite
from services.rede import historicoEnderecos, taxasBairro

# Uma terça: na promoção de segunda a quinta, "Dois Queijos" grande sai por
# R$ 41,90, e o combo de duas grandes sai por R$ 69,90.
TERCA = date(2026, 1, 6)

ENDERECO = {
    "cep": "12062130", "logradouro": "Rua Goiás", "numero": "196",
    "bairro": "Jardim dos Estados", "cidade": "Taubaté",
}


def item(codigo, opcao="", qtd=1, **mais):
    return {"codigo": codigo, "opcao": opcao, "qtd": qtd, **mais}


def pedido(**mudancas):
    base = {
        "versao": 2,
        "chave": "0" * 32,
        "verificacao": "gente",
        "cliente": {"nome": "Ana Teste", "telefone": "(12) 90000-0000"},
        "tipo": "retirada",
        "pagamento": "pix",
        "observacoes": "Sem cebola",
        "itens": [item("pizza/a-moda-do-dani", "grande")],
        "totalVisto": 5990,
    }
    return copy.deepcopy({**base, **mudancas})


def reserva(**mudancas):
    base = {
        "versao": 2, "chave": "a" * 32, "verificacao": "gente",
        "cliente": {"nome": "Bia Teste", "telefone": "(12) 90000-0001"},
        "dia": "2026-01-10", "hora": "20:30", "pessoas": 8, "observacoes": "",
    }
    return copy.deepcopy({**base, **mudancas})


class ComLoja(unittest.TestCase):
    """Uma loja configurada, numa terça, com a caixa do site vazia."""

    def setUp(self):
        self.pasta = caminhos.dados("pedidos_web")
        self.addCleanup(shutil.rmtree, self.pasta, ignore_errors=True)
        self.addCleanup(lambda: [os.remove(a) for a in self.arquivos() if os.path.exists(a)])
        for modulo in (taxasBairro, historicoEnderecos):
            vazio = mock.patch.object(modulo, "_cache", None)
            vazio.start()
            self.addCleanup(vazio.stop)
        os.makedirs(caminhos.dados("Config"), exist_ok=True)
        with open(caminhos.dados("Config", "receptor.json"), "w") as arquivo:
            json.dump({"origens": ["http://localhost:5173"]}, arquivo)
        for modulo in (buscaCardapio, combosService, lojaSite):
            hoje = mock.patch.object(modulo, "date", mock.Mock(wraps=date, today=lambda: TERCA))
            hoje.start()
            self.addCleanup(hoje.stop)
        self.ajustar(whatsapp="12 99999-0000", aceitaPedidos=True, aceitaReservas=True)
        self.taxar("Jardim dos Estados", "R$ 6,00")

    @staticmethod
    def arquivos():
        return [
            *(caminhos.dados("Config", nome) for nome in ("receptor.json", "loja_site.json", "bairros_do_site.json")),
            taxasBairro._caminho_arquivo(), historicoEnderecos._caminho_arquivo(),
        ]

    def taxar(self, bairro, taxa):
        """O atendente digitou a taxa deste bairro na Entrega."""
        taxasBairro.definir(bairro, taxa)
        lojaSite.publicar()

    def ajustar(self, **mudancas):
        self.assertEqual(lojaSite.salvar_ajustes({**lojaSite.ajustes(), **mudancas}), "")

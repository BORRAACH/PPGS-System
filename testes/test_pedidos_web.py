"""O caminho de um envio do site, da caixa do receptor até virar comanda ou
entrar na agenda."""

import json
import os
import shutil
import unittest
from unittest import mock

from controllers.balcaoController import BalcaoController
from receptor import caixa, conta, contrato
from receptor.aplicacao import _itens_vistos
from services import areaEntrega, avisoSonoro, buscaCardapio, comandaTextoService, lojaSite, pedidosWebService, rascunhosPedido
from services.comandaEstiloService import formatar_campo
from services.rede import taxasBairro
from testes.exemplos import ENDERECO, ComLoja, item, pedido, reserva


class Base(ComLoja):
    def setUp(self):
        super().setUp()
        self.addCleanup(shutil.rmtree, rascunhosPedido.pasta(), ignore_errors=True)
        self.servico = pedidosWebService.PedidosWebService(self.pasta)
        self.agenda = mock.Mock()
        self.agenda.receberDoSite.return_value = True
        self.servico._reservas = self.agenda
        self.avisos = []
        self.servico.chegou.connect(self.avisos.append)
        som = mock.patch.object(avisoSonoro, "tocar")
        self.som = som.start()
        self.addCleanup(som.stop)

    def receber(self, **mudancas):
        """Um pedido gravado como o receptor grava. Devolve o código."""
        limpo = contrato.pedido(pedido(**mudancas))
        taxa = pedidosWebService._mapa().avaliar(limpo["endereco"])["taxa"] if limpo["endereco"] else 0
        feito = conta.calcular(limpo, lojaSite.montar(), taxa)
        limpo["totalVisto"] = feito["total"]
        valores = {c: feito[c] for c in ("subtotal", "desconto", "combo", "taxa", "total")}
        chave = f"{len(caixa.codigos(self.pasta)):032x}"
        return caixa.caixa_de_pedidos(self.pasta).guardar(
            chave, limpo, {"pedido": limpo, "valores": valores, "itensVistos": _itens_vistos(feito["linhas"])})["codigo"]

    def arquivo(self, codigo, conteudo, subpasta=""):
        caixa.escrever(os.path.join(self.pasta, subpasta, f"{codigo}.json"), conteudo)

    def um(self, **mudancas):
        codigo = self.receber(**mudancas)
        return codigo, self.servico.listar()[0]


class Chegada(Base):
    def test_avisa_uma_vez_de_cada_pedido(self):
        codigo = self.receber()
        self.servico._olhar()
        self.servico._olhar()
        self.assertEqual(self.avisos, [f"Chegou o pedido do site #{codigo}"])
        self.assertEqual((self.som.call_count, self.servico.esperando()), (1, 1))

    def test_muitos_de_uma_vez_viram_um_aviso(self):
        for n in range(5):
            self.receber(observacoes=str(n))
        self.servico._olhar()
        self.assertEqual(self.avisos, ["Chegaram 5 pedidos e reservas do site"])

    def test_um_arquivo_ruim_nao_esconde_os_outros(self):
        codigo = self.receber()
        self.arquivo("BBBBB", {"pedido": {**pedido(), "itens": [{}]}})
        self.arquivo("CCCCC", {"pedido": None})
        with open(os.path.join(self.pasta, "DDDDD.json"), "w") as f:
            f.write("[]")
        self.assertEqual([p["codigo"] for p in self.servico.listar()], [codigo])
        recusados = {r["codigo"]: r for r in self.servico.listarRecusados()}
        self.assertEqual(set(recusados), {"BBBBB", "CCCCC", "DDDDD"})
        self.assertEqual(recusados["BBBBB"]["telefone"], "(12) 90000-0000")
        self.assertTrue(self.servico.dispensarRecusado("BBBBB"))
        self.assertEqual(len(self.servico.listarRecusados()), 2)

    def test_codigo_estranho_nao_vira_caminho(self):
        for codigo in ("../../x", "", None, "AB", "ABCDE/.."):
            self.assertFalse(self.servico.descartar(codigo))
            self.assertEqual(self.servico.revisar(codigo or ""), {})

    def test_sem_receptor_a_tela_diz(self):
        self.assertIn("não está aberto", self.servico.problema())
        caixa.escrever(os.path.join(self.pasta, "publicado", "receptor.json"), {})
        self.assertEqual(self.servico.problema(), "")


class ReservasDoSite(Base):
    def deixar(self, **mudancas):
        return caixa.caixa_de_reservas(self.pasta).guardar(
            "a" * 32, {}, {"reserva": contrato.reserva(reserva(**mudancas))})["codigo"]

    def test_vai_para_a_agenda_e_so_o_recibo_fica(self):
        codigo = self.deixar()
        self.servico._olhar()
        self.assertEqual(self.agenda.receberDoSite.call_args[0][0], codigo)
        self.assertIn("10/01 às 20:30", self.avisos[0])
        with open(os.path.join(self.pasta, "reservas", "importadas", f"{codigo}.json")) as f:
            self.assertNotIn("Bia", f.read())
        self.assertIsNotNone(caixa.caixa_de_reservas(self.pasta).ja_recebido("a" * 32, {}))

    def test_se_a_agenda_nao_gravar_ela_continua_na_caixa(self):
        self.agenda.receberDoSite.return_value = False
        codigo = self.deixar()
        self.servico._olhar()
        self.assertEqual((self.avisos, caixa.codigos(os.path.join(self.pasta, "reservas"))), ([], [codigo]))


class Conferencia(Base):
    def test_sem_avisos_quando_bate(self):
        _, resumo = self.um()
        self.assertEqual((resumo["avisos"], resumo["total"]), ([], "R$ 59,90"))

    def test_valor_trocado_no_arquivo_nao_muda_o_preco(self):
        codigo = self.receber()
        registro = caixa.ler(os.path.join(self.pasta, f"{codigo}.json"))
        registro["valores"]["total"] = registro["pedido"]["totalVisto"] = 1
        self.arquivo(codigo, registro)
        resumo = self.servico.listar()[0]
        self.assertEqual(resumo["total"], "R$ 59,90")
        self.assertIn("O cliente viu o total de R$ 0,01", resumo["avisos"][0])

    def test_esgotado_depois_do_pedido_avisa_e_continua_no_formulario(self):
        codigo = self.receber()
        lojaSite.marcar_esgotado("pizza/a-moda-do-dani", True)
        self.assertEqual(self.servico.listar()[0]["avisos"], ["À Moda do Dani está marcado como esgotado"])
        rascunho = rascunhosPedido.obter(self.servico.revisar(codigo)["rascunhoId"])
        self.assertEqual(rascunho["dados"]["itens"][0]["pedido"], "À Moda do Dani (Grande)")

    def test_item_que_saiu_do_cardapio_fica_como_o_cliente_viu(self):
        codigo = self.receber()
        loja = lojaSite.montar()
        loja["cardapio"]["pizzas"] = [p for p in loja["cardapio"]["pizzas"] if p["codigo"] != "pizza/a-moda-do-dani"]
        with mock.patch.object(lojaSite, "montar", lambda: loja):
            resumo = self.servico.listar()[0]
            rascunho = rascunhosPedido.obter(self.servico.revisar(codigo)["rascunhoId"])
        self.assertIn("saiu do cardápio", resumo["avisos"][0])
        self.assertEqual(resumo["total"], "R$ 59,90")
        self.assertEqual([(i["pedido"], i["valor"]) for i in rascunho["dados"]["itens"]],
                         [("À Moda do Dani (Grande)", "R$ 59,90")])

    def test_entrega_com_taxa_nao_avisa(self):
        _, resumo = self.um(tipo="entrega", endereco=ENDERECO)
        self.assertEqual((resumo["total"], resumo["avisos"]), ("R$ 65,90", []))

    def test_taxa_a_confirmar_ate_o_atendente_digitar(self):
        novo = {**ENDERECO, "cep": "", "bairro": "Vila Nova"}
        codigo, resumo = self.um(tipo="entrega", endereco=novo)
        self.assertEqual(resumo["total"], "R$ 59,90 + taxa a confirmar")
        self.assertIn("Taxa a confirmar: Vila Nova", resumo["avisos"][0])
        dados = pedidosWebService.rascunho_do_pedido(
            self.servico._ler(codigo), lojaSite.montar(), pedidosWebService._mapa())["dados"]
        self.assertEqual((dados["taxaEntrega"], "CEP" in dados["observacaoGeral"]), ("", False))

        self.taxar("Vila Nova", "R$ 9,00")
        resumo = self.servico.listar()[0]
        self.assertEqual(resumo["total"], "R$ 68,90")
        self.assertIn("O cliente ainda não sabe a taxa, que agora é R$ 9,00", resumo["avisos"][0])

    def test_nao_entregamos_descarta_e_ensina(self):
        retirada = self.receber()
        codigo = self.receber(tipo="entrega", endereco={**ENDERECO, "bairro": "Vila Nova"})
        self.assertFalse(self.servico.naoEntregamos(retirada))
        self.assertTrue(self.servico.naoEntregamos(codigo))
        self.assertEqual(([p["codigo"] for p in self.servico.listar()], caixa.codigos(os.path.join(self.pasta, "descartados"))), ([retirada], [codigo]))
        self.assertEqual(len(areaEntrega._decisoes()["vila nova"]["recusas"]), 1)

    def test_taxa_digitada_e_publicada_na_volta_seguinte(self):
        self.servico._publicar()
        taxasBairro.definir("Vila Nova", "R$ 9,00")
        self.servico._olhar()
        self.assertIn("Vila Nova", caixa.ler(os.path.join(self.pasta, "publicado", "loja.json"))["bairros"])

    def test_os_itens_chegam_no_formato_das_telas_de_venda(self):
        codigo = self.receber(itens=[
            item("pizza/dois-queijos", "grande", metade="pizza/a-moda-do-dani", borda="borda/borda-catupiry"),
            item("lanche/hamburguer", "pao_frances"), item("acai/500-ml"), item("bebida/coca-cola-2l", qtd=2)])
        dados = rascunhosPedido.obter(self.servico.revisar(codigo)["rascunhoId"])["dados"]
        self.assertEqual(
            [buscaCardapio.analisar_item_comanda(i["pedido"])["chaveCategoria"] for i in dados["itens"]],
            ["pizzas", "lanches", "acaiTamanhos", "bebidas", "bebidas"])
        self.assertEqual(dados["itens"][0]["borda"]["nome"], "Borda Catupiry")


class Revisao(Base):
    def comanda(self, dados):
        with mock.patch("controllers.balcaoController.rede") as rede:
            balcao = BalcaoController()
            self.assertTrue(balcao.enviarPedido(dados))
        return comandaTextoService._PADRAO_ESTILO.sub("", rede.solicitar_impressao.call_args[0][0].decode("cp850"))

    def test_retirada_leva_telefone_codigo_e_observacao_ate_o_papel(self):
        codigo = self.receber()
        revisao = self.servico.revisar(codigo)
        papel = " ".join(self.comanda(rascunhosPedido.obter(revisao["rascunhoId"])["dados"]).split())
        for trecho in ("(12) 90000-0000", f"#{codigo}", "Sem cebola", "Ana Teste"):
            self.assertIn(trecho, papel)

    def test_o_pedido_so_sai_da_lista_quando_vira_comanda(self):
        codigo = self.receber()
        revisao = self.servico.revisar(codigo)
        self.assertTrue(self.servico.listar()[0]["emRevisao"])
        self.assertEqual(self.servico.esperando(), 0)
        self.assertEqual(self.servico.revisar(codigo)["rascunhoId"], revisao["rascunhoId"])

        # O autosave do formulário não sabe do pedido do site.
        rascunhosPedido.salvar({"id": revisao["rascunhoId"], "tipo": "Balcão", "dados": {"cliente": "Outra"}})
        self.assertTrue(self.servico.listar()[0]["emRevisao"])

        # Descartar o rascunho devolve o pedido.
        rascunhosPedido.apagar(revisao["rascunhoId"])
        self.assertFalse(self.servico.listar()[0]["emRevisao"])

        nova = self.servico.revisar(codigo)["rascunhoId"]
        self.assertTrue(self.servico.concluirRascunho(nova))
        self.assertEqual(self.servico.listar(), [])

    def test_concluir_rascunho_comum_nao_mexe_nos_pedidos_do_site(self):
        self.receber()
        comum = rascunhosPedido.salvar({"tipo": "Balcão", "dados": {"cliente": "Zé"}})
        self.assertFalse(self.servico.concluirRascunho(comum))
        self.assertEqual(len(self.servico.listar()), 1)

    def test_entrega_leva_cep_e_cidade_na_observacao(self):
        codigo = self.receber(tipo="entrega", endereco=ENDERECO)
        revisao = self.servico.revisar(codigo)
        dados = rascunhosPedido.obter(revisao["rascunhoId"])["dados"]
        self.assertEqual(revisao["tipo"], "Entrega")
        self.assertIn("CEP 12062-130 - Taubaté", dados["observacaoGeral"])
        self.assertEqual((dados["endereco"], dados["numero"], dados["taxaEntrega"]), ("Rua Goiás", "196", "R$ 6,00"))


class Ajustes(Base):
    def test_recusa_o_que_o_site_nao_poderia_usar(self):
        for trecho, mudancas in (
            ("DDD", {"whatsapp": "99999"}),
            ("Informe o WhatsApp", {"whatsapp": "", "aceitaPedidos": True}),
            ("pedido mínimo", {"pedidoMinimo": "trinta"}),
            ("sexta", {"horarios": {"5": {"abre": "19h", "fecha": "23:00"}}}),
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.servico.salvarAjustesDaLoja(mudancas))

    def test_whatsapp_ganha_o_codigo_do_brasil(self):
        self.assertEqual(lojaSite.ajustes()["whatsapp"], "5512999990000")

    def test_de_fabrica_o_site_vem_desligado(self):
        os.remove(self.arquivos()[1])
        loja = lojaSite.montar()
        self.assertEqual((loja["aceitaPedidos"], loja["aceitaReservas"], loja["pedidoMinimo"]), (False, False, 0))

    def test_ajuste_corrompido_volta_ao_padrao(self):
        with open(self.arquivos()[1], "w") as f:
            json.dump({"horarios": {"1": "x"}, "reserva": 3, "esgotados": [1, None], "cidades": "a", "aceitaPedidos": "sim"}, f)
        loja = lojaSite.montar()
        self.assertEqual((loja["esgotados"], lojaSite.ajustes()["cidades"], loja["aceitaPedidos"]), ([], [], False))

    def test_maquina_sem_receptor_nao_publica(self):
        os.remove(self.arquivos()[0])
        os.remove(os.path.join(self.pasta, "publicado", "loja.json"))
        self.assertFalse(lojaSite.publicar())
        self.assertFalse(os.path.exists(os.path.join(self.pasta, "publicado", "loja.json")))


class Impressora(unittest.TestCase):
    def test_texto_do_usuario_nao_vira_comando(self):
        saida = formatar_campo("Ana\x1dV\x00\x1bp\x00\nStatus: PG", "data")
        self.assertIn("Ana V  p  Status: PG", comandaTextoService._PADRAO_ESTILO.sub("", saida))


if __name__ == "__main__":
    unittest.main()

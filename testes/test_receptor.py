"""O receptor como a internet o vê: por HTTP, com o Waitress de verdade."""

import http.client
import http.server
import json
import os
import subprocess
import sys
import threading
import time
import unittest
import urllib.parse
from datetime import datetime
from unittest import mock

import waitress

from receptor import aplicacao, caixa, conta, configuracao, contrato, robos
from receptor.__main__ import OPCOES_DO_SERVIDOR
from receptor.limites import Limite, origem_da_conexao
from services import areaEntrega, combosService, lojaSite
from testes.exemplos import ENDERECO, ComLoja, item, pedido, reserva

ORIGEM = "http://localhost:5173"
NOITE = datetime(2026, 1, 6, 20, 0)


class FalsaCloudflare(http.server.BaseHTTPRequestHandler):
    """Responde como o siteverify. O token diz o que ela acha dele."""

    def do_POST(self):
        dados = urllib.parse.parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        token = dados["response"][0]
        self.server.perguntas.append(dados)
        resposta = {"success": token != "robo", "hostname": "localhost", "action": "pedido"}
        if token == "reserva":
            resposta["action"] = "reserva"
        if token == "outro-site":
            resposta["hostname"] = "outro.example"
        if token == "chave-errada":
            resposta = {"success": False, "error-codes": ["invalid-input-secret"]}
        corpo = json.dumps(resposta).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *_):
        pass


class Base(ComLoja):
    def setUp(self):
        super().setUp()
        self.cloudflare = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FalsaCloudflare)
        self.cloudflare.perguntas = []
        threading.Thread(target=self.cloudflare.serve_forever, daemon=True).start()
        self.addCleanup(self.cloudflare.server_close)
        self.addCleanup(self.cloudflare.shutdown)
        self.log, self.agora = [], NOITE
        self.abrir()

    def abrir(self):
        config = configuracao.ler({
            "origens": [ORIGEM],
            "turnstile": {"chaveSite": "publica", "secreta": "segredo",
                          "url": f"http://127.0.0.1:{self.cloudflare.server_port}/"},
        })
        self.app = aplicacao.Aplicacao(
            self.pasta, config, robos.Turnstile(config["secreta"], config["hosts"], config["url"]),
            agora=lambda: self.agora, registrar=self.log.append)
        servidor = waitress.create_server(self.app, host="127.0.0.1", port=0, **OPCOES_DO_SERVIDOR)
        threading.Thread(target=servidor.run, daemon=True).start()
        self.addCleanup(servidor.close)
        self.porta = servidor.effective_port

    def chamar(self, metodo, caminho, corpo=None, **cabecalhos):
        conexao = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=10)
        self.addCleanup(conexao.close)
        padrao = {"Origin": ORIGEM, "Content-Type": "application/json"}
        padrao.update({nome.replace("_", "-"): valor for nome, valor in cabecalhos.items()})
        if corpo is not None and not isinstance(corpo, (bytes, str)):
            corpo = json.dumps(corpo)
        conexao.request(metodo, caminho, corpo, {n: v for n, v in padrao.items() if v is not None})
        resposta = conexao.getresponse()
        self.cabecalhos = resposta.headers
        texto = resposta.read()
        return resposta.status, json.loads(texto) if texto.startswith(b"{") else texto

    def enviar(self, corpo=None, caminho="/api/pedidos", **cabecalhos):
        return self.chamar("POST", caminho, pedido() if corpo is None else corpo, **cabecalhos)

    def erro(self, esperado_status, esperado, *args, **kwargs):
        status, corpo = self.enviar(*args, **kwargs)
        self.assertEqual((status, corpo.get("erro") if isinstance(corpo, dict) else corpo), (esperado_status, esperado))
        return corpo

    def guardados(self, subpasta=""):
        return caixa.codigos(os.path.join(self.pasta, subpasta))


class Pedidos(Base):
    def test_pedido_certo_entra_com_codigo_e_total(self):
        status, corpo = self.enviar()
        self.assertEqual((status, corpo["total"]), (201, 5990))
        self.assertEqual(self.guardados(), [corpo["codigo"]])
        self.assertEqual(self.cloudflare.perguntas[0]["secret"], ["segredo"])

    def test_o_disco_nao_guarda_a_verificacao_nem_campos_inventados(self):
        codigo = self.enviar({**pedido(), "precosConferidos": True, "verificacao": "gente"})[1]["codigo"]
        with open(os.path.join(self.pasta, f"{codigo}.json")) as arquivo:
            texto = arquivo.read()
        self.assertNotIn("gente", texto)
        self.assertNotIn("precosConferidos", texto)

    def test_reenvio_da_o_mesmo_codigo_sem_gastar_outra_verificacao(self):
        primeiro = self.enviar()[1]
        status, segundo = self.enviar(pedido(verificacao="robo"))
        self.assertEqual((status, segundo), (200, primeiro))
        self.assertEqual(len(self.cloudflare.perguntas), 1)

        # Também depois de o atendente aprovar.
        os.makedirs(os.path.join(self.pasta, "aprovados"))
        nome = f"{primeiro['codigo']}.json"
        os.replace(os.path.join(self.pasta, nome), os.path.join(self.pasta, "aprovados", nome))
        self.assertEqual(self.enviar()[1], primeiro)
        self.assertEqual(self.guardados(), [])

    def test_envios_iguais_ao_mesmo_tempo_viram_um_pedido(self):
        respostas = []
        fios = [threading.Thread(target=lambda: respostas.append(self.enviar()[1]["codigo"])) for _ in range(8)]
        [f.start() for f in fios]
        [f.join() for f in fios]
        self.assertEqual((len(respostas), len(set(respostas)), len(self.guardados())), (8, 1, 1))

    def test_mesma_chave_com_outro_pedido_nao_passa(self):
        self.enviar()
        self.erro(409, "chave_repetida", pedido(observacoes="Outra coisa"))

    def test_total_antigo_devolve_o_certo_e_nao_gasta_a_verificacao(self):
        corpo = self.erro(409, "total_mudou", pedido(totalVisto=1))
        self.assertEqual(corpo["total"], 5990)
        self.assertEqual(self.cloudflare.perguntas, [])
        self.assertEqual(self.enviar(pedido(totalVisto=corpo["total"]))[0], 201)

    def test_item_que_acabou_ou_nao_existe(self):
        self.assertTrue(lojaSite.marcar_esgotado("pizza/a-moda-do-dani", True))
        self.assertEqual(self.erro(409, "item_indisponivel")["item"], "À Moda do Dani")
        self.erro(409, "item_indisponivel", pedido(itens=[item("pizza/de-vento", "grande")]))

    def test_loja_fechada_pausada_ou_sem_ninguem_vendo(self):
        self.agora = datetime(2026, 1, 6, 12, 0)
        self.erro(409, "fechado")
        self.agora = NOITE
        self.ajustar(aceitaPedidos=False)
        self.erro(409, "pausado")
        self.ajustar(aceitaPedidos=True)
        lojaSite.retirar()
        self.erro(503, "sistema_fechado")
        self.assertFalse(self.chamar("GET", "/api/loja")[1]["recebendoPedidos"])

    def test_entrega(self):
        entrega = {"tipo": "entrega", "endereco": ENDERECO}
        self.assertEqual(self.enviar(pedido(**entrega, totalVisto=6590))[0], 201)
        self.ajustar(pedidoMinimo="30,00")
        bala = [item("outro/bala", qtd=4)]
        self.assertEqual(self.erro(409, "abaixo_do_minimo", pedido(**entrega, chave="1" * 32, itens=bala))["minimo"], 3000)
        self.ajustar(pedidoMinimo="")
        areaEntrega.marcar_nunca("Jd. dos Estados", True)
        lojaSite.publicar()
        self.erro(409, "fora_da_area", pedido(**entrega, chave="1" * 32))

    def test_entrega_sem_taxa_entra_a_confirmar(self):
        entrega = {"tipo": "entrega", "endereco": {**ENDERECO, "cep": "", "bairro": "Vila Nova"}}
        corpo = self.erro(409, "total_mudou", pedido(**entrega, totalVisto=6590))
        self.assertEqual((corpo["taxa"], corpo["total"]), (None, 5990))
        status, corpo = self.enviar(pedido(**entrega))
        self.assertEqual((status, corpo["taxa"], corpo["total"]), (201, None, 5990))

    def test_consulta_de_entrega(self):
        def perguntar(**mudancas):
            return self.enviar({"versao": 2, "endereco": {**ENDERECO, **mudancas}}, "/api/entrega")
        self.assertEqual(perguntar(bairro="Jd dos Estados", cep=None),
                         (200, {"situacao": "entrega", "taxa": 600, "bairro": "Jardim dos Estados"}))
        self.assertEqual(perguntar(bairro="Vila Nova")[1]["situacao"], "confirmar")
        for falta in ("logradouro", "numero", "bairro", "cidade"):
            self.assertEqual(perguntar(**{falta: " "})[1]["erro"], "contrato", falta)
        self.assertEqual(self.enviar({"versao": 2, "endereco": ENDERECO}, "/api/entrega", Origin=None)[0], 403)
        self.assertEqual(self.guardados(), [])
        self.assertNotIn("Goiás", "".join(self.log))
        lojaSite.retirar()
        self.assertEqual(perguntar()[1]["erro"], "sistema_fechado")

    def test_o_mapa_de_entrega_nao_sai_inteiro(self):
        loja = self.chamar("GET", "/api/loja")[1]
        self.assertEqual((loja["bairros"], loja["menorTaxa"]), (["Jardim dos Estados"], 600))
        self.assertNotIn("ruas", loja)
        self.assertNotIn("probabilidade", json.dumps(loja))


class Robos(Base):
    def test_recusa_robo_outro_site_e_outra_acao(self):
        for token in ("robo", "outro-site", "reserva", "", None):
            with self.subTest(token=token):
                self.erro(403, "verificacao", pedido(verificacao=token))
        self.assertEqual(self.guardados(), [])

    def test_cloudflare_fora_do_ar_recusa(self):
        self.erro(503, "verificacao_fora", pedido(verificacao="chave-errada"))
        self.cloudflare.shutdown()
        self.cloudflare.server_close()
        self.erro(503, "verificacao_fora")
        self.assertEqual(self.guardados(), [])


class Limites(Base):
    def test_excesso_pela_mesma_conexao(self):
        ip = {"CF_Connecting_IP": "203.0.113.5"}
        for n in range(20):
            self.erro(403, "verificacao", pedido(chave=f"{n:032x}", verificacao="robo"), **ip)
        self.erro(429, "muitos_envios", pedido(verificacao="gente"), **ip)
        self.assertGreater(int(self.cabecalhos["Retry-After"]), 0)
        self.assertEqual(self.enviar(CF_Connecting_IP="203.0.113.6")[0], 201)

    def test_excesso_pelo_mesmo_telefone(self):
        for n in range(5):
            self.assertEqual(self.enviar(pedido(chave=f"{n:032x}"), CF_Connecting_IP=f"203.0.113.{n}")[0], 201)
        self.erro(429, "muitos_envios", pedido(chave="f" * 32), CF_Connecting_IP="203.0.113.99")

    def test_caixa_cheia(self):
        with mock.patch.object(caixa, "MAX_ESPERANDO", 1):
            self.enviar()
            self.erro(503, "cheio", pedido(chave="1" * 32))

    def test_janela_anda_e_a_memoria_tem_teto(self):
        agora = [0.0]
        limite = Limite(2, 60, relogio=lambda: agora[0], max_chaves=3)
        self.assertEqual([limite.espera("a"), limite.espera("a")], [0, 0])
        self.assertGreater(limite.espera("a"), 0)
        agora[0] = 61
        self.assertEqual(limite.espera("a"), 0)
        for n in range(100):
            limite.espera(str(n))
        self.assertLessEqual(len(limite._usos), 3)

    def test_ipv6_conta_por_cliente(self):
        self.assertEqual(origem_da_conexao("2001:db8:1:2::1"), origem_da_conexao("2001:db8:1:2:ffff::9"))
        self.assertEqual(origem_da_conexao("<script>"), "desconhecida")


class Http(Base):
    def test_so_o_nosso_site_envia(self):
        for origem in ("https://outro.example", "null", None, ORIGEM + ".outro.example"):
            self.erro(403, "origem", Origin=origem)
            self.assertIsNone(self.cabecalhos["Access-Control-Allow-Origin"])
        # Um formulário de outra página só consegue mandar estes tipos.
        for tipo in ("text/plain", "application/x-www-form-urlencoded", None):
            self.erro(415, "formato", Content_Type=tipo)

    def test_preflight_so_para_o_nosso_site(self):
        self.assertEqual(self.chamar("OPTIONS", "/api/pedidos")[0], 204)
        self.assertEqual(self.cabecalhos["Access-Control-Allow-Origin"], ORIGEM)
        self.assertEqual(self.chamar("OPTIONS", "/api/pedidos", Origin="https://outro.example")[0], 405)

    def test_nao_ha_como_ler_pedidos(self):
        codigo = self.enviar()[1]["codigo"]
        for caminho in ("/", "/api", f"/api/pedidos/{codigo}", f"/{codigo}.json", "/../Config/receptor.json",
                        "/api/loja/", "/api/fila", "/%2e%2e/Config/receptor.json"):
            self.assertEqual(self.chamar("GET", caminho)[0], 404, caminho)
        for caminho in ("/api/pedidos", "/api/reservas"):
            for metodo in ("GET", "DELETE", "PUT"):
                self.assertEqual(self.chamar(metodo, caminho)[0], 405)

    def test_a_loja_so_tem_o_que_e_publico(self):
        status, loja = self.chamar("GET", "/api/loja", Origin=None)
        self.assertEqual((status, loja["recebendoPedidos"], loja["chaveVerificacao"]), (200, True, "publica"))
        self.assertNotIn("segredo", json.dumps(loja))
        self.assertEqual(self.cabecalhos["X-Content-Type-Options"], "nosniff")
        self.assertNotIn("Server", self.cabecalhos)

    def test_corpo_que_nao_presta(self):
        self.erro(400, "formato", "{")
        self.erro(400, "formato", b"\xff\xfe")
        self.erro(400, "formato", "[" * 60_000)
        self.erro(400, "formato", '{"a": ' + "9" * 50_000 + "}")
        self.erro(400, "contrato", "[]")
        self.assertEqual(self.enviar("[" + " " * 100_000 + "]")[0], 413)
        self.assertEqual(self.guardados(), [])

    def test_erro_inesperado_nao_conta_nada_para_fora(self):
        with mock.patch.object(conta, "calcular", side_effect=RuntimeError("caminho secreto")):
            status, corpo = self.enviar()
        self.assertEqual((status, corpo), (500, {"erro": "interno"}))
        self.assertIn("caminho secreto", self.log[-1])

    def test_o_log_nao_tem_dados_do_cliente(self):
        self.enviar(CF_Connecting_IP="203.0.113.5")
        self.enviar(pedido(chave="1" * 32, verificacao="robo"))
        self.enviar(pedido(chave="1" * 32, observacoes=7))
        texto = "\n".join(self.log)
        for dado in ("Ana", "90000", "203.0.113", "cebola"):
            self.assertNotIn(dado, texto)


class Reservas(Base):
    def reservar(self, **mudancas):
        return self.enviar(reserva(**{"verificacao": "reserva", **mudancas}), "/api/reservas")

    def test_reserva_entra_mesmo_com_o_sistema_fechado(self):
        lojaSite.retirar()
        status, corpo = self.reservar()
        self.assertEqual((status, corpo["codigo"][0]), (201, "R"))
        self.assertEqual(self.reservar(), (200, corpo))
        self.assertEqual(self.guardados("reservas"), [corpo["codigo"]])

    def test_fora_dos_limites(self):
        for erro, mudancas in (
            ("reserva_pessoas", {"pessoas": 31}),
            ("reserva_cedo", {"dia": "2026-01-06", "hora": "20:59"}),
            ("reserva_cedo", {"dia": "2026-01-05"}),
            ("reserva_longe", {"dia": "2026-02-06"}),
            ("reserva_horario", {"hora": "12:00"}),
        ):
            with self.subTest(erro=erro, **mudancas):
                self.assertEqual(self.reservar(**mudancas), (409, {"erro": erro}))
        for mudancas in ({"dia": "2026-01-06", "hora": "21:00"}, {"dia": "2026-02-05"}, {"pessoas": 30}):
            self.assertEqual(self.reservar(chave=f"{abs(hash(str(mudancas))):032x}"[:32], **mudancas)[0], 201)

    def test_dia_fechado_e_madrugada(self):
        horarios = {str(d): {"abre": "19:00", "fecha": "02:00"} for d in range(7)}
        # 2026-01-10 é sábado; domingo não abre, mas a noite de sábado entra nele.
        self.ajustar(horarios={**horarios, "0": None})
        self.assertEqual(self.reservar(dia="2026-01-11", hora="01:00")[0], 201)
        self.assertEqual(self.reservar(chave="b" * 32, dia="2026-01-11", hora="20:00")[1]["erro"], "reserva_horario")

    def test_contrato(self):
        for mudancas in ({"dia": "2026-02-30"}, {"dia": "20260110"}, {"hora": "25:00"}, {"hora": "8h"}, {"pessoas": 0},
                         {"pessoas": True}, {"pessoas": "4"}, {"cliente": None}, {"versao": 1}):
            with self.subTest(**mudancas):
                self.assertEqual(self.reservar(**mudancas)[0], 400)


class Contrato(unittest.TestCase):
    def recusa(self, trecho, **mudancas):
        with self.assertRaises(contrato.ForaDoContrato) as erro:
            contrato.pedido(pedido(**mudancas))
        self.assertIn(trecho, str(erro.exception))

    def test_recusa_o_que_nao_e_um_pedido(self):
        um = item("pizza/a", "grande")
        self.recusa("endereço", tipo="entrega")
        self.recusa("a rua", tipo="entrega", endereco={**ENDERECO, "logradouro": " "})
        self.recusa("CEP", tipo="entrega", endereco={**ENDERECO, "cep": "123"})
        self.recusa("modalidade", tipo="mesa")
        self.recusa("modalidade", tipo=["entrega"])
        self.recusa("pagamento", pagamento={})
        self.recusa("itens", itens=[])
        self.recusa("demais", itens=[um] * 61)
        self.recusa("demais", itens=[{**um, "qtd": 60}] * 2)
        self.recusa("telefone", cliente={"nome": "Ana", "telefone": "99999-9999"})
        self.recusa("grande", observacoes="a" * 5000)
        self.recusa("código", itens=[item("../../etc/passwd")])
        self.recusa("parte", itens=[{**um, "adicionais": [{"codigo": "adicional-pizza/bacon", "parte": "segunda"}]}])
        for qtd in (0, -1, 1.5, True, "2", None, 10**9):
            self.recusa("quantidade", itens=[{**um, "qtd": qtd}])
        for total in (-1, 1.5, True, "1", None, 10**9):
            self.recusa("total", totalVisto=total)

    def test_limpa_html_controles_e_quebras_de_linha(self):
        nome = "Ana\x1dV\x00 <img src='http://x/a.png'>\nStatus: PG\u202e\ud800"
        limpo = contrato.pedido(pedido(cliente={"nome": nome, "telefone": "12900000000"}))["cliente"]["nome"]
        self.assertEqual(limpo, "Ana V img src='http://x/a.png' Status: PG")


class Conta(ComLoja):
    def calcular(self, *itens, **mudancas):
        return conta.calcular(contrato.pedido(pedido(itens=list(itens), **mudancas)), lojaSite.montar())

    def test_pizza_meio_a_meio_com_borda_e_adicionais(self):
        feito = self.calcular(item(
            "pizza/dois-queijos", "grande", metade="pizza/a-moda-do-dani", borda="borda/borda-catupiry",
            adicionais=[{"codigo": "adicional-pizza/bacon", "parte": "inteira"},
                        {"codigo": "adicional-pizza/bacon", "parte": "segunda"}]))
        # O sabor mais caro (59,90) + borda (10) + bacon inteiro (14) + meio (8).
        self.assertEqual(feito["total"], 9190)
        linha = feito["linhas"][0]
        self.assertEqual(linha["pedido"], "Dois Queijos / À Moda do Dani (Grande)")
        self.assertEqual([a["sabor"] for a in linha["adicionais"]], ["", "À Moda do Dani"])

    def test_lanche_acai_e_bebida(self):
        feito = self.calcular(
            item("lanche/hamburguer", "pao_frances", adicionais=[{"codigo": "adicional-lanche/bacon-extra"}]),
            item("lanche/hamburguer", "pao_hamburguer"),
            item("acai/500-ml", adicionais=[{"codigo": "adicional-acai/granola"}]),
            item("bebida/coca-cola-2l", qtd=2))
        self.assertEqual([(i["pedido"], i["valor"]) for i in feito["linhas"]], [
            ("Hambúrguer ( frances )", "R$ 29,00"), ("Hambúrguer", "R$ 19,00"), ("Açaí (500 ML)", "R$ 18,50"),
            ("Coca-Cola 2L", "R$ 14,00"), ("Coca-Cola 2L", "R$ 14,00")])
        self.assertEqual(feito["total"], 9450)

    def test_promocao_do_dia_e_combo(self):
        um = self.calcular(item("pizza/dois-queijos", "grande"))
        self.assertEqual((um["total"], um["desconto"]), (4190, 0))
        dois = self.calcular(item("pizza/dois-queijos", "grande", qtd=2))
        self.assertEqual((dois["total"], dois["desconto"], dois["combo"]), (6990, 1390, "Segunda a quinta"))

    def test_o_combo_e_o_mesmo_das_telas_de_venda(self):
        codigos = ["pizza/dois-queijos", "pizza/calabresa", "pizza/a-moda-do-dani", "pizza/catu-frango"]
        for quantos in range(1, 6):
            for tamanho in ("broto", "grande"):
                itens = [item(codigos[(quantos + n) % 4], tamanho, borda="borda/borda-cheddar" if n % 2 else None,
                              metade="pizza/calabresa" if n == 3 else None) for n in range(quantos)]
                feito = self.calcular(*itens)
                _, desconto, _ = combosService.desconto_combo(feito["linhas"])
                self.assertEqual(feito["desconto"], round(desconto * 100), itens)

    def test_dois_combos_possiveis_ficam_para_o_atendente(self):
        loja = lojaSite.montar()
        loja["combos"].append({**loja["combos"][0], "nome": "Outro", "valor": 6000})
        feito = conta.calcular(contrato.pedido(pedido(itens=[item("pizza/calabresa", "grande", qtd=2)])), loja)
        self.assertEqual((feito["desconto"], feito["comboAmbiguo"]), (0, True))

    def test_o_que_nao_se_vende_assim(self):
        for ruim in (item("bebida/coca-cola-2l", metade="pizza/calabresa"), item("pizza/calabresa", "pao_baby"),
                     item("borda/borda-cheddar"), item("bebida/coca-cola-2l", adicionais=[{"codigo": "adicional-pizza/bacon"}]),
                     item("adicional-pizza/bacon", "grande"), item("acai/500-ml", borda="borda/borda-cheddar")):
            with self.subTest(**ruim), self.assertRaises(conta.Indisponivel):
                self.calcular(ruim)

    def test_todo_item_publicado_tem_preco_e_codigo_aceito(self):
        for lista, itens in lojaSite.montar()["cardapio"].items():
            self.assertTrue(itens, lista)
            self.assertEqual(len({i["codigo"] for i in itens}), len(itens))
            for publicado in itens:
                self.assertTrue(contrato._CODIGO_ITEM.fullmatch(publicado["codigo"]), publicado)

    def test_a_taxa_a_confirmar_fica_fora_do_total(self):
        limpo, loja = contrato.pedido(pedido()), lojaSite.montar()
        self.assertEqual([conta.calcular(limpo, loja, taxa)["total"] for taxa in (0, 750, None)], [5990, 6740, 5990])


class Prazo(ComLoja):
    def test_apaga_so_o_que_passou_de_30_dias(self):
        agora = time.time()
        for subpasta in ("", "aprovados", "reservas", os.path.join("reservas", "importadas")):
            for codigo, dias in (("NNNNN", 29), ("VVVVV", 31)):
                caminho = os.path.join(self.pasta, subpasta, f"{codigo}.json")
                caixa.escrever(caminho, {})
                os.utime(caminho, (agora - dias * 86_400,) * 2)
        os.utime(os.path.join(self.pasta, "publicado", "loja.json"), (0, 0))
        self.assertEqual(caixa.apagar_antigos(self.pasta), 4)
        self.assertEqual(caixa.codigos(os.path.join(self.pasta, "aprovados")), ["NNNNN"])
        self.assertTrue(os.path.exists(os.path.join(self.pasta, "publicado", "loja.json")))


class Configuracao(unittest.TestCase):
    def test_nao_abre_sem_protecao(self):
        publico = "https://pedidos.exemplo.com.br"
        chaves = {"chaveSite": "a", "secreta": "b"}
        for trecho, dados in (
            ("verificação contra robôs", {"origens": [publico]}),
            ("de teste", {"origens": [publico], "turnstile": {"chaveSite": "a", "secreta": "1x0000000000AA"}}),
            ("local pode", {"origens": [publico], "turnstile": {**chaves, "url": "http://x"}}),
            ("https", {"origens": ["http://pedidos.exemplo.com.br"], "turnstile": chaves}),
            ("origens", {}),
            ("não é um endereço", {"origens": ["*"], "turnstile": chaves}),
            ("não é um endereço", {"origens": [publico + "/pagina"], "turnstile": chaves}),
            ("chaveSite", {"origens": [publico], "turnstile": {"secreta": "b"}}),
            ("porta", {"origens": [publico], "turnstile": chaves, "porta": 80}),
        ):
            with self.subTest(trecho=trecho), self.assertRaisesRegex(configuracao.ConfiguracaoInvalida, trecho):
                configuracao.ler(dados)
        self.assertEqual(configuracao.ler({"origens": [publico], "turnstile": chaves})["hosts"], {"pedidos.exemplo.com.br"})


class Isolamento(unittest.TestCase):
    def test_o_receptor_nao_carrega_o_resto_do_sistema(self):
        codigo = ("import sys, receptor.__main__, receptor.conta; "
                  "print([m for m in sys.modules if m.split('.')[0] in ('services', 'controllers', 'Config', 'PyQt6')])")
        saida = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, check=True).stdout
        self.assertEqual(saida.strip(), "[]")


if __name__ == "__main__":
    unittest.main()

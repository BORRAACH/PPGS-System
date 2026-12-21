"""A pizzaria entrega neste endereço? E por quanto?

Responde olhando `mapa`, o documento que services/areaEntrega.py prepara: a
situação e a taxa de cada bairro, e em que bairros cada rua fica. Nenhuma conta
de distância ou probabilidade acontece aqui.

Três respostas:
  entrega       com a taxa;
  confirmar     o pedido entra sem taxa, e o atendente diz se entrega e por
                quanto, antes de qualquer coisa ser feita;
  nao_entrega.

Na dúvida é sempre "confirmar": nem promete uma taxa errada, nem perde a venda."""

import re
from difflib import SequenceMatcher

from receptor.lugares import TIPOS_DE_VIA, bairros_equivalentes, normalizar_endereco

ENTREGA, CONFIRMAR, NAO_ENTREGA = "entrega", "confirmar", "nao_entrega"

# "Jardim Garces" e "Jardim Garcez", entre os bairros da MESMA rua.
_PARECIDO = 0.85


def _sem_tipo(rua):
    primeira, _, resto = rua.partition(" ")
    return resto if resto and primeira in TIPOS_DE_VIA else rua


class Mapa:
    def __init__(self, documento):
        self._cidade = normalizar_endereco(documento["cidade"])
        self._cidades = {normalizar_endereco(c) for c in documento["cidades"]}
        self._bairros = documento["bairros"]
        self._ruas = documento["ruas"]
        self._sem_tipo = {}
        for rua, trechos in self._ruas.items():
            self._sem_tipo.setdefault(_sem_tipo(rua), []).extend(trechos)

    def _bairros_da_rua(self, rua, numero):
        """Chaves dos bairros onde esse número da rua pode ficar."""
        rua = normalizar_endereco(rua)
        trechos = self._ruas.get(rua) or self._sem_tipo.get(_sem_tipo(rua)) or []
        digitos = re.match(r"[0-9]{1,6}", numero)
        if digitos:
            n = int(digitos.group())
            # Sem números anotados, o trecho veio de uma comanda já feita.
            no_numero = [t for t in trechos if t[1] is None or t[1] <= n <= t[2]]
            trechos = no_numero or trechos
        return list(dict.fromkeys(t[0] for t in trechos if t[0] in self._bairros))

    def _achar(self, bairro, da_rua):
        """A chave do bairro escrito pelo cliente, ou None."""
        chave = normalizar_endereco(bairro)
        if chave in self._bairros:
            return chave
        for candidato in da_rua:
            if bairros_equivalentes(chave, candidato) or SequenceMatcher(None, chave, candidato).ratio() >= _PARECIDO:
                return candidato
        return None

    def avaliar(self, endereco):
        """{"situacao", "taxa": centavos ou None, "bairro", "motivo",
        "probabilidade"}. Os dois últimos são para o atendente."""
        cidade = normalizar_endereco(endereco["cidade"])
        if self._cidade and cidade != self._cidade:
            return self._em_outra_cidade(endereco["bairro"], cidade)

        da_rua = self._bairros_da_rua(endereco["logradouro"], endereco["numero"])
        chave = self._achar(endereco["bairro"], da_rua)
        recusados = [c for c in da_rua if self._bairros[c]["situacao"] == NAO_ENTREGA]
        if chave is None:
            if da_rua and len(recusados) == len(da_rua):
                return _resposta(NAO_ENTREGA, endereco["bairro"], "rua_fora")
            return _resposta(CONFIRMAR, endereco["bairro"], "bairro_desconhecido")

        registro = self._bairros[chave]
        if registro["situacao"] == ENTREGA and da_rua and chave not in da_rua:
            # A rua fica em outro bairro. O nome do balcão nem sempre é o do
            # mapa, então só importa se a resposta mudaria.
            if not any(self._bairros[c]["situacao"] == ENTREGA and self._bairros[c]["taxa"] == registro["taxa"]
                       for c in da_rua):
                return _resposta(CONFIRMAR, registro["nome"], "rua_em_outro_bairro", registro)
        return _do_registro(registro)

    def _em_outra_cidade(self, bairro, cidade):
        if cidade not in self._cidades:
            return _resposta(NAO_ENTREGA, bairro, "outra_cidade")
        # "Centro" de lá não é o "Centro" daqui (ver taxasBairro.com_cidade).
        registro = self._bairros.get(f"{normalizar_endereco(bairro)} {cidade}")
        return _do_registro(registro) if registro else _resposta(CONFIRMAR, bairro, "outra_cidade")


def _do_registro(registro):
    motivo = {ENTREGA: "", NAO_ENTREGA: "longe"}.get(
        registro["situacao"], "sem_taxa" if registro["taxa"] is None else "pouco_provavel")
    return _resposta(registro["situacao"], registro["nome"], motivo, registro)


def _resposta(situacao, bairro, motivo, registro=None):
    return {
        "situacao": situacao,
        "taxa": registro["taxa"] if registro and situacao == ENTREGA else None,
        "bairro": bairro,
        "motivo": motivo,
        "probabilidade": registro["probabilidade"] if registro else None,
    }

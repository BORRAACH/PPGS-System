"""Quantos envios cabem em cada janela de tempo.

Fica só na memória: reiniciar o receptor zera a contagem, e o endereço de
internet do cliente nunca vai para o disco."""

import ipaddress
import threading
import time
from collections import OrderedDict, deque

MINUTO = 60


class Limite:
    def __init__(self, quantos, janela, relogio=time.monotonic, max_chaves=10_000):
        self._quantos, self._janela = quantos, janela
        self._relogio, self._max_chaves = relogio, max_chaves
        self._usos = OrderedDict()
        self._trava = threading.Lock()

    def espera(self, chave):
        """Registra um uso e devolve 0, ou os segundos até poder de novo."""
        agora = self._relogio()
        with self._trava:
            usos = self._usos.setdefault(chave, deque())
            self._usos.move_to_end(chave)
            # Teto de memória: sai quem está parado há mais tempo.
            while len(self._usos) > self._max_chaves:
                self._usos.popitem(last=False)
            while usos and usos[0] <= agora - self._janela:
                usos.popleft()
            if len(usos) >= self._quantos:
                return max(1, int(usos[0] + self._janela - agora) + 1)
            usos.append(agora)
            return 0


def origem_da_conexao(endereco):
    """No IPv6 um aparelho tem bilhões de endereços: conta o bloco /64, que é
    o que a operadora entrega a cada cliente."""
    try:
        ip = ipaddress.ip_address(endereco)
    except ValueError:
        return "desconhecida"
    if ip.version == 6:
        return str(ipaddress.ip_network((ip, 64), strict=False))
    return str(ip)

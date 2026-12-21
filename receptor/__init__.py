"""O receptor: o único pedaço do sistema que a internet alcança.

  celular -> Cloudflare -> túnel -> receptor (127.0.0.1) -> pedidos_web/

É um processo separado do PPGS System de propósito. Ele só conhece três coisas:

  pedidos_web/publicado/loja.json   o que o PPGS System publica para o site
                                    (cardápio, horários). Nada secreto;
  pedidos_web/publicado/entrega.json   a situação e a taxa de cada bairro, e em
                                    que bairro fica cada rua. Responde uma
                                    consulta por vez e nunca sai inteiro;
  pedidos_web/                      a caixa onde ele deixa o que chegou.

Nada aqui importa o resto do sistema (services, controllers, PyQt6): uma falha
neste pacote não dá acesso às comandas, aos clientes nem à malha. O caminho
contrário é permitido: o PPGS System usa `contrato` e `conta` para conferir de
novo o que o receptor gravou."""

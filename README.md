# PPGS System

Sistema de gestão de pedidos para pizzaria: tirar pedidos no balcão e para
entrega, montar pizzas/lanches/bebidas/outros a partir de um cardápio,
imprimir a comanda na impressora térmica, consultar/editar/apagar comandas
já feitas, e compartilhar os pedidos automaticamente entre várias máquinas
na mesma rede local (sem servidor central).

## Como o projeto funciona

- **Interface**: `PyQt6` + `QML`. `main.py` cria a `QGuiApplication`, sobe
  uma `QQmlApplicationEngine` e carrega `qml/main.qml`, que monta a barra
  lateral de navegação (`qml/components/LateralBar.qml`) e troca de página
  num `StackView` — Balcão, Entrega, Consulta e Rede.
- **Ponte Python ↔ QML**: cada tela fala com um *controller* (`QObject`
  registrado como context property em `main.py`):
  - `BalcaoController` / `EntregaController` (`controllers/`) — recebem os
    dados do pedido montado na tela, geram o texto da comanda (com os
    códigos ESC/POS de negrito da impressora térmica embutidos), salvam em
    `pedidos/*.txt` e mandam imprimir.
  - `ConsultaController` — lista, reabre para edição e apaga as comandas
    salvas em `pedidos/`.
- **Cardápio**: os itens de pizzas/lanches/bebidas/outros vêm de
  `data/cardapio/*.json`, carregados via `XMLHttpRequest` nas telas
  correspondentes (`qml/pages/pedidos/`), usando um caminho absoluto
  montado a partir da raiz do projeto (`raizProjeto`, exposto pelo
  `main.py`) — não depende de onde o `.qml` está na árvore.
- **Impressão** (`services/printerService.py` + `services/printer/`):
  detecta o sistema operacional automaticamente e usa CUPS (`lp`/`lpstat`)
  no Linux ou `win32print`/PowerShell (`Win32_Printer`) no Windows. Se
  nenhuma impressora for encontrada, o pedido continua salvo em
  `pedidos/` mesmo assim — só a impressão falha, sem derrubar o app.
- **Rede local entre máquinas** (`services/rede/`): ao abrir, cada
  instância do app anuncia e descobre as outras na mesma rede local
  (mDNS/DNS-SD, via `zeroconf` — o mesmo mecanismo pelo qual impressoras e
  Chromecasts aparecem sozinhos) e forma uma malha completa entre elas
  (TCP), sem nenhuma precisar ser "servidor". Pedidos criados/apagados em uma máquina são
  transmitidos direto para todas as outras conectadas, e quem estava
  offline recebe o que faltar assim que reconecta. A tela **Rede**
  (`qml/pages/rede/Rede.qml`) mostra quais máquinas estão conectadas agora;
  a tela **Consulta** atualiza sozinha quando um pedido chega pela rede.
  Detalhes do protocolo em [`architecture/EXPLAIN.md`](architecture/EXPLAIN.md).

## Sistemas operacionais suportados

| Sistema | Interface / pedidos / rede local | Impressão |
|---|---|---|
| **Windows** (10+) | ✅ | ✅ (spooler do Windows via `win32print`/PowerShell) |
| **Linux** | ✅ | ✅ (via CUPS — `lp`/`lpstat`) |
| macOS | não testado | ❌ (sem implementação em `services/printer/`) |

Requer **Python 3.14 ou mais recente** (`.python-version` / `pyproject.toml`).

## Dependências

O projeto instala a maior parte sozinho na primeira execução (ver
["Como instalar"](#como-instalar-e-rodar) abaixo) — esta lista é só pra
referência do que é usado por trás:

**Comuns aos dois sistemas**
- Python ≥ 3.14
- [`PyQt6`](https://pypi.org/project/PyQt6/) (interface QML) — instalado
  via pip automaticamente.
- [`qtawesome`](https://pypi.org/project/QtAwesome/) (ícones — Font
  Awesome, Material Design Icons etc., ver `qml/components/Icone.qml`) —
  instalado via pip automaticamente.
- [`zeroconf`](https://pypi.org/project/zeroconf/) (mDNS/DNS-SD: é como
  cada máquina acha as outras na rede local, ver
  `services/rede/descoberta.py`) — instalado via pip automaticamente. Sem
  ele o app ainda abre, e a descoberta cai num broadcast UDP de reserva.

**Windows**
- [`pywin32`](https://pypi.org/project/pywin32/) (acesso ao spooler de
  impressão via `win32print`) — instalado via pip automaticamente.
- PowerShell (`Get-CimInstance`, `Get-PrinterPort`, `Get-PrinterDriver`) e o
  spooler de impressão do Windows — já vêm com o sistema operacional, nada
  a instalar.

**Linux**
- CUPS (comandos `lp` e `lpstat`) para detectar e enviar para impressoras —
  se não estiver instalado, o app tenta instalar sozinho via `apt-get`,
  `dnf`, `yum`, `pacman` ou `zypper` (o que estiver disponível), pedindo
  privilégio de root sem senha; se não conseguir, avisa no console e
  continua funcionando normalmente (só sem imprimir).
- Bibliotecas do Qt6 (OpenGL/EGL, xcb, fontconfig, D-Bus, Kerberos) — numa
  instalação Linux com ambiente gráfico (X11/Wayland) normal, essas já
  costumam estar presentes. Rodando em algo bem mínimo (ex: um container),
  veja a lista completa de pacotes `apt` em
  [`docker/Dockerfile`](docker/Dockerfile).
- Firewall: ao abrir, o sistema tenta abrir portas UDP/TCP locais para a
  rede entre máquinas — se o firewall perguntar, basta permitir.

## Como instalar e rodar

```bash
git clone git@github.com:BORRAACH/PPGS-System.git
cd pizzeria_system
python main.py   # ou "python3 main.py", dependendo do sistema
```

Não precisa instalar nada manualmente antes: ao rodar `main.py`, o
`Config/preConfig.py` roda primeiro e:
1. Confirma que `PyQt6` (e, no Windows, `pywin32`) importam de verdade; se
   não, instala via `pip install` automaticamente.
2. No Linux, confirma que `lp`/`lpstat` (CUPS) existem; se não, tenta
   instalar pelo gerenciador de pacotes disponível.

Se alguma dessas etapas não conseguir resolver sozinha (sem internet, sem
permissão), o app avisa exatamente o que falhou e o comando pra rodar à
mão, em vez de travar com um traceback.

Depois de rodando, a janela abre direto na tela inicial, com a barra
lateral para navegar entre Balcão, Entrega, Consulta e Rede.

### Atalho de duplo clique no Windows (.exe)

Para não precisar abrir o terminal em cada máquina da pizzaria, o diretório
[`launcher/`](launcher/) gera um `SistemaDePedidos.exe`. Rode uma vez, **no
Windows**:

```bat
launcher\gerar_exe.bat
```

O `.exe` aparece na raiz do projeto (alguns MB: o PyInstaller embute o
interpretador Python dentro dele, mesmo o lançador sendo um script curto). Coloque-o na Área de Trabalho como
**atalho** (botão direito no `.exe` > Enviar para > Área de trabalho) — não
copie o arquivo para fora da pasta, porque ele procura o `main.py` ao lado
dele.

Esse executável **não contém o sistema**: ele acha o Python (preferindo o
`.venv` do projeto) e roda o `main.py` que está no disco, sem a janela preta
de console. Isso é de propósito — empacotar o app inteiro num `.exe`
congelaria o código dentro do binário, e a atualização automática
(`Config/atualizador.py`, que faz `git merge` e conta que os imports
seguintes leiam os arquivos novos) deixaria de funcionar; `data/cardapio/`
também precisa continuar no disco, já que a tela Cardápio o edita e a malha
o sincroniza em tempo de execução.

Como consequência, a máquina precisa ter o Python instalado e o projeto
clonado — o mesmo que já é necessário hoje. Se faltar qualquer um dos dois, o
atalho abre uma caixa de erro dizendo exatamente o que fazer, em vez de não
fazer nada ao ser clicado.

Só é preciso gerar o `.exe` de novo se `launcher/iniciar.py` mudar: as
atualizações do sistema continuam chegando por git, sem tocar no executável.

### Rede protegida: como cada máquina entra

Só máquinas aprovadas trocam comandas, caixa e o cadastro de clientes. Cada
instalação tem a sua cópia da chave da rede, e ninguém digita chave nenhuma:

1. **Na primeira máquina**, abra a tela **Rede** e clique em **Criar rede nesta
   máquina**. Faça isso uma vez só na pizzaria.
2. **Em cada outra máquina**, abra a tela **Rede**: as máquinas já na rede
   aparecem na lista. Clique em **Pedir para entrar**; a tela mostra um código
   de 6 dígitos.
3. **Numa máquina que já está na rede** aparece, em qualquer tela, o pedido com
   um código. Confira se é o **mesmo código** da máquina nova e clique em
   aceitar (com o código de usuário, se houver usuários cadastrados). Se os
   códigos forem diferentes, recuse.

Enquanto uma máquina não entra na rede ela salva e imprime comandas
normalmente, só não compartilha nada; ao entrar, recebe tudo o que perdeu.
Máquina reinstalada, ou com o Windows trocado, pede para entrar de novo.

**Clientes da Entrega.** O telefone, o nome e o endereço de cada cliente ficam
nas próprias máquinas, replicados pela rede — com qualquer máquina desligada,
as outras continuam fazendo o autofill por telefone. Em disco o cadastro vai
cifrado (`pedidos/.sync/clientes.bin`), com uma chave que o Windows protege
para aquela conta e aquela máquina: copiar a pasta do sistema não entrega os
dados.

O que isso não cobre: as comandas (`pedidos/*.txt`) continuam em texto no disco,
e tirar uma máquina da rede (uma máquina roubada, por exemplo) ainda não é
possível sem trocar a chave de todas.

Não existe mais servidor separado: o `ppgs_server` saiu. Na máquina que o
hospedava, a primeira abertura da versão nova encerra o processo antigo; o
banco dele (`%LOCALAPPDATA%\PPGS\dados\pizzeria.db`) fica onde está, sem ser
lido nem apagado.

### Rodando em mais de uma máquina

Basta abrir o app em cada computador da mesma rede local e aprovar a entrada
de cada um uma vez (ver acima) — depois disso elas se encontram sozinhas, sem
configurar IP; acompanhe pela tela **Rede** quantas máquinas estão conectadas.

### Testando a malha de rede sem várias máquinas físicas

O diretório [`docker/`](docker/) sobe 4 instâncias do app em containers
separados (rede isolada) para validar a descoberta e sincronização entre
"máquinas" sem precisar de hardware extra — ver os comentários no topo de
`docker/docker-compose.yml` para o passo a passo.

### Durante o desenvolvimento

`dev_watch.py` roda `main.py` num subprocesso e reinicia sozinho a cada
mudança de arquivo do projeto — útil para não precisar reiniciar
manualmente a cada edição:

```bash
python dev_watch.py
```

## Pedidos e reservas pelo site

O cliente monta o pedido, ou pede uma reserva de mesa, no celular (projeto
PPGS-Site). Chega aqui, um atendente revisa, e a comanda sai na regra da
modalidade dela. Nada imprime sozinho.

```
celular → Cloudflare → túnel → receptor (127.0.0.1) → pedidos_web/ → PPGS System
```

O **receptor** é um programa separado (`python -m receptor`), o único que
conversa com a internet. O PPGS System o abre e o fecha junto com ele, e o reabre
se cair. Ele não lê comandas, clientes nem caixa: só conhece o
cardápio publicado e a pasta onde deixa o que chegou. Um defeito nele não abre o
resto do sistema. Só a máquina que tem `Config/receptor.json` recebe:

```json
{
  "origens": ["https://endereco-do-site"],
  "turnstile": {"chaveSite": "...", "secreta": "..."}
}
```

Com site público ele se recusa a abrir sem a verificação contra robôs. Para
desenvolver, `{"origens": ["http://localhost:5173"]}` basta, e o receptor se abre
à mão, com `python -m receptor`.

- **Pedidos do site**: o que chegou, com os valores recalculados pelo cardápio
  desta máquina. "Revisar" abre no Balcão ou na Entrega.
- **Loja no site** (botão nessa tela, só na máquina que recebe): pausar,
  WhatsApp, pedido mínimo, bairros em que nunca entregamos, cidades vizinhas,
  horários, limites da reserva e o que acabou hoje. Vem tudo desligado. Cardápio, taxas por bairro, promoções e
  combos são os que já existem no sistema.
- **Reservas**: o atendente confirma pelo WhatsApp e escolhe a mesa. A agenda é
  replicada para as outras máquinas, cifrada em disco.

Com o sistema fechado ou o computador desligado, o site continua no ar com a
última cópia do cardápio, mas não recebe pedidos, e a reserva segue só pelo
WhatsApp. O que o site mandou é apagado
depois de 30 dias.

### Colocar no ar

O domínio é `ppgs-pizza.app`, na Cloudflare. Escolha **um** PC da rede para receber: é
ele que liga o site a esta malha. Os nomes de menu podem mudar.

1. **Túnel.** No painel, em Networking > Tunnels, crie um túnel, escolha o sistema
   do PC e rode nele, como administrador, o comando que aparece. O `cloudflared`
   passa a abrir com o computador. O comando leva uma senha: não o guarde no
   repositório nem o rode em outro PC, ou os pedidos se dividem entre os dois.
2. **Endereço.** No túnel, em Routes > Add route > Published application, informe
   `ppgs-pizza.app`, sem subdomínio nem caminho, e o serviço `http://127.0.0.1:8791`.
   Em DNS, confira que o registro existe e está com o proxy ligado.
3. **Verificação contra robôs.** Em Turnstile, crie um widget para esse endereço.
4. **Receptor.** No PC, crie `Config/receptor.json` na pasta de dados (com o
   instalador do Windows, `%LOCALAPPDATA%\PizzariaSistema`), com
   `https://ppgs-pizza.app` em `origens` e as duas chaves do widget.
   Reabra o PPGS System.
5. **Site.** Siga "Publicar" no README do PPGS-Site.
6. **Loja.** Em Pedidos do site > Loja no site, informe o WhatsApp e ligue os
   pedidos e as reservas.

Para conferir, abra `https://ppgs-pizza.app/api/loja`: aparece o
cardápio, com `"recebendoPedidos": true` depois do passo 6. Se não aparecer, a tela
Pedidos do site diz o que falta no receptor; se ela não reclamar de nada, o
problema está no túnel.

No Windows o `cloudflared` não se atualiza sozinho: de tempos em tempos, rode
`cloudflared update` como administrador e reinicie o serviço.

### Onde entregamos, e por quanto

O cliente escreve rua, número e bairro (o CEP é opcional), e o site pergunta ao
receptor. A resposta segue esta ordem:

| Bairro | O site responde |
|---|---|
| marcado "nunca entregamos" | não entrega |
| com taxa | entrega, com a taxa que o atendente digitou por último |
| sem taxa, chance de 15% ou mais | o pedido entra com a **taxa a confirmar** |
| sem taxa, chance menor que 15% | não entrega |

Também fica a confirmar quando a rua não é daquele bairro, quando ninguém conhece
o bairro, e quando um bairro com taxa vem sendo recusado.

A chance é uma probabilidade, não um raio. Ela aprende com o tempo de carro até o
bairro, as entregas feitas, os "nunca entregamos" e o botão **Não entregamos aí** da
tela Pedidos do site. A equação está explicada em
`services/probabilidadeEntrega.py`; quem junta os dados é `services/areaEntrega.py`.
Para ver a chance de um bairro, procure por ele em **Loja no site**.

A taxa de outra cidade é guardada como "Centro (Tremembé)" e não mexe na do Centro
daqui. O tempo de carro depende do mapa de ruas e do cadastro do IBGE, que o sistema
baixa sozinho; sem eles, todo bairro sem taxa fica a confirmar.

## Estrutura do projeto

```
Config/            Dependências (preConfig.py) e setup de impressora (Linux)
controllers/       Ponte QML ↔ Python (Balcão, Entrega, Consulta)
data/cardapio/     Catálogo de pizzas/lanches/bebidas/outros (JSON)
docker/            Ambiente de teste da rede local com múltiplas instâncias
equacoes/          Documentos (LaTeX e PDF) que explicam as equações do sistema
pedidos/           Comandas salvas (.txt), geradas em tempo de execução
qml/               Interface: componentes, páginas e o tema (qml/estilo/)
receptor/          Recebe os pedidos do site (programa à parte)
services/          Impressão (services/printer/) e rede local (services/rede/)
architecture/      Notas de arquitetura (ex: protocolo da rede local)
main.py            Ponto de entrada
```

## Testes automáticos

```bash
python -m unittest
```

Cobrem o caminho dos pedidos e das reservas do site (receptor, validação, preços, revisão, comanda e agenda). Rodam numa pasta de dados temporária: não tocam nas comandas, no cardápio nem na impressora.

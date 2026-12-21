from Config import caminhos, logConfig

# Antes do log: com a pasta de dados separada do código (PIZZARIA_DADOS), o
# cardápio de série precisa estar lá antes de qualquer tela ler.
caminhos.semear_dados()

# O mais cedo possível — antes até do preConfig, senão os prints dele
# escapam do log. Redireciona stdout/stderr para logs/app.log (além do
# console, quando existir um) sem precisar tocar nos vários print() já
# espalhados pelo código (ver Config/logConfig.py).
logConfig.configurar_logging()

from Config import preConfig

preConfig.garantir_dependencias()

# A primeira coisa visível do sistema. Vem logo depois do preConfig porque é
# ele que garante o PyQt6, e antes de todo o resto porque o que vem a seguir
# (a checagem de atualizações) é a parte mais demorada da abertura — sem isto,
# são segundos de tela vazia depois do duplo clique. Cria a QApplication do
# processo, que main.py reaproveita lá embaixo.
from services import splashInicializacao

_app_splash, _splash = splashInicializacao.iniciar()

from Config import atualizador, impressoraWindows

# Antes dos imports do resto do app (logo abaixo): se o usuário aceitar
# atualizar, o `git merge --ff-only` deixa os arquivos novos no disco a tempo
# desses imports pegarem o código atualizado, e a atualização vale JÁ NESTA
# execução. Foi tentado adiar isto para depois da janela (é o que mais pesa na
# abertura: ~1,6s, até 15s com internet ruim), mas aí o app já está com o
# código antigo carregado em memória e a atualização só passaria a valer na
# abertura seguinte — o que não vale a espera economizada.
#
# Devolve a QApplication criada pra perguntar (se alguma foi criada) pra
# reaproveitar mais abaixo: só pode existir uma por processo. Com o splash já
# de pé, ela é sempre a mesma que veio de lá.
_splash.mensagem("Verificando atualizações...")
_app_atualizador = atualizador.verificar_atualizacoes()

import sys
import os
import threading

try:
    from PyQt6.QtCore import QObject, pyqtSlot, QTimer, QVariant, QUrl
    from PyQt6.QtGui import QGuiApplication
    from PyQt6.QtQml import QQmlApplicationEngine

    from controllers.balcaoController import BalcaoController
    from controllers.entregaController import EntregaController
    from controllers.salaoController import SalaoController
    from controllers.consultaController import ConsultaController
    from controllers.fechamentoController import FechamentoController
    from controllers.estatisticasController import EstatisticasController
    from controllers.usuariosController import UsuariosController
    from controllers.rascunhosController import RascunhosController
    from controllers.clientesController import ClientesController
    from controllers.taxasBairroController import TaxasBairroController
    from controllers.reservasController import ReservasController
    from controllers.temaController import TemaController
    from controllers.rotasController import RotasController
    from controllers.validacaoEnderecoController import ValidacaoEnderecoController
    from services.rede import rede
    from services.pedidosWebService import pedidos_web
    from services import limpezaServidorAntigo
    from services.printer import invalidar_cache as invalidar_cache_impressoras
    from services.sugestoesEndereco import sugestoes_endereco
    from services.iconProvider import IconProvider
    from services import redeQml
    from services.comandaEstiloService import ComandaEstiloController
    from services import comandaImagemService
    from services.cardapioService import CardapioController
    from services.statusInicializacaoService import status
    from Config import diagnosticar_impressora, fontes
except ImportError as erro:
    # preConfig.garantir_dependencias() já tentou instalar tudo sozinho —
    # se mesmo assim algo continua faltando (sem internet, sem permissão
    # etc.), termina aqui com uma mensagem clara em vez de um traceback cru.
    #
    # Pega ImportError e não só ModuleNotFoundError de propósito: no Linux é
    # comum o pacote estar instalado mas o .so não carregar por falta de uma
    # lib do sistema (libGL.so.1, libxcb-cursor.so.0...) — isso é ImportError
    # puro, e antes escapava daqui como traceback cru.
    #
    # erro.name é o módulo exato (ex: "PyQt6.QtQml"), não necessariamente o
    # nome do pacote pip — busca o pacote real em preConfig quando possível.
    modulo = erro.name or "<desconhecido>"
    pacote = modulo
    for nome_pacote, nomes_modulos, _plataforma in preConfig._DEPENDENCIAS_PIP:
        if any(
            modulo == m or modulo.startswith(m.split(".")[0] + ".")
            for m in nomes_modulos
        ):
            pacote = nome_pacote
            break

    print(
        f"[main] Não foi possível carregar a dependência '{modulo}' mesmo "
        "depois do preConfig tentar instalá-la automaticamente."
    )
    # A mensagem original diz QUAL é o problema de verdade: "No module named
    # X" (não instalado) é bem diferente de "libGL.so.1: cannot open shared
    # object file" (instalado, faltando lib do sistema).
    print(f"[main] Erro original: {erro}")

    dica_distro = preConfig._dica_pacote_da_distro(pacote)
    if dica_distro:
        print(
            f"[main] No Linux, o caminho mais confiável é instalar pela distribuição: {dica_distro}"
        )
    print(f"[main] Alternativa: pip install {pacote}")
    sys.exit(1)

# Só agora, com o PyQt6 garantidamente importado: manda os erros/avisos de
# QML (que o Qt escreve no stderr do sistema, fora do alcance do
# logConfig) também pro logs/app.log — sem isso, uma tela que não carrega
# ou um binding quebrado não deixa rastro nenhum no log.
logConfig.instalar_captura_de_mensagens_qt()

_splash.mensagem("Carregando o sistema...")

# codigo perigoso
os.environ["QML_XHR_ALLOW_FILE_READ"] = "1"


def _iniciar_rede():
    """Sobe a malha local. Roda na thread da interface (via QTimer), não numa
    thread de fundo: RedeService cria QTcpServer/QTimer, que pertencem à
    thread onde foram criados e não podem ser acionados de fora. O que era
    lento aqui — o registro mDNS, ~1,6s — passou a acontecer numa thread
    dentro da própria descoberta (ver services/rede/descoberta.py), então
    esta chamada volta na hora e o "Rede local no ar" chega depois, pelo
    sinal `iniciada`."""
    status.iniciando("rede", "Iniciando rede local...")
    rede.iniciar()


def _mostrar_resultado_da_atualizacao():
    """Conta na caixa de status o que a checagem de atualizações concluiu.

    Ela já aconteceu lá em cima, antes de existir qualquer janela — este é o
    primeiro momento em que dá para mostrar o resultado ao usuário (ver
    Config/atualizador.ultimo_resultado)."""
    texto, ok = atualizador.ultimo_resultado()
    if ok:
        status.concluida("atualizacao", texto)
    else:
        status.falhou("atualizacao", texto)


def _tarefas_de_fundo():
    """Chamado numa thread à parte depois que a janela já carregou (ver
    __main__ abaixo). Só faz configuração/diagnóstico de impressora — nada
    aqui é necessário para a interface aparecer, e ambos já eram melhor
    esforço (nunca levantam exceção, só logam avisos)."""
    status.iniciando("impressora", "Procurando impressora...")
    # Só faz algo no Windows (ver Config/impressoraWindows.py) — acha a
    # Bematech MP-4200 TH nas portas USB e garante que existe uma fila de
    # impressão apontando pra ela, já que o Windows não cria essa fila
    # sozinho mesmo reconhecendo o hardware. Melhor esforço: se não achar
    # impressora nenhuma, ou a configuração falhar por qualquer motivo, só
    # loga um aviso e o app continua normalmente sem impressora configurada.
    if impressoraWindows.garantir_impressora_bematech():
        # A fila acabou de ser criada/corrigida: a varredura que a detecção da
        # rede possa ter feito um instante antes não a enxergou, e o próximo
        # ciclo dela é só daqui a minutos.
        invalidar_cache_impressoras()
        rede.verificarImpressoraLocal()

    # Loga nome/porta/tipo_porta de cada impressora instalada (ver
    # Config/diagnosticar_impressora.py) — mesma info que services/printer/
    # windows.py/redeService.py já usam pra decidir a máquina que imprime na
    # rede, só que aqui aparece sempre, de forma explícita, no console/
    # logs/app.log, sem precisar rodar o diagnóstico à parte pra descobrir por
    # que uma porta caiu como "desconhecido" (ver
    # redeService._detectar_impressora_em_thread).
    impressoras = diagnosticar_impressora.listar_impressoras()

    # listar_impressoras() já loga o detalhe; aqui só interessa se achou
    # alguma, para a tela poder dizer algo útil em vez de "pronto".
    if impressoras:
        status.concluida(
            "impressora", f"{len(impressoras)} impressora(s) encontrada(s)"
        )
    else:
        status.falhou("impressora", "Nenhuma impressora encontrada")


if __name__ == "__main__":
    # A QApplication já existe desde o splash; _app_atualizador é a mesma
    # instância (o atualizador reusa QApplication.instance()). O
    # QGuiApplication só entra se as duas falharem — sem ambiente gráfico, por
    # exemplo, onde o app não vai mesmo abrir, mas quem explica isso é o Qt.
    app = _app_splash or _app_atualizador or QGuiApplication(sys.argv)
    # Nome/organização estáveis — necessário para QStandardPaths resolver
    # sempre o mesmo diretório de cache entre execuções (ver
    # services/rede/fechamentoCache.py); sem isso, o Qt cai num caminho
    # baseado no nome do executável (variável conforme como o app foi
    # iniciado), o que espalharia o cache de fechamento por pastas
    # diferentes a cada vez.
    app.setApplicationName("PizzeriaSystem")
    app.setOrganizationName("PizzeriaSystem")

    # Fontes embarcadas (qml/estilo/fontes/). Precisa vir antes do
    # engine.load() lá embaixo: a partir dele os textos já são medidos, e uma
    # troca de fonte depois disso deixaria a primeira tela desalinhada. Ver
    # Config/fontes.py para por que a Figtree entra por aqui e a Caprasimo
    # não.
    fontes.aplicar(app)

    # A lista de famílias de fonte (comandaImagemService.aquecer_familias) é
    # lida na thread da interface logo depois que a janela abre — ver mais
    # abaixo, antes de a rede subir.

    engine = QQmlApplicationEngine()

    # User-Agent nos pedidos de rede do QML: sem ele o OpenStreetMap bloqueia
    # os blocos do mapa (ver services/redeQml.py). Precisa vir antes de
    # qualquer QML carregar.
    redeQml.instalar(engine)

    # Diretório onde o script está sendo executado
    base_dir = os.path.dirname(os.path.abspath(__file__))
    qml_dir = os.path.join(base_dir, "qml")
    main_qml = os.path.join(qml_dir, "main.qml")
    # Exposto ao QML para montar caminhos absolutos (ex: data/cardapio/*.json)
    # a partir da raiz do projeto, em vez de caminhos relativos "../../../.."
    # que quebram se um arquivo .qml mudar de pasta.
    engine.rootContext().setContextProperty(
        "raizProjeto", QUrl.fromLocalFile(base_dir + os.sep)
    )
    # Mesma ideia, para o que é dado da máquina (hoje o cardápio): é outra
    # pasta quando PIZZARIA_DADOS está definida (ver Config/caminhos.py).
    engine.rootContext().setContextProperty(
        "raizDados", QUrl.fromLocalFile(caminhos.RAIZ_DADOS + os.sep)
    )

    # Ícones (qml/components/Icone.qml) via "image://qtaicon/<nome>" — ver
    # services/iconProvider.py.
    engine.addImageProvider("qtaicon", IconProvider())

    controller = BalcaoController()
    engine.rootContext().setContextProperty("balcaoController", controller)
    entregaController = EntregaController()
    engine.rootContext().setContextProperty("entregaController", entregaController)
    salaoController = SalaoController()
    engine.rootContext().setContextProperty("salaoController", salaoController)
    consultaController = ConsultaController()
    engine.rootContext().setContextProperty("consultaController", consultaController)
    fechamentoController = FechamentoController()
    engine.rootContext().setContextProperty(
        "fechamentoController", fechamentoController
    )
    # Estatísticas diárias gravadas a cada "Fechar Caixa" e a página de
    # Estatística (ver services/estatisticasService.py).
    estatisticasController = EstatisticasController(fechamentoController)
    engine.rootContext().setContextProperty(
        "estatisticasController", estatisticasController
    )
    comandaEstiloController = ComandaEstiloController()
    engine.rootContext().setContextProperty(
        "comandaEstiloController", comandaEstiloController
    )
    # Cadastro de quem pode autorizar edição/exclusão de comanda, e o guarda
    # que confere o código (ver controllers/usuariosController.py). Controller
    # próprio porque Consulta e Fechamento consomem os dois lados disto.
    usuariosController = UsuariosController()
    engine.rootContext().setContextProperty("usuariosController", usuariosController)
    # Cadastro de clientes da Entrega (autofill por telefone), guardado nas
    # próprias máquinas e replicado pela malha — ver services/rede/clientes.py.
    clientesController = ClientesController()
    engine.rootContext().setContextProperty("clientesController", clientesController)
    taxasBairroController = TaxasBairroController()
    engine.rootContext().setContextProperty("taxasBairroController", taxasBairroController)
    reservasController = ReservasController()
    engine.rootContext().setContextProperty("reservasController", reservasController)
    # Tema visual desta máquina (Configurações > Aparência). Precisa existir
    # antes do engine.load(): o Estilo.qml o lê ao nascer.
    temaController = TemaController()
    engine.rootContext().setContextProperty("temaController", temaController)
    # Pedidos começados e não finalizados, listados na faixa do topo de Balcão e
    # Entrega (ver services/rascunhosPedido.py). Controller próprio porque a
    # faixa é uma só, compartilhada pelas duas telas.
    rascunhosController = RascunhosController()
    engine.rootContext().setContextProperty("rascunhosController", rascunhosController)
    # Edição de data/cardapio/*.json pela tela Cardápio — as telas de pedido
    # continuam lendo esses arquivos direto por XMLHttpRequest; o controller
    # só existe porque o QML não grava arquivo.
    cardapioController = CardapioController()
    engine.rootContext().setContextProperty("cardapioController", cardapioController)
    # Índice do cardápio montado numa thread, agora, em vez de na primeira
    # consulta: quem pagava a conta era o primeiro Ctrl+S ou o primeiro clique
    # com o botão direito num item da comanda, e ali ela sai do bolso errado —
    # entre o clique e o primeiro pixel da resposta.
    cardapioController.aquecerIndice()

    # Compartilha pedidos com outras instâncias deste app na mesma rede
    # local (ver architecture/EXPLAIN.md). Os sinais entram pelo
    # consultaController, que é quem sabe gravar/apagar os .txt e avisar a
    # tela de Consulta. A malha só sobe depois da janela (ver abaixo).
    rede.pedidoRecebido.connect(consultaController.aplicarPedidoRemoto)
    rede.pedidoRemovidoRemoto.connect(consultaController.removerPedidoRemoto)
    engine.rootContext().setContextProperty("redeController", rede)
    # Pedidos feitos no site, que o receptor deixa em pedidos_web/ (ver
    # services/pedidosWebService.py).
    engine.rootContext().setContextProperty("pedidosWebController", pedidos_web)
    engine.rootContext().setContextProperty("statusController", status)
    # Sugestões de rua/bairro da Entrega, direto do Photon e do índice de ruas
    # replicado pela malha (ver services/sugestoesEndereco.py).
    engine.rootContext().setContextProperty(
        "sugestoesEnderecoController", sugestoes_endereco
    )
    # Comparação de rotas de entrega da tela Mapa: grafo das ruas baixado do
    # OSM e buscas A* numa thread (ver services/grafoRuas.py).
    rotasController = RotasController()
    engine.rootContext().setContextProperty("rotasController", rotasController)
    # Validação do endereço de entrega por CEP (Photon → Nominatim → ViaCEP) e
    # zona de entrega pelo grafo de ruas (ver services/validacaoEndereco.py).
    validacaoEnderecoController = ValidacaoEnderecoController()
    engine.rootContext().setContextProperty(
        "validacaoEnderecoController", validacaoEnderecoController
    )

    engine.addImportPath(qml_dir)

    _splash.mensagem("Abrindo a tela inicial...")
    engine.load(main_qml)

    if not engine.rootObjects():
        _splash.encerrar()
        sys.exit(-1)

    # A janela principal já está montada: a tela de carregamento sai de cena
    # passando a vez para ela, sem piscar um vazio no meio.
    _splash.encerrar(engine.rootObjects()[0])

    # --- Daqui pra baixo, a janela JÁ está de pé ---
    #
    # A atualização é a única coisa que roda antes da interface (ver o topo do
    # arquivo). O que sobrou aqui não é necessário para desenhar a tela e só
    # custa tempo de rede: subir a malha local levava ~1,7s antes do primeiro
    # frame. Agora roda com o usuário já vendo a tela, anunciando o progresso
    # no canto (services/statusInicializacaoService.py).
    #
    # QTimer.singleShot(0, ...) em vez de chamar direto: devolve o controle ao
    # loop de eventos primeiro, para o primeiro frame ser desenhado antes de
    # qualquer uma dessas tarefas começar.
    QTimer.singleShot(0, _mostrar_resultado_da_atualizacao)
    # Antes da rede, de propósito: a detecção de impressora (thread da rede) lê a
    # lista de fontes que isto guarda, e as duas tarefas rodam em ordem na
    # thread da interface. Fora do caminho até o primeiro frame: são ~0,15s de
    # QFontDatabase + qtawesome que a janela não precisa para aparecer.
    QTimer.singleShot(0, comandaImagemService.aquecer_familias)
    QTimer.singleShot(0, _iniciar_rede)
    # Sem Config/receptor.json isto não faz nada.
    QTimer.singleShot(0, lambda: pedidos_web.iniciar(reservasController))
    app.aboutToQuit.connect(pedidos_web.encerrar)
    # Sem localização da pizzaria conhecida, a máquina que a define a detecta
    # pela internet — uma chamada só, e nunca por cima de uma já definida.
    QTimer.singleShot(0, sugestoes_endereco.garantirLocalizacao)
    # Índice de ruas da cidade: baixado/completado numa thread (ver
    # SugestoesEnderecoService.garantirIndice). Com a localização ainda por
    # detectar, ele sai sozinho quando ela chegar (localizacaoServidorMudou).
    # A leitura do índice do disco vai para uma thread, e é ela que chama
    # garantirIndice quando termina.
    QTimer.singleShot(0, sugestoes_endereco.aquecerIndice)
    app.aboutToQuit.connect(sugestoes_endereco.encerrar)
    app.aboutToQuit.connect(rotasController.encerrar)
    app.aboutToQuit.connect(validacaoEnderecoController.encerrar)
    app.aboutToQuit.connect(estatisticasController.encerrar)

    # Em thread porque é I/O bloqueante puro (PowerShell/CUPS) e não toca
    # objeto Qt nenhum.
    threading.Thread(target=_tarefas_de_fundo, daemon=True).start()
    # O ppgs_server da versão anterior sobrevivia ao fechamento do app: na
    # máquina que o hospedava ele continuaria de pé depois da atualização.
    threading.Thread(target=limpezaServidorAntigo.executar, daemon=True).start()

    sys.exit(app.exec())

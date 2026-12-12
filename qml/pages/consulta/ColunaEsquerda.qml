import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import estilo 1.0
import "../../components"

// Coluna esquerda de Consulta.qml: contador de comandas, barra de busca (com
// o aviso do alcance dela), botão de alternância do modo de edição rápida e a
// lista de comandas — hoje exibida direto, dias anteriores aninhados numa
// caixinha por dia (fechada por padrão, mesmo padrão de "Mapeamento por
// origem" em Fechamento.qml).
Column {
    id: colunaEsquerda

    // Referência à página Consulta.qml (estado/funções compartilhadas) e ao
    // popup de exclusão, único e compartilhado por todos os itens.
    property var pagina
    property var popupExclusao
    property alias model: listaHoje.model
    // Total exibido (hoje + todos os dias anteriores agrupados), não só o
    // que está com a caixinha aberta — usado por PainelDetalhe.qml pra
    // decidir a mensagem de "nenhuma comanda encontrada".
    //
    // Soma "quantidade", e não "comandas.length": o dia que ainda não foi
    // aberto não tem lista nenhuma em memória (ver Consulta.qml,
    // janelaCargaDias), só a contagem que veio do nome dos arquivos. Contar
    // pelo array daria zero para todos eles, e o contador do topo passaria a
    // dizer que a pizzaria tem meia dúzia de comandas no acervo inteiro.
    readonly property int totalComandas: {
        var total = listaHoje.count;
        var grupos = colunaEsquerda.pagina ? colunaEsquerda.pagina.gruposAnteriores : [];
        for (var i = 0; i < grupos.length; i++)
            total += grupos[i].quantidade;
        return total;
    }
    // Exposto para Consulta.qml poder focar a busca e já entrar com o
    // caractere digitado, sem precisar clicar antes no campo (ver
    // Consulta.qml Keys.onPressed).
    property alias campoBusca: campoBusca

    // Estado local: só a própria lista precisa saber se os botões rápidos
    // de editar/apagar estão visíveis.
    // Instâncias compartilhadas por todas as linhas, passadas para cada
    // delegate — uma por comanda do dia seria um popup por linha da lista.
    property var popupCopias

    // Menu do botão direito, um só para as linhas de hoje e as dos dias
    // anteriores (ver MenuComanda.qml sobre por que não um por linha).
    //
    // O id NÃO pode se chamar "menuComanda": é o nome da propriedade do
    // delegate, e dentro dele "menuComanda: menuComanda" resolveria para a
    // própria propriedade (undefined), não para este menu.
    MenuComanda {
        id: menuComandaUnico

        pagina: colunaEsquerda.pagina
        popupExclusao: colunaEsquerda.popupExclusao
        popupCopias: colunaEsquerda.popupCopias
    }

    spacing: Estilo.global.spacing.md

    Text {
        text: "Comandas (" + colunaEsquerda.totalComandas + ")"
        font.pixelSize: Estilo.global.fontSize.lg
        font.bold: true
        color: Estilo.global.textSecondary
    }

    // --- BARRA DE PESQUISA + BOTÃO DE MODO DE EDIÇÃO ---
    Row {
        id: linhaBusca

        width: parent.width
        height: 42
        spacing: Estilo.global.spacing.sm

        Search {
            id: campoBusca

            // A linha inteira: o botão "Editar" que dividia espaço aqui saiu
            // junto com o modo de edição — as ações de cada comanda ficam no
            // menu do botão direito (ver ItemComandaDelegate.qml).
            width: parent.width
            corDestaque: Estilo.screen.consulta.accent
            // O alcance entra no próprio placeholder, e não só no aviso
            // abaixo: é o texto que está sob os olhos de quem vai digitar.
            // Curto porque o campo é estreito — quais campos a busca olha é o
            // aviso logo abaixo que diz, e ali cabe.
            placeholderText: "Pesquisar nos últimos " + (colunaEsquerda.pagina ? colunaEsquerda.pagina.janelaBuscaDias : 7) + " dias..."
            // Só reordena/exibe depois que o usuário para de digitar (ver
            // debounceBusca abaixo) — reprocessar a lista inteira a cada
            // tecla é o que travava em CPUs fracas conforme a lista de
            // comandas cresce.
            onTextChanged: {
                colunaEsquerda.pagina.buscaAtual = text;
                debounceBusca.restart();
            }
            // Enter age na hora (não espera o debounce): já reordena, se
            // ainda não reordenou, e seleciona a comanda mais próxima (topo
            // da lista, ver Consulta.qml aplicarFiltro) — não existe
            // "resultado único" aqui porque a busca reordena em vez de
            // esconder comandas.
            onAccepted: {
                debounceBusca.stop();
                colunaEsquerda.pagina.aplicarFiltro();
                if (colunaEsquerda.pagina.buscaAtual.trim() !== "" && listaHoje.count > 0) {
                    colunaEsquerda.pagina.selecionarComanda(listaHoje.model.get(0));
                    campoBusca.text = "";
                }
            }
        }

        // Debounce: espera uma pequena pausa na digitação antes de reordenar
        // a lista, em vez de fazer isso a cada tecla. 200ms é imperceptível
        // para quem digita.
        //
        // A busca em si ficou barata (busca binária sobre índice pronto, ver
        // BuscaComandas.js), mas o que vem DEPOIS dela não: reordenar a lista
        // significa esvaziar o ListModel e apender tudo de novo, e cada
        // append cria um ItemComandaDelegate — a ListView de "hoje" tem a
        // altura amarrada ao contentHeight e por isso não recicla delegate
        // nenhum (ver _preencherModelo em Consulta.qml). É esse custo, e não
        // mais o da pesquisa, que o debounce evita pagar por letra.
        Timer {
            id: debounceBusca

            interval: 200
            repeat: false
            onTriggered: colunaEsquerda.pagina.aplicarFiltro()
        }

    }

    // --- ALCANCE DA BUSCA ---
    // A pesquisa não varre o arquivo inteiro: ela só enxerga as comandas dos
    // últimos janelaBuscaDias dias (ver Consulta.qml, que explica por quê —
    // é o que mantém o custo de pesquisar preso ao movimento de uma semana
    // em vez de crescer junto com o acervo).
    //
    // Este aviso fica sempre visível, não só durante uma pesquisa: um limite
    // que só aparece depois que a pessoa já procurou e não achou é um limite
    // que ela descobre concluindo que a comanda sumiu. E traz a data por
    // extenso porque "últimos 7 dias" ainda deixa a pessoa contando nos dedos
    // na frente do cliente esperando.
    Row {
        id: avisoJanela

        width: parent.width
        spacing: Estilo.global.spacing.xs

        Icone {
            nome: "fa6s.circle-info"
            cor: Estilo.global.textMuted
            tamanho: 12
            y: 2
        }

        Text {
            width: avisoJanela.width - 12 - avisoJanela.spacing
            text: {
                var pagina = colunaEsquerda.pagina;
                if (!pagina)
                    return "";
                return "Busca por cliente, código ou conteúdo, de " + pagina.diaLimiteBusca
                    + " para cá. Comandas mais antigas continuam na lista, agrupadas por dia.";
            }
            font.pixelSize: Estilo.global.fontSize.sm
            color: Estilo.global.textMuted
            wrapMode: Text.WordWrap
        }
    }

    // --- FILTRO POR STATUS ---
    // Aberta = ainda sem baixa, fora do caixa do dia; fechada = já conferida
    // e contando no fechamento (ver services/rede/baixaComandas.py). Junto com
    // a janela de busca avisada acima, é o que esconde comanda nesta tela —
    // dentro da janela a busca ao lado só reordena.
    Row {
        id: linhaFiltroStatus

        spacing: Estilo.global.spacing.xs

        Repeater {
            model: [
                { "rotulo": "Todas", "valor": "todas" },
                { "rotulo": "Abertas", "valor": "abertas" },
                { "rotulo": "Fechadas", "valor": "fechadas" }
            ]

            delegate: Button {
                id: botaoFiltro

                required property var modelData

                readonly property bool ativo: colunaEsquerda.pagina.filtroStatus === modelData.valor

                height: 28
                padding: Estilo.global.padding.lg
                onClicked: {
                    colunaEsquerda.pagina.filtroStatus = modelData.valor;
                    colunaEsquerda.pagina.aplicarFiltro();
                }

                contentItem: Text {
                    text: botaoFiltro.modelData.rotulo
                    font.pixelSize: Estilo.global.fontSize.sm
                    font.family: Estilo.global.fontFamily.title
                    font.bold: botaoFiltro.ativo
                    color: botaoFiltro.ativo ? Estilo.global.textOnAccent : Estilo.global.textSecondary
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }

                background: Rectangle {
                    radius: Estilo.global.radius.pill
                    color: botaoFiltro.ativo
                        ? (botaoFiltro.down ? Estilo.screen.consulta.pressed : Estilo.screen.consulta.base)
                        : (botaoFiltro.hovered ? Estilo.screen.consulta.soft : "transparent")
                    border.color: botaoFiltro.ativo ? Estilo.screen.consulta.pressed : Estilo.global.border
                    border.width: Estilo.global.borderWidth.hairline
                }
            }
        }
    }

    // --- FILTRO POR USUÁRIO ---
    // Quem lançou o pedido (a linha "Usuário:" do cupom). Fica junto do filtro
    // de status porque faz a mesma coisa que ele: ESCONDE comanda, ao
    // contrário da busca acima, que só reordena.
    //
    // Escondido quando não há usuário nenhum nas comandas carregadas — numa
    // pizzaria que ainda não usa o cadastro de usuários, um seletor com uma
    // opção só seria só um controle a mais pra ignorar.
    FiltroUsuario {
        id: filtroUsuario

        // Nomeado pelo mesmo motivo dos popups das telas: alcançável de fora
        // para inspeção e teste.
        objectName: "filtroUsuarioConsulta"
        width: parent.width
        visible: colunaEsquerda.pagina && colunaEsquerda.pagina.usuariosConhecidos.length > 0
        height: visible ? implicitHeight : 0
        alturaCampo: 30
        corDestaque: Estilo.screen.consulta.base
        usuarios: colunaEsquerda.pagina ? colunaEsquerda.pagina.usuariosConhecidos : []
        usuarioSelecionado: colunaEsquerda.pagina ? colunaEsquerda.pagina.filtroUsuario : ""
        onSelecionou: function (usuario) {
            if (!colunaEsquerda.pagina || colunaEsquerda.pagina.filtroUsuario === usuario)
                return;

            colunaEsquerda.pagina.filtroUsuario = usuario;
            colunaEsquerda.pagina.aplicarFiltro();
        }
    }

    // O que o filtro NÃO alcança sozinho, dito na hora em que ele é ligado —
    // mesmo espírito do aviso da janela de busca acima.
    //
    // Um dia antigo ainda fechado é contado pelo NOME dos arquivos, sem abrir
    // nenhum, e o nome não diz quem lançou (é o que faz abrir a Consulta
    // custar dois dias de leitura em vez do acervo inteiro, ver
    // Consulta.qml). Então a contagem dele é a do dia todo até alguém abrir a
    // caixinha — e aí ela se corrige sozinha.
    Row {
        id: avisoFiltroUsuario

        width: parent.width
        visible: filtroUsuario.visible && colunaEsquerda.pagina && colunaEsquerda.pagina.filtroUsuario !== ""
        height: visible ? implicitHeight : 0
        spacing: Estilo.global.spacing.xs

        Icone {
            nome: "fa6s.circle-info"
            cor: Estilo.global.textMuted
            tamanho: 12
            y: 2
        }

        Text {
            width: avisoFiltroUsuario.width - 12 - avisoFiltroUsuario.spacing
            text: "Dias anteriores ainda fechados contam o total do dia; abra um para ver só as comandas de "
                + (colunaEsquerda.pagina ? colunaEsquerda.pagina.filtroUsuario : "") + "."
            font.pixelSize: Estilo.global.fontSize.sm
            color: Estilo.global.textMuted
            wrapMode: Text.WordWrap
        }
    }

    // Única área de rolagem da coluna — hoje e os dias anteriores rolam
    // juntos, num scroll só (mesmo raciocínio do Flickable de "Mapeamento
    // por origem" em Fechamento.qml). As duas ListView internas abaixo não
    // rolam sozinhas (interactive: false, altura = contentHeight): elas só
    // existem pra reaproveitar ItemComandaDelegate.qml sem alterá-lo (ele
    // depende de "ListView.view" pra própria largura).
    Flickable {
        id: flickableComandas

        width: parent.width
        // O aviso da janela de busca entrou na conta junto com o espaçamento
        // que ele traz: sem isso a lista passaria da borda inferior da coluna,
        // e o que se perde no corte é o fim dos dias mais antigos.
        //
        // O filtro de usuário entra pela altura, e não por um número fixo: ele
        // some quando nenhuma comanda tem usuário, e aí não gasta espaço nenhum
        // (nem o espaçamento — Column ignora filho invisível).
        height: parent.height - 30 - campoBusca.height - avisoJanela.height - linhaFiltroStatus.height
            - (filtroUsuario.visible ? filtroUsuario.height + colunaEsquerda.spacing : 0)
            - (avisoFiltroUsuario.visible ? avisoFiltroUsuario.height + colunaEsquerda.spacing : 0)
            - 3 * colunaEsquerda.spacing
        clip: true
        contentWidth: width
        contentHeight: colunaListas.implicitHeight
        boundsBehavior: Flickable.StopAtBounds

        ScrollBar.vertical: ScrollBar {
            policy: ScrollBar.AsNeeded
        }

        ColumnLayout {
            id: colunaListas

            width: flickableComandas.width
            spacing: Estilo.global.spacing.lg

            // --- CARREGANDO ---
            // A tela abre antes das comandas (ver Consulta.qml
            // carregarComandas), e elas entram na lista aos poucos. Sem esta
            // caixa, esse intervalo seria indistinguível de "não tem comanda
            // nenhuma aqui" — que é a leitura mais alarmante possível numa
            // tela de consulta de vendas.
            Rectangle {
                id: caixaCarregando

                readonly property bool ativa: colunaEsquerda.pagina ? colunaEsquerda.pagina.carregando : false

                Layout.fillWidth: true
                visible: ativa
                implicitHeight: linhaCarregando.implicitHeight + 24
                radius: Estilo.global.radius.sm
                color: Estilo.global.surface
                border.color: Estilo.global.borderCard
                border.width: Estilo.global.borderWidth.hairline

                Row {
                    id: linhaCarregando

                    anchors.centerIn: parent
                    spacing: Estilo.global.spacing.md

                    BusyIndicator {
                        width: 20
                        height: 20
                        running: caixaCarregando.ativa
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    Text {
                        text: "Carregando comandas..."
                        font.pixelSize: Estilo.global.fontSize.lg
                        color: Estilo.global.textSecondary
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
            }

            // --- HOJE (direto, sem caixinha) ---
            ListView {
                id: listaHoje

                Layout.fillWidth: true
                Layout.preferredHeight: contentHeight
                interactive: false
                spacing: Estilo.global.spacing.sm

                ScrollBar.vertical: ScrollBar {
                    policy: ScrollBar.AsNeeded
                }

                delegate: ItemComandaDelegate {
                    pagina: colunaEsquerda.pagina
                    popupExclusao: colunaEsquerda.popupExclusao
                    popupCopias: colunaEsquerda.popupCopias
                    menuComanda: menuComandaUnico
                }
            }

            // --- DIAS ANTERIORES (agrupados, uma caixinha fechada por dia) ---
            Repeater {
                model: colunaEsquerda.pagina ? colunaEsquerda.pagina.gruposAnteriores : []

                delegate: ColumnLayout {
                    id: blocoDia

                    required property var modelData
                    // Fechado por padrão — só abre no clique do box (ver
                    // areaCabecalhoDia), mesmo padrão de "Mapeamento por
                    // origem" em Fechamento.qml.
                    property bool expandido: false

                    Layout.fillWidth: true
                    spacing: Estilo.global.spacing.xs

                    // Precisa ser um ListModel (não o array direto) pra
                    // ItemComandaDelegate.qml continuar acessando os campos
                    // via "model.xxx" do mesmo jeito que já faz na lista de
                    // hoje.
                    ListModel {
                        id: modeloDia
                    }

                    // Já preenchido? Um bool próprio, e não "modeloDia.count > 0": um dia
                    // pode legitimamente não ter nenhuma comanda a mostrar, e pela
                    // contagem ele seria relido do disco a cada abrir e fechar.
                    property bool preenchido: false

                    // Preenchido só quando a caixinha é aberta pela primeira
                    // vez, e não na criação do delegate: fechada, ela mostra
                    // apenas o dia e a contagem (que saem do próprio
                    // modelData), então montar o modelo antes disso era jogar
                    // no carregamento da página o custo de todas as comandas
                    // de todos os dias anteriores — a maioria das quais
                    // ninguém vai abrir.
                    //
                    // Para os dias fora da janela de carga ("carregado: false")
                    // a economia não é só de delegates: as comandas deles nem
                    // foram lidas do disco ainda, e é ESTE clique que as lê
                    // (ver Consulta.qml, carregarDia). É o que faz abrir a
                    // Consulta custar dois dias de leitura em vez do acervo
                    // inteiro.
                    function _garantirPreenchido() {
                        if (blocoDia.preenchido)
                            return;
                        blocoDia.preenchido = true;

                        var comandas = blocoDia.modelData.carregado
                            ? blocoDia.modelData.comandas
                            : (colunaEsquerda.pagina ? colunaEsquerda.pagina.carregarDia(blocoDia.modelData.chave) : []);
                        for (var i = 0; i < comandas.length; i++)
                            modeloDia.append(comandas[i]);
                    }

                    onExpandidoChanged: {
                        if (blocoDia.expandido)
                            blocoDia._garantirPreenchido();
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: linhaCabecalhoDia.implicitHeight + 16
                        radius: Estilo.global.radius.sm
                        color: Estilo.global.surface
                        border.color: Estilo.global.borderCard
                        border.width: Estilo.global.borderWidth.hairline

                        MouseArea {
                            id: areaCabecalhoDia

                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: blocoDia.expandido = !blocoDia.expandido
                        }

                        RowLayout {
                            id: linhaCabecalhoDia

                            anchors.fill: parent
                            anchors.margins: 8
                            spacing: Estilo.global.spacing.sm

                            Icone {
                                nome: "fa6s.calendar-day"
                                cor: Estilo.global.textSecondary
                                tamanho: 14
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            Text {
                                text: blocoDia.modelData.dia
                                font.bold: true
                                font.pixelSize: Estilo.global.fontSize.lg
                                color: Estilo.global.text
                            }

                            Item { Layout.fillWidth: true }

                            Text {
                                // Depois de aberta, a contagem vem da lista de
                                // verdade; antes, da estimativa que veio com o
                                // dia. As duas só divergem com o filtro de
                                // usuário ligado: a estimativa dos dias não
                                // carregados sai do NOME dos arquivos (ver
                                // Consulta.qml _quantidadeNoFiltro), e o nome
                                // não diz quem lançou. Trocar pela contagem
                                // real no momento em que ela existe é o que
                                // impede a caixinha de continuar prometendo
                                // comandas que ela não vai mostrar.
                                readonly property int _contagem: blocoDia.preenchido ? modeloDia.count : blocoDia.modelData.quantidade

                                text: _contagem + (_contagem === 1 ? " comanda" : " comandas")
                                font.pixelSize: Estilo.global.fontSize.sm
                                color: Estilo.global.textSecondary
                            }

                            Icone {
                                nome: blocoDia.expandido ? "fa6s.chevron-up" : "fa6s.chevron-down"
                                cor: Estilo.global.textSecondary
                                tamanho: 12
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }
                    }

                    ListView {
                        Layout.fillWidth: true
                        Layout.leftMargin: 18
                        Layout.preferredHeight: contentHeight
                        visible: blocoDia.expandido
                        interactive: false
                        spacing: Estilo.global.spacing.sm
                        model: modeloDia

                        ScrollBar.vertical: ScrollBar {
                            policy: ScrollBar.AsNeeded
                        }

                        delegate: ItemComandaDelegate {
                            pagina: colunaEsquerda.pagina
                            popupExclusao: colunaEsquerda.popupExclusao
                            popupCopias: colunaEsquerda.popupCopias
                            menuComanda: menuComandaUnico
                        }
                    }
                }
            }
        }
    }
}

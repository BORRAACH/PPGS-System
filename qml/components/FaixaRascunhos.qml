import QtQuick
import QtQuick.Controls
import estilo 1.0

// Faixa de "pedidos em andamento" no topo de Balcão e Entrega: os pedidos que
// começaram a ser tirados e ainda não foram impressos nem lançados (ver
// services/rascunhosPedido.py).
//
// Decalque da faixa de mesas abertas de pages/salao/Salao.qml, e de propósito:
// quem já sabe usar uma sabe usar a outra. Componente compartilhado, como
// SpinnerCopias.qml e ComboBoxPagamento.qml — as duas telas mostram a MESMA
// faixa, com todos os rascunhos dos dois tipos.
//
// POR QUE COMPARTILHADA, e não uma por tela: o atendente que está no Balcão
// precisa ver que há um pedido de entrega pela metade esperando. Uma faixa por
// tela esconderia metade do trabalho pendente atrás de um clique na barra
// lateral, que é justamente onde ele se perderia.
//
// Não sabe salvar nem navegar: avisa por sinal e quem a hospeda decide. É o
// mesmo desenho do callback de PopupAutorizacao — quem tem o formulário na mão
// é a tela, não a faixa.
//
// O card "Novo pedido" à esquerda começa outro pedido da MESMA modalidade sem
// largar o atual: a tela grava o rascunho de agora (ele continua na faixa) e
// devolve o formulário em branco. É o que permite tirar dois pedidos de
// entrega, por exemplo, ao mesmo tempo.
Item {
    id: faixa

    // Nomeada pelo mesmo motivo dos popups das outras telas: deixa a faixa
    // alcançável de fora para inspeção e teste.
    objectName: "faixaRascunhos"

    // "Balcão" ou "Entrega" — o tipo da tela que hospeda esta faixa. Serve
    // para o clique saber se retoma aqui mesmo ou troca de tela.
    property string tipoAtual: ""
    // Id do rascunho que está aberto no formulário agora, para destacá-lo.
    property string rascunhoAtualId: ""

    property var rascunhos: []

    // Retomar um rascunho. `tipo` vem junto porque a tela precisa saber se
    // basta repovoar o formulário ou se tem de navegar para a outra.
    signal retomar(string id, string tipo)

    // Um rascunho foi descartado pelo × do card. Só a tela sabe se era o que
    // está aberto no formulário, e só ela tem como esvaziá-lo — a faixa não
    // alcança os campos (mesmo desenho de `retomar`).
    signal descartado(string id)

    // O card "Novo pedido" foi clicado. A tela grava o pedido aberto e esvazia
    // o formulário (mesmo desenho de `retomar`: a faixa não alcança os campos).
    signal novoPedido()

    function recarregar() {
        faixa.rascunhos = rascunhosController.listarRascunhos();
    }

    // Descartar um rascunho pelo × do card.
    //
    // MORA AQUI, e não no onClicked do botão, por uma razão que não é de
    // organização: apagar recarrega a faixa (RascunhosController avisa que o
    // conjunto mudou), recarregar troca `rascunhos`, e trocar o modelo destrói
    // o delegate na hora — junto com o CONTEXTO em que o handler do botão
    // estaria rodando. O resto do handler morre ali, com "ReferenceError: faixa
    // is not defined", e o passo seguinte (avisar a tela) nunca acontece: o
    // card sumia e o formulário continuava preenchido, editando um rascunho
    // que já não existe. Esta função roda no contexto da FAIXA, que sobrevive
    // à troca do modelo, então a sequência inteira chega ao fim.
    //
    // A tela é avisada ANTES de apagar: se este era o rascunho aberto, ela
    // precisa esvaziar o formulário e soltar o id. Sem isso o autosave o
    // gravava de volta três segundos depois, com o mesmo id — o card sumia e
    // reaparecia sozinho.
    function descartar(idRascunho) {
        faixa.descartado(idRascunho);
        rascunhosController.excluirRascunho(idRascunho);
        faixa.recarregar();
    }

    // Ícone por tipo, os mesmos que a tela Início usa nos cartões de Balcão e
    // Entrega — é por eles que se reconhece o tipo sem ler.
    function _icone(tipo) {
        return tipo === "Entrega" ? "fa6s.motorcycle" : "fa6s.bag-shopping";
    }

    function _cor(tipo) {
        return tipo === "Entrega" ? Estilo.screen.entrega.accent : Estilo.screen.balcao.accent;
    }

    implicitHeight: Responsivo.baixa ? 88 : 110

    Component.onCompleted: faixa.recarregar()

    // Podado por idade em outra abertura, ou apagado por outra tela — a faixa
    // acompanha em vez de mostrar um card que já não abre.
    Connections {
        target: rascunhosController

        function onRascunhosAtualizados() {
            faixa.recarregar();
        }
    }

    Rectangle {
        anchors.fill: parent
        radius: Estilo.global.radius.md
        color: Estilo.global.surface
        border.color: Estilo.global.borderCard
        border.width: Estilo.global.borderWidth.hairline

        Text {
            anchors.centerIn: parent
            anchors.horizontalCenterOffset: cardNovo.width / 2
            visible: faixa.rascunhos.length === 0
            text: "Nenhum pedido em andamento."
            font.italic: true
            color: Estilo.global.textSecondary
        }

        Rectangle {
            id: cardNovo

            anchors.left: parent.left
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            anchors.margins: 8
            width: Responsivo.compacto ? 96 : 120
            radius: Estilo.global.radius.md
            color: areaNovo.containsMouse ? Estilo.global.surfaceHover : Estilo.global.background
            border.color: faixa._cor(faixa.tipoAtual)
            border.width: 1

            MouseArea {
                id: areaNovo

                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: faixa.novoPedido()
            }

            Column {
                anchors.centerIn: parent
                spacing: 4

                Icone {
                    nome: "fa6s.plus"
                    cor: faixa._cor(faixa.tipoAtual)
                    tamanho: Estilo.global.fontSize.lg
                    anchors.horizontalCenter: parent.horizontalCenter
                }

                Text {
                    text: "Novo pedido"
                    font.pixelSize: Estilo.global.fontSize.sm
                    font.family: Estilo.global.fontFamily.title
                    color: faixa._cor(faixa.tipoAtual)
                    anchors.horizontalCenter: parent.horizontalCenter
                }
            }
        }

        ListView {
            id: listaRascunhos

            anchors.left: cardNovo.right
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            anchors.margins: 8
            orientation: ListView.Horizontal
            spacing: Estilo.global.spacing.md
            clip: true
            model: faixa.rascunhos

            delegate: Rectangle {
                id: cardRascunho

                required property var modelData

                readonly property bool ehAtual: cardRascunho.modelData.id === faixa.rascunhoAtualId

                width: Responsivo.compacto ? 140 : 170
                height: ListView.view.height
                radius: Estilo.global.radius.md
                color: cardRascunho.ehAtual
                    ? Estilo.global.surfaceHover
                    : (areaCard.containsMouse ? Estilo.global.surfaceHover : Estilo.global.background)
                border.color: cardRascunho.ehAtual
                    ? faixa._cor(cardRascunho.modelData.tipo)
                    : Estilo.global.borderCard
                border.width: cardRascunho.ehAtual ? 2 : 1

                MouseArea {
                    id: areaCard

                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: faixa.retomar(cardRascunho.modelData.id, cardRascunho.modelData.tipo)
                }

                Column {
                    anchors.centerIn: parent
                    spacing: 2
                    width: parent.width - 16

                    Row {
                        spacing: Estilo.global.spacing.xs
                        anchors.horizontalCenter: parent.horizontalCenter

                        Icone {
                            nome: faixa._icone(cardRascunho.modelData.tipo)
                            cor: faixa._cor(cardRascunho.modelData.tipo)
                            tamanho: Estilo.global.fontSize.md
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        Text {
                            text: cardRascunho.modelData.tipo
                            font.pixelSize: Estilo.global.fontSize.sm
                            font.family: Estilo.global.fontFamily.title
                            color: faixa._cor(cardRascunho.modelData.tipo)
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    Text {
                        textFormat: Text.PlainText
                        text: cardRascunho.modelData.cliente && cardRascunho.modelData.cliente.trim() !== ""
                            ? cardRascunho.modelData.cliente
                            : "Sem nome"
                        font.pixelSize: Estilo.global.fontSize.md
                        color: Estilo.global.text
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        elide: Text.ElideRight
                    }

                    Text {
                        text: cardRascunho.modelData.quantidadeItens
                            + (cardRascunho.modelData.quantidadeItens === 1 ? " item" : " itens")
                        font.pixelSize: Estilo.global.fontSize.xs
                        color: Estilo.global.textSecondary
                        anchors.horizontalCenter: parent.horizontalCenter
                    }

                    Text {
                        text: "R$ " + cardRascunho.modelData.valorTotal.toFixed(2).replace(".", ",")
                        font.pixelSize: Estilo.global.fontSize.md
                        font.bold: true
                        color: Estilo.global.text
                        anchors.horizontalCenter: parent.horizontalCenter
                    }
                }

                // Descartar. Fica por cima de areaCard (declarada antes,
                // então perde a disputa de z-order), senão o clique aqui
                // também abriria o rascunho no formulário — mesma solução
                // do botão de excluir mesa aberta no Salão.
                Button {
                    id: btnDescartar

                    anchors.top: parent.top
                    anchors.right: parent.right
                    anchors.margins: 4
                    width: 22
                    height: 22
                    padding: 0
                    // Uma chamada só, e nada depois dela: o que este clique
                    // dispara destrói este delegate no meio do caminho (ver
                    // faixa.descartar).
                    onClicked: faixa.descartar(cardRascunho.modelData.id)

                    contentItem: Icone {
                        nome: "fa6s.xmark"
                        cor: Estilo.action.danger.base
                        tamanho: 11
                        anchors.centerIn: parent
                    }

                    background: Rectangle {
                        radius: Estilo.global.radius.pill
                        color: btnDescartar.hovered ? Estilo.status.error.background : "transparent"
                    }
                }
            }
        }
    }
}

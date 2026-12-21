import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import estilo 1.0
import "../../components"
import "../../components/DestinoPedido.js" as Destino

// Pedidos feitos no site (ver services/pedidosWebService.py). "Revisar" abre a
// Entrega ou o Balcão já preenchidos, e o resto (conferir, imprimir, propagar
// pela malha) é o fluxo de sempre. O pedido só sai daqui quando vira comanda. As
// reservas de mesa têm tela própria (ver ../reservas/Reservas.qml).
//
// Todo texto que vem do cliente usa Text.PlainText: sem isso o Text interpreta
// HTML, e um <img> no nome faria o programa acessar a internet. O serviço já
// tira "<" e ">"; esta é a segunda barreira.
Page {
    id: telaPedidosWeb

    objectName: "telaPedidosWeb"

    property var pedidos: []
    property var recusados: []
    property string problema: ""

    function recarregar() {
        telaPedidosWeb.pedidos = pedidosWebController.listar();
        telaPedidosWeb.recusados = pedidosWebController.listarRecusados();
        telaPedidosWeb.problema = pedidosWebController.problema();
    }

    // O pedido viaja como rascunho (ver services/rascunhosPedido.py), o mesmo
    // caminho da faixa de rascunhos e da troca de modalidade.
    function revisar(codigo) {
        var r = pedidosWebController.revisar(codigo);
        if (!r || !r.rascunhoId) {
            filaNotificacoes.notificar("Não foi possível abrir o pedido #" + codigo + ". Tente de novo.", false);
            recarregar();
            return;
        }

        telaPedidosWeb.StackView.view.push(raizProjeto + Destino.paginaDoTipo(r.tipo), {
            "rascunhoIdInicial": r.rascunhoId
        });
    }

    Component.onCompleted: recarregar()
    // Ao voltar de um formulário, o pedido pode ter passado a "em revisão".
    StackView.onActivated: recarregar()

    Connections {
        target: pedidosWebController

        function onPedidosMudaram() {
            telaPedidosWeb.recarregar();
        }
    }

    FilaNotificacoes {
        id: filaNotificacoes
    }

    background: Rectangle {
        color: Estilo.global.background
        radius: Estilo.global.radius.xl
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: Estilo.global.spacing.xl

        RowLayout {
            Layout.fillWidth: true

            Text {
                Layout.fillWidth: true
                text: "Pedidos do site"
                font.pixelSize: Estilo.global.fontSize.title
                font.family: Estilo.global.fontFamily.title
                color: Estilo.global.text
            }

            Botao {
                visible: pedidosWebController.configurado()
                text: "Loja no site"
                nomeIcone: "fa6s.store"
                variante: "secundario"
                onClicked: telaPedidosWeb.StackView.view.push(raizProjeto + "qml/pages/pedidosweb/LojaSite.qml")
            }
        }

        Text {
            Layout.fillWidth: true
            visible: !pedidosWebController.configurado()
            wrapMode: Text.WordWrap
            font.pixelSize: Estilo.global.fontSize.sm
            color: Estilo.global.textSecondary
            text: "Os pedidos do site chegam em outra máquina: a que tem o receptor. As reservas aparecem em todas, na tela Reservas."
        }

        Rectangle {
            Layout.fillWidth: true
            visible: telaPedidosWeb.problema !== ""
            implicitHeight: textoErro.implicitHeight + 16
            radius: Estilo.global.radius.md
            color: Estilo.status.error.background
            border.color: Estilo.status.error.border

            Text {
                id: textoErro

                anchors.fill: parent
                anchors.margins: 8
                wrapMode: Text.WordWrap
                font.pixelSize: Estilo.global.fontSize.sm
                color: Estilo.status.error.content
                text: telaPedidosWeb.problema
            }
        }

        Text {
            visible: pedidosWebController.configurado() && telaPedidosWeb.pedidos.length === 0 && telaPedidosWeb.recusados.length === 0
            font.pixelSize: Estilo.global.fontSize.lg
            color: Estilo.global.textSecondary
            text: "Nenhum pedido do site esperando."
        }

        // Chegaram sem a forma de um pedido. Ficam à vista com o contato, porque
        // pode haver um cliente de verdade esperando do outro lado.
        Repeater {
            model: telaPedidosWeb.recusados

            delegate: Rectangle {
                required property var modelData

                Layout.fillWidth: true
                implicitHeight: linhaRecusado.implicitHeight + 16
                radius: Estilo.global.radius.md
                color: Estilo.status.error.background
                border.color: Estilo.status.error.border

                RowLayout {
                    id: linhaRecusado

                    anchors.fill: parent
                    anchors.margins: 8
                    spacing: Estilo.global.spacing.xl

                    Text {
                        Layout.fillWidth: true
                        textFormat: Text.PlainText
                        wrapMode: Text.WordWrap
                        font.pixelSize: Estilo.global.fontSize.sm
                        color: Estilo.status.error.content
                        text: {
                            var contato = [modelData.cliente, modelData.telefone].filter(function (t) { return t; }).join(", ");
                            return "O pedido #" + modelData.codigo + " não pôde ser lido: " + modelData.motivo + ". "
                                + (contato !== "" ? "Confira no WhatsApp com " + contato + "." : "Confira se chegou mensagem dele no WhatsApp.");
                        }
                    }

                    Botao {
                        text: "Dispensar"
                        variante: "secundario"
                        tom: Estilo.action.danger
                        onClicked: pedidosWebController.dispensarRecusado(modelData.codigo)
                    }
                }
            }
        }

        ListView {
            id: lista

            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: Estilo.global.spacing.lg
            model: telaPedidosWeb.pedidos
            boundsBehavior: Flickable.StopAtBounds

            ScrollBar.vertical: ScrollBar {
                policy: ScrollBar.AsNeeded
            }

            delegate: Rectangle {
                required property var modelData

                width: ListView.view.width
                implicitHeight: conteudo.implicitHeight + 24
                radius: Estilo.global.radius.md
                color: Estilo.global.surface
                border.color: Estilo.global.borderCard

                RowLayout {
                    id: conteudo

                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: Estilo.global.spacing.xl

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2

                        Text {
                            Layout.fillWidth: true
                            textFormat: Text.PlainText
                            elide: Text.ElideRight
                            font.bold: true
                            font.pixelSize: Estilo.global.fontSize.lg
                            color: Estilo.global.text
                            text: modelData.hora + " · #" + modelData.codigo + " · " + modelData.tipo + " · " + modelData.cliente + (modelData.emRevisao ? " · em revisão" : "")
                        }

                        Text {
                            Layout.fillWidth: true
                            textFormat: Text.PlainText
                            wrapMode: Text.WordWrap
                            font.pixelSize: Estilo.global.fontSize.sm
                            color: Estilo.global.text
                            text: modelData.itens
                        }

                        Text {
                            Layout.fillWidth: true
                            visible: modelData.observacoes !== ""
                            textFormat: Text.PlainText
                            wrapMode: Text.WordWrap
                            font.pixelSize: Estilo.global.fontSize.sm
                            font.bold: true
                            color: Estilo.global.text
                            text: "Observação: " + modelData.observacoes
                        }

                        Text {
                            Layout.fillWidth: true
                            textFormat: Text.PlainText
                            wrapMode: Text.WordWrap
                            font.pixelSize: Estilo.global.fontSize.xs
                            color: Estilo.global.textSecondary
                            text: modelData.telefone + (modelData.endereco !== "" ? " · " + modelData.endereco : "") + " · " + modelData.total
                        }

                        Text {
                            Layout.fillWidth: true
                            visible: modelData.avisos.length > 0
                            textFormat: Text.PlainText
                            wrapMode: Text.WordWrap
                            font.pixelSize: Estilo.global.fontSize.xs
                            font.bold: true
                            color: Estilo.status.error.content
                            text: "Confira os valores:\n" + modelData.avisos.join("\n")
                        }
                    }

                    Botao {
                        // Em revisão, quem desiste apaga o rascunho: descartar
                        // daqui deixaria um formulário aberto sem pedido.
                        visible: !modelData.emRevisao
                        text: "Descartar"
                        variante: "secundario"
                        tom: Estilo.action.danger
                        onClicked: pedidosWebController.descartar(modelData.codigo)
                    }

                    Botao {
                        // Descarta, e o site aprende: cada recusa diminui a chance
                        // deste bairro e dos vizinhos.
                        visible: !modelData.emRevisao && modelData.bairro !== ""
                        text: "Não entregamos aí"
                        variante: "secundario"
                        tom: Estilo.action.danger
                        onClicked: pedidosWebController.naoEntregamos(modelData.codigo)
                    }

                    Botao {
                        text: modelData.emRevisao ? "Continuar" : "Revisar"
                        nomeIcone: "fa6s.check"
                        onClicked: telaPedidosWeb.revisar(modelData.codigo)
                    }
                }
            }
        }
    }
}

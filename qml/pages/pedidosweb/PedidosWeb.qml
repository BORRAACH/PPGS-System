import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import estilo 1.0
import "../../components"

// Pedidos feitos no site, buscados do ppgs_server (ver
// services/pedidosWebService.py). Cada um fica pendente até um atendente
// aprovar: "Aprovar" abre a Entrega ou o Balcão já preenchidos, e o resto
// (conferir, imprimir, propagar pela malha) é o fluxo de sempre.
Page {
    id: telaPedidosWeb

    objectName: "telaPedidosWeb"

    property var pedidos: []
    property string erro: ""

    function recarregar() {
        telaPedidosWeb.pedidos = pedidosWebController.listar();
        telaPedidosWeb.erro = pedidosWebController.erroConexao();
    }

    // Mesma navegação de components/EdicaoComanda.js: empilha o formulário com
    // as propriedades iniciais. O pedido sai da lista ao abrir; se o
    // atendente fechar o formulário sem enviar, o rascunho automático guarda
    // o trabalho.
    function aprovar(codigo) {
        var f = pedidosWebController.formulario(codigo);
        if (!f || !f.tela) {
            recarregar();
            return;
        }
        var pagina = f.tela === "entrega" ? "qml/pages/entrega/Entrega.qml" : "qml/pages/balcao/Balcao.qml";
        pedidosWebController.marcarAprovado(codigo);
        telaPedidosWeb.StackView.view.push(raizProjeto + pagina, f.propriedades);
    }

    Component.onCompleted: recarregar()

    Connections {
        target: pedidosWebController

        function onPedidosMudaram() {
            telaPedidosWeb.recarregar();
        }

        function onEstadoMudou() {
            telaPedidosWeb.recarregar();
        }
    }

    background: Rectangle {
        color: Estilo.global.background
        radius: Estilo.global.radius.xl
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: Estilo.global.spacing.xl

        Text {
            text: "Pedidos do site"
            font.pixelSize: Estilo.global.fontSize.title
            font.family: Estilo.global.fontFamily.title
            color: Estilo.global.text
        }

        Text {
            Layout.fillWidth: true
            visible: !pedidosWebController.configurado()
            wrapMode: Text.WordWrap
            font.pixelSize: Estilo.global.fontSize.sm
            color: Estilo.global.textSecondary
            text: "Esta máquina não está ligada ao servidor do site. Para buscar os pedidos, " + "crie Config/servidor_web.json com a url e o token do ppgs_server."
        }

        Rectangle {
            Layout.fillWidth: true
            visible: telaPedidosWeb.erro !== ""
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
                text: "Não foi possível consultar o servidor do site: " + telaPedidosWeb.erro
            }
        }

        Text {
            visible: pedidosWebController.configurado() && telaPedidosWeb.pedidos.length === 0
            font.pixelSize: Estilo.global.fontSize.lg
            color: Estilo.global.textSecondary
            text: "Nenhum pedido do site esperando."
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
                            elide: Text.ElideRight
                            font.bold: true
                            font.pixelSize: Estilo.global.fontSize.lg
                            color: Estilo.global.text
                            text: "#" + modelData.codigo + " · " + modelData.tipo + " · " + modelData.cliente
                        }

                        Text {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            font.pixelSize: Estilo.global.fontSize.sm
                            color: Estilo.global.text
                            text: modelData.itens
                        }

                        Text {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            font.pixelSize: Estilo.global.fontSize.xs
                            color: Estilo.global.textSecondary
                            text: modelData.telefone + (modelData.endereco !== "" ? " · " + modelData.endereco : "") + " · " + modelData.total
                        }

                        Text {
                            visible: !modelData.precosConferidos
                            font.pixelSize: Estilo.global.fontSize.xs
                            font.bold: true
                            color: Estilo.status.error.content
                            text: "Item fora do cardápio: confira os preços ao aprovar."
                        }
                    }

                    Botao {
                        text: "Descartar"
                        variante: "secundario"
                        tom: Estilo.action.danger
                        onClicked: pedidosWebController.descartar(modelData.codigo)
                    }

                    Botao {
                        text: "Aprovar"
                        nomeIcone: "fa6s.check"
                        onClicked: telaPedidosWeb.aprovar(modelData.codigo)
                    }
                }
            }
        }
    }
}

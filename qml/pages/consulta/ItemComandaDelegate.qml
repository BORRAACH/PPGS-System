import QtQuick
import QtQuick.Controls
import estilo 1.0
import "../../components"

// Um item da lista de comandas em ColunaEsquerda.qml: mostra o resumo
// (tipo + cliente/hora) e abre, no botão DIREITO, um menu com Editar,
// Reimprimir e Excluir para aquela comanda (MenuComanda.qml, um só para a
// lista inteira).
//
// Antes o botão direito ligava um "modo de edição" que fazia aparecer um lápis
// e uma lixeira em TODAS as linhas ao mesmo tempo. Duas coisas de errado nisso:
// os botões apareciam em comandas que ninguém ia mexer (e a lixeira encostada
// no item errado é um clique de distância do arrependimento), e não havia lugar
// para uma terceira ação sem espremer mais um ícone de 32px na linha. O menu
// pertence à comanda em que se clicou, e cresce sem apertar nada.
//
// Comanda já fechada não mostra Editar nem Excluir: uma vez baixada ela já
// conta no caixa do dia, e nem esta tela nem a de Fechamento corrigem o que
// já foi fechado — quando o lançamento está errado mesmo, o caminho é apagar
// pela tela de Fechamento (PopupFechamentoRapido.qml), que registra a
// exclusão no histórico do dia. Reimprimir aparece sempre: não grava nada.
Rectangle {
    id: itemComanda

    // Referência à página Consulta.qml, para ler/gravar o estado
    // compartilhado (seleção atual) e chamar editarComanda/tituloComanda.
    property var pagina
    property var popupExclusao
    // Instância única, compartilhada por todas as linhas (ver ColunaEsquerda):
    // um popup por item seria um popup por comanda do dia.
    property var popupCopias
    // O menu do botão direito, também uma instância única para a lista
    // inteira (ver MenuComanda.qml): era um Menu dentro de cada linha, e criar
    // um por comanda era mais da metade do tempo de abrir a Consulta.
    property var menuComanda
    property bool selecionado: pagina ? model.arquivo === pagina.arquivoSelecionado : false

    // Comanda sobre a qual as máquinas da rede discordam (ver
    // services/rede/indicePedidos.py). O amarelo vence o estado de seleção
    // e o de hover: é a informação mais importante do item — enquanto o
    // conflito não for resolvido, o valor do caixa do dia pode estar
    // diferente em cada máquina.
    readonly property bool emConflito: model.emConflito === true

    // Provável erro de digitação no pedido (ver
    // comandaParserService.eh_suspeita) — só um aviso visual, não impede
    // nada; emConflito continua tendo prioridade porque ali o próprio valor
    // do caixa pode estar divergindo entre máquinas.
    readonly property bool suspeita: model.suspeita === true

    width: ListView.view.width - (ListView.view.ScrollBar.vertical.visible ? ListView.view.ScrollBar.vertical.width : 0)
    height: colunaItem.implicitHeight + 20
    radius: Estilo.global.radius.md
    color: emConflito
        ? Estilo.status.warning.background
        : (selecionado ? Estilo.screen.consulta.soft : (mouseAreaItem.containsMouse ? Estilo.global.surfaceHover : Estilo.global.surface))
    border.color: emConflito
        ? Estilo.status.warning.border
        : (suspeita ? Estilo.status.error.content : (selecionado ? Estilo.screen.consulta.base : Estilo.global.borderCard))
    border.width: (emConflito || selecionado || suspeita) ? 2 : 1

    MouseArea {
        id: mouseAreaItem

        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        cursorShape: Qt.PointingHandCursor
        onClicked: function (mouse) {
            if (mouse.button === Qt.RightButton) {
                // Seleciona ANTES de abrir o menu: o painel de detalhe ao lado
                // passa a mostrar a comanda em que se clicou, e é ele que
                // confirma que o menu vai agir sobre a comanda certa.
                pagina.selecionarComanda(model);
                if (itemComanda.menuComanda)
                    itemComanda.menuComanda.abrirPara(model);
                return;
            }
            pagina.selecionarComanda(model);
        }
    }

    Column {
        id: colunaItem

        x: 10
        y: 10
        width: parent.width - 20
        spacing: 4

        Row {
            spacing: Estilo.global.spacing.sm

            Rectangle {
                radius: Estilo.global.radius.sm
                width: textoBadgeItem.implicitWidth + 14
                height: textoBadgeItem.implicitHeight + 6
                color: model.tipo === "Entrega" ? Estilo.orderType.entrega.base : (model.tipo === "Mesa" ? Estilo.orderType.mesa.base : Estilo.orderType.balcao.base)
                anchors.verticalCenter: parent.verticalCenter

                Text {
                    id: textoBadgeItem

                    text: model.tipo
                    color: Estilo.global.textOnAccent
                    font.bold: true
                    font.pixelSize: Estilo.global.fontSize.xs
                    anchors.centerIn: parent
                }
            }

            // Aberta = ainda sem baixa, fora do caixa do dia; fechada = já
            // conferida no fechamento rápido (ver
            // services/rede/baixaComandas.py). Verde só na fechada: é o
            // estado "resolvido", e o cinza deixa a aberta parecer o que ela
            // é — pendente, sem ser um alerta.
            Rectangle {
                radius: Estilo.global.radius.sm
                width: textoBadgeStatus.implicitWidth + 14
                height: textoBadgeStatus.implicitHeight + 6
                color: model.fechada ? Estilo.action.confirm.base : Estilo.global.textSecondary
                anchors.verticalCenter: parent.verticalCenter

                Text {
                    id: textoBadgeStatus

                    text: model.fechada ? "Fechada" : "Aberta"
                    color: Estilo.global.textOnAccent
                    font.bold: true
                    font.pixelSize: Estilo.global.fontSize.xs
                    anchors.centerIn: parent
                }
            }

            // Código impresso no cabeçalho da comanda (o mesmo que está no
            // papel) + máquina onde ela foi lançada. É o que permite
            // conferir uma comanda entre duas máquinas sem depender de
            // nomes de arquivo: o código é idêntico nas duas.
            Text {
                text: model.maquinaOrigem
                    ? model.codigo + " · " + model.maquinaOrigem
                    : model.codigo
                visible: model.codigo !== ""
                font.pixelSize: Estilo.global.fontSize.xs
                font.family: "monospace"
                color: itemComanda.emConflito ? Estilo.status.warning.content : Estilo.global.textSecondary
                elide: Text.ElideRight
                anchors.verticalCenter: parent.verticalCenter
            }

            Icone {
                nome: "fa6s.triangle-exclamation"
                cor: Estilo.status.warning.border
                tamanho: 12
                visible: itemComanda.emConflito
                anchors.verticalCenter: parent.verticalCenter
            }
        }

        Text {
            text: pagina.tituloComanda(model)
            font.pixelSize: Estilo.global.fontSize.sm
            font.bold: true
            color: Estilo.global.text
            elide: Text.ElideRight
            width: colunaItem.width
        }
    }
}

import QtQuick
import QtQuick.Controls
import estilo 1.0
import "../../components"

// Menu do botão direito das comandas da Consulta: Editar, Reimprimir e
// Excluir. UM só para a lista inteira, instanciado em ColunaEsquerda.qml e
// aberto pela linha clicada (ItemComandaDelegate.qml, via abrirPara).
//
// POR QUE UM SÓ. Ele morava dentro de cada linha, e um Menu do Qt Quick
// Controls é pesado de criar (um Popup com uma lista e um item por ação).
// Medido com 300 comandas: abrir a Consulta levava ~470 ms com um menu por
// linha e ~200 ms com este menu único, e a maior travada da tela caía de ~75
// para ~35 ms. Só um menu fica aberto por vez, de qualquer jeito.
//
// Aberto sobre o cursor (popup() sem argumentos), não ancorado ao item: a
// lista rola, e um menu preso à linha ficaria fora de lugar assim que ela
// se mexesse.
//
// Estilizado por inteiro (fundo, itens, separador) porque o Menu padrão do
// Qt Quick Controls não segue nada do app: canto reto, fonte do sistema e
// as cores da palette herdada — a mesma herança do tema do sistema que já
// tinha deixado os campos brancos no Windows (ver o delegate do ComboBox em
// components/CamposPagamento.qml).
//
// Os ícones vêm do componente Icone, e não de `icon.name`: neste app eles
// são desenhados por services/iconProvider.py e chegam por
// "image://qtaicon/<nome>" — `icon.name` procura no tema de ícones do
// sistema, que na máquina da pizzaria não tem nenhum deles.
Menu {
    id: menuComanda

    // Os mesmos três que cada linha recebia (ver ItemComandaDelegate.qml).
    property var pagina
    property var popupExclusao
    property var popupCopias

    // Copiados na abertura do menu, não lidos de `model` nos handlers: o
    // menu vive além do clique, e `model` dentro de um delegate deixa de
    // valer se a lista se recarregar (uma comanda nova chegando pela malha)
    // enquanto ele está aberto — os itens agiriam sobre a linha que tomou
    // o lugar desta.
    property string arquivoAlvo: ""
    property string tituloAlvo: ""
    property bool alvoFechada: false
    property bool alvoMesa: false

    // Uma ação do menu: ícone à esquerda, rótulo, e a cor que diz o que ela
    // faz. Inline component porque as três são a MESMA coisa com outro
    // texto — repetir o contentItem/background três vezes era como as três
    // acabariam divergindo na próxima mexida.
    component AcaoDoMenu: MenuItem {
        id: acao

        property string icone: ""
        property color corTexto: Estilo.global.text

        // Um item escondido não pode ocupar altura: sem isto, a comanda
        // fechada abria um menu com dois buracos onde estariam Editar e
        // Excluir.
        height: visible ? implicitHeight : 0
        implicitHeight: 40
        implicitWidth: Math.max(180, conteudoAcao.implicitWidth + Estilo.global.padding.lg * 2)

        contentItem: Row {
            id: conteudoAcao

            anchors.verticalCenter: parent.verticalCenter
            anchors.left: parent.left
            anchors.leftMargin: Estilo.global.padding.lg
            spacing: Estilo.global.spacing.sm

            Icone {
                nome: acao.icone
                cor: acao.corTexto
                tamanho: Estilo.global.fontSize.lg
                anchors.verticalCenter: parent.verticalCenter
            }

            Text {
                text: acao.text
                font.pixelSize: Estilo.global.fontSize.md
                font.family: Estilo.global.fontFamily.title
                color: acao.corTexto
                anchors.verticalCenter: parent.verticalCenter
            }
        }

        background: Rectangle {
            anchors.fill: parent
            anchors.margins: Estilo.global.spacing.xs
            radius: Estilo.global.radius.md
            color: acao.down
                ? Estilo.global.surfacePressed
                : (acao.hovered ? Estilo.global.surfaceHover : "transparent")
        }
    }

    // Mesmo raio dos painéis, e não o dos popups: um menu é menor e o raio
    // de popup (20) o deixaria com cara de balão.
    background: Rectangle {
        implicitWidth: 180
        radius: Estilo.global.radius.lg
        color: Estilo.global.background
        border.color: Estilo.global.borderCard
        border.width: Estilo.global.borderWidth.hairline
    }

    // Abre o menu sobre o cursor para a comanda `item` (o `model` da linha em
    // que se clicou). Os campos são copiados aqui, e não lidos depois — ver o
    // comentário sobre arquivoAlvo acima.
    function abrirPara(item) {
        menuComanda.arquivoAlvo = item.arquivo;
        menuComanda.tituloAlvo = menuComanda.pagina.tituloComanda(item);
        menuComanda.alvoFechada = item.fechada === true;
        menuComanda.alvoMesa = item.tipo === "Mesa";
        menuComanda.popup();
    }

    AcaoDoMenu {
        // Comanda de Mesa já fechada (com a divisão da conta já impressa)
        // não tem como reabrir num formulário estruturado — ver o guard
        // equivalente em Consulta.qml:editarComanda().
        visible: !menuComanda.alvoMesa && !menuComanda.alvoFechada
        text: "Editar"
        icone: "fa6s.pen"
        corTexto: Estilo.global.text
        onTriggered: menuComanda.pagina.editarComanda(menuComanda.arquivoAlvo)
    }

    AcaoDoMenu {
        // Sempre disponível, inclusive em comanda fechada: reimprimir não
        // grava nada — nem arquivo, nem código sequencial, nem evento na
        // malha (ver FechamentoController.reimprimirComanda).
        text: "Reimprimir…"
        icone: "fa6s.print"
        corTexto: Estilo.global.text
        onTriggered: {
            var arquivo = menuComanda.arquivoAlvo;
            menuComanda.popupCopias.abrirPara(menuComanda.tituloAlvo, function (copias) {
                fechamentoController.reimprimirComanda(arquivo, copias);
            });
        }
    }

    MenuSeparator {
        visible: !menuComanda.alvoFechada
        height: visible ? implicitHeight : 0
        padding: 0
        topPadding: Estilo.global.spacing.xs
        bottomPadding: Estilo.global.spacing.xs

        contentItem: Rectangle {
            implicitHeight: Estilo.global.borderWidth.hairline
            color: Estilo.global.borderCard
        }
    }

    AcaoDoMenu {
        // Vermelha, como a lixeira que ela substituiu: é a única aqui que
        // não tem desfazer, e a cor é o que separa "mexer" de "perder".
        // Mesma restrição do Editar — comanda já fechada só se corrige pelo
        // Fechamento, nunca apaga direto pela Consulta.
        visible: !menuComanda.alvoFechada
        text: "Excluir"
        icone: "fa6s.trash-can"
        corTexto: Estilo.action.danger.base
        onTriggered: menuComanda.popupExclusao.abrirPara(menuComanda.arquivoAlvo, menuComanda.tituloAlvo)
    }
}

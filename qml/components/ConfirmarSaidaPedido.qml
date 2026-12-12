import QtQuick
import QtQuick.Controls
import estilo 1.0

// Saída das telas de categoria (pedidos/pizzas/Pizzas.qml, Lanches, Bebidas,
// Outros, Açaí) pelo teclado — Esc, Alt esquerdo + ← e Ctrl+Alt+←.
//
// Sair é pilha.pop(): volta para a tela que empurrou a categoria, seja o
// Balcão, a Entrega ou o Salão — cada uma tem a sua pilha local (ver
// pedidos/Pedido.qml:acionarItem), então a página não precisa saber de onde
// veio. Nada do que foi escolhido aqui chega à comanda antes de "Confirmar",
// então sair com itens escolhidos os descarta: só nesse caso este diálogo
// pergunta antes. Sem itens, sai direto, sem pergunta no caminho.
//
// Teclado no diálogo: Enter fecha a página (quem apertou Esc queria sair; a
// pergunta só protege o que já foi escolhido), Esc fica na tela — o mesmo Esc
// que abriu o diálogo, apertado de novo, desiste.
//
// Por que a página trata as teclas com Keys, e não com Shortcut: com Keys, o
// Esc que chega a um popup aberto por cima (bordas, pão, adicionais) só fecha
// aquele popup — o foco está nele, e a tecla nunca sobe até a página. A barra
// de busca, onde o foco quase sempre está, não consome Esc nem Alt+←, então
// as duas sobem até a página normalmente.
Dialogo {
    id: raiz

    // A StackView local da tela que abriu a categoria.
    property var pilha: null
    // Há algo escolhido nesta tela que seria perdido ao sair?
    property bool temItens: false

    titulo: "Fechar esta página?"
    corpo: "Os itens escolhidos aqui ainda não foram lançados no pedido e serão descartados."
    nomeIcone: "fa6s.triangle-exclamation"

    // O pedido de saída que todas as teclas (e o Ctrl+Alt+←) fazem.
    function sair() {
        if (raiz.temItens)
            raiz.open();
        else
            raiz._voltar();
    }

    function _voltar() {
        raiz.close();
        if (raiz.pilha)
            raiz.pilha.pop();
    }

    // Alt da ESQUERDA, e não o AltGr — mesma regra de
    // PopupLancamentoRapido._ehAltEsquerdo: no ABNT2 o AltGr também chega como
    // Qt.AltModifier, e o que o denuncia é o modificador extra
    // (GroupSwitchModifier no X11, Ctrl+Alt no Windows).
    function ehAltEsquerdo(evento) {
        var comAlt = (evento.modifiers & Qt.AltModifier) !== 0;
        var ehAltGr = (evento.modifiers & (Qt.GroupSwitchModifier | Qt.ControlModifier)) !== 0;
        return comAlt && !ehAltGr;
    }

    // Para o Keys.onLeftPressed da página: só o Alt esquerdo + ← sai; o ←
    // sozinho segue para quem estiver esperando por ele.
    function tratarSeta(evento) {
        if (!raiz.ehAltEsquerdo(evento)) {
            evento.accepted = false;
            return;
        }
        raiz.sair();
        evento.accepted = true;
    }

    onOpened: btnFechar.forceActiveFocus()

    Botao {
        text: "Continuar aqui"
        variante: "ghost"
        onClicked: raiz.close()
    }

    Botao {
        id: btnFechar

        text: "Fechar página"
        tom: Estilo.action.danger
        onClicked: raiz._voltar()
        Keys.onReturnPressed: raiz._voltar()
        Keys.onEnterPressed: raiz._voltar()
    }
}

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import estilo 1.0
import "../../../components"
import "../../../components/Texto.js" as Texto
import "../../../components/BuscaAproximada.js" as BuscaAproximada
import "../MontagemItem.js" as Montagem

Page {
    id: telaAcai

    focus: true
    // "focus: true" sozinho não é suficiente: StackView assume o controle do
    // foco ao trocar de página, então é preciso pedir foco de novo quando
    // esta página vira a atual (senão digitar sem clicar antes não funciona).
    StackView.onActivated: forceActiveFocus()

    property var onPedidoSelecionado: null
    property var pilha: null
    // Tamanho do copo que está sendo montado agora ("300 ML"/"500 ML"/"700 ML").
    property string tamanhoSelecionado: "300 ML"
    // Adicionais do copo em montagem — um item por nome (com "quantidade"),
    // já que o mesmo adicional pode ser atribuído mais de uma vez ao mesmo
    // copo (ex: 2x Nutella). Mesmo padrão de Bebidas.qml.selecionados.
    property var adicionaisAtual: []
    // Copos já fechados nesta visita (cada um com seu próprio tamanho e
    // adicionais) — permite montar mais de um copo sem sair desta tela.
    // Cada item: { tamanho: "500 ML", valorNum: 15.0,
    // adicionais: [{nome, valorNum, quantidade}] }.
    property var coposMontados: []

    readonly property int totalAdicionaisAtual: {
        var soma = 0;
        for (var i = 0; i < adicionaisAtual.length; i++) {
            soma += adicionaisAtual[i].quantidade;
        }
        return soma;
    }
    readonly property real valorAdicionaisAtual: {
        var soma = 0;
        for (var i = 0; i < adicionaisAtual.length; i++) {
            soma += adicionaisAtual[i].valorNum * adicionaisAtual[i].quantidade;
        }
        return soma;
    }
    // Valor do copo em montagem (tamanho + adicionais) — só entra nos totais
    // (valorTotalPedido/Confirmar) enquanto tiver ao menos um adicional
    // escolhido. Um copo liso (sem adicional) só passa a valer quando o
    // atendente clica "Adicionar Copo" explicitamente: como o tamanho nunca
    // fica "vazio" (sempre há um valor default), não dá pra distinguir
    // "ninguém mexeu ainda" de "quer um copo liso" de outro jeito.
    readonly property real valorCopoAtual: totalAdicionaisAtual > 0 ? (precoTamanho(tamanhoSelecionado) + valorAdicionaisAtual) : 0
    readonly property real valorTotalPedido: {
        var soma = 0;
        for (var i = 0; i < coposMontados.length; i++) {
            soma += valorFinalCopo(coposMontados[i]);
        }
        return soma + valorCopoAtual;
    }

    // Valor do copo em montagem, incluindo adicionais ainda não commitados
    // via "Adicionar Copo" — usado só para a prévia exibida no cartão
    // "COPO ATUAL" (ao contrário de valorCopoAtual, não é filtrado por
    // totalAdicionaisAtual, já que aqui a prévia deve refletir o tamanho
    // mesmo com zero adicionais).
    function valorPreviaCopoAtual() {
        return precoTamanho(tamanhoSelecionado) + valorAdicionaisAtual;
    }

    function precoTamanho(nome) {
        for (var i = 0; i < modeloTamanhos.count; i++) {
            var item = modeloTamanhos.get(i);
            if (item.nome === nome)
                return parseValor(item.valor);
        }
        return 0;
    }

    // Quantidade atualmente escolhida de um adicional no copo em montagem
    // (0 se ainda não escolhido)
    function quantidadeAdicionalAtual(nome) {
        for (var i = 0; i < adicionaisAtual.length; i++) {
            if (adicionaisAtual[i].nome === nome)
                return adicionaisAtual[i].quantidade;
        }
        return 0;
    }

    // Adiciona mais uma unidade do adicional ao copo em montagem (nova
    // entrada se ainda não escolhido)
    function adicionarAdicionalAtual(nome, valorNum) {
        var lista = adicionaisAtual.slice();
        for (var i = 0; i < lista.length; i++) {
            if (lista[i].nome === nome) {
                lista[i] = {
                    "nome": nome,
                    "valorNum": valorNum,
                    "quantidade": lista[i].quantidade + 1
                };
                adicionaisAtual = lista;
                return ;
            }
        }
        lista.push({
            "nome": nome,
            "valorNum": valorNum,
            "quantidade": 1
        });
        adicionaisAtual = lista;
    }

    // Remove uma unidade do adicional; some da lista quando a quantidade
    // chega a zero
    function removerAdicionalAtual(nome) {
        var lista = [];
        for (var i = 0; i < adicionaisAtual.length; i++) {
            var item = adicionaisAtual[i];
            if (item.nome === nome) {
                if (item.quantidade > 1)
                    lista.push({
                        "nome": item.nome,
                        "valorNum": item.valorNum,
                        "quantidade": item.quantidade - 1
                    });

            } else {
                lista.push(item);
            }
        }
        adicionaisAtual = lista;
    }

    // O adicional destacado e o texto da busca, para fora da página (usados
    // pela verificação sem tela).
    readonly property int indiceDestacado: listaAdicionaisView.currentIndex
    property alias textoBusca: campoBusca.text
    property bool focoNaBusca: false
    onFocoNaBuscaChanged: {
        if (focoNaBusca)
            campoBusca.forceActiveFocus();
    }

    // Adiciona o adicional destacado ao copo em montagem (ver
    // listaAdicionaisView.currentIndex) — o alvo do Enter na busca.
    function adicionarDestacado() {
        var indice = listaAdicionaisView.currentIndex;
        if (indice < 0 || indice >= modeloFiltrado.count)
            return ;
        var item = modeloFiltrado.get(indice);
        adicionarAdicionalAtual(item.nome, parseValor(item.valor));
    }

    // Move o destaque na lista (setas do campo de busca), sem tirar o foco de
    // onde se digita.
    function moverDestaque(passo) {
        if (modeloFiltrado.count === 0)
            return ;
        var destino = listaAdicionaisView.currentIndex + passo;
        listaAdicionaisView.currentIndex = Math.max(0, Math.min(modeloFiltrado.count - 1, destino));
        listaAdicionaisView.positionViewAtIndex(listaAdicionaisView.currentIndex, ListView.Contain);
    }

    // Há o que confirmar: copos já fechados, ou o copo em montagem (que só
    // conta com algum adicional escolhido — ver valorCopoAtual). Vale para o
    // botão e para o Ctrl+Enter, e por isso mora aqui e não no "enabled" do
    // botão: duas cópias divergiriam, e o atalho lançaria um pedido que o
    // botão recusa.
    readonly property bool podeConfirmar: coposMontados.length > 0 || totalAdicionaisAtual > 0

    // Junta os copos já adicionados com o copo em andamento (se ele já tiver
    // algum adicional) e envia tudo de uma vez. Chamada pelo botão Confirmar e
    // pelo Ctrl+Enter.
    function confirmarPedido() {
        var listaFinal = coposMontados.slice();
        if (totalAdicionaisAtual > 0) {
            listaFinal.push({
                "tamanho": tamanhoSelecionado,
                "valorNum": precoTamanho(tamanhoSelecionado),
                "adicionais": adicionaisAtual.slice()
            });
        }
        if (listaFinal.length === 0)
            return ;

        // A montagem do nome/valor mora em ../MontagemItem.js (ver o
        // comentário equivalente em pizzas/Pizzas.qml) — inclusive o
        // "achatamento" dos adicionais, que viram uma linha por unidade de
        // quantidade.
        var itens = listaFinal.map(Montagem.montarAcai);
        if (typeof onPedidoSelecionado === "function")
            onPedidoSelecionado(itens);
        pilha.pop(null);
    }

    // Fecha o copo em andamento (tamanho + adicionais atuais) e o guarda em
    // coposMontados, liberando os adicionais para montar o próximo copo sem
    // precisar reabrir esta tela. O tamanho permanece selecionado, já que o
    // próximo copo costuma ser do mesmo tamanho.
    function adicionarCopoAtual() {
        var lista = coposMontados.slice();
        lista.push({
            "tamanho": tamanhoSelecionado,
            "valorNum": precoTamanho(tamanhoSelecionado),
            "adicionais": adicionaisAtual.slice()
        });
        coposMontados = lista;
        adicionaisAtual = [];
    }

    function removerCopoMontado(indice) {
        var lista = coposMontados.slice();
        lista.splice(indice, 1);
        coposMontados = lista;
    }

    // Soma do valor de todos os adicionais (já multiplicados pela
    // quantidade) de um copo já montado.
    function valorExtrasCopo(copo) {
        var soma = 0;
        var adicionais = copo.adicionais || [];
        for (var i = 0; i < adicionais.length; i++) {
            soma += adicionais[i].valorNum * adicionais[i].quantidade;
        }
        return soma;
    }

    function valorFinalCopo(copo) {
        return copo.valorNum + valorExtrasCopo(copo);
    }

    // Resumo textual dos adicionais de um copo, exibido junto do tamanho no
    // cartão de "AÇAÍ ADICIONADOS" — agrega quantidade repetida como "×N".
    function resumoAdicionaisCopo(copo) {
        var adicionais = copo.adicionais || [];
        if (adicionais.length === 0)
            return "";

        var partes = adicionais.map(function (a) {
            return a.quantidade > 1 ? (a.nome + " ×" + a.quantidade) : a.nome;
        });
        return " — " + partes.join(", ");
    }

    function carregarAcai() {
        var xhr = new XMLHttpRequest();
        xhr.open("GET", Qt.resolvedUrl(raizDados + "data/cardapio/acai.json"));
        xhr.onreadystatechange = function () {
            if (xhr.readyState === XMLHttpRequest.DONE) {
                if (xhr.status === 200 || xhr.status === 0) {
                    try {
                        var dados = JSON.parse(xhr.responseText);
                        modeloTamanhos.clear();
                        var tamanhos = dados.tamanhos || [];
                        for (var i = 0; i < tamanhos.length; i++) {
                            modeloTamanhos.append(tamanhos[i]);
                        }
                        modeloAdicionaisBase.clear();
                        var adicionais = dados.adicionais || [];
                        for (var j = 0; j < adicionais.length; j++) {
                            modeloAdicionaisBase.append(adicionais[j]);
                        }
                        console.log("Adicionais de açaí carregados:", modeloAdicionaisBase.count);
                        filtrarAdicionais("");
                    } catch (e) {
                        console.error("Erro ao interpretar JSON:", e);
                    }
                } else {
                    console.error("Erro ao carregar acai.json, status:", xhr.status);
                }
            }
        };
        xhr.send();
    }

    function filtrarAdicionais(texto) {
        modeloFiltrado.clear();
        var busca = texto ? Texto.normalizar(texto.trim()) : "";
        var resultados = [];
        // Os que não casaram, guardados para a busca aproximada (ver abaixo).
        var aproximaveis = [];
        for (var i = 0; i < modeloAdicionaisBase.count; i++) {
            var item = modeloAdicionaisBase.get(i);
            var nomeLower = Texto.normalizar(item.nome);
            var casa = busca === "" || nomeLower.indexOf(busca) !== -1;
            (casa ? resultados : aproximaveis).push({
                "nome": item.nome,
                "valor": item.valor,
                "prioridade": nomeLower.startsWith(busca) ? 0 : 1,
                "alvo": nomeLower
            });
        }
        // Nada casou (ex.: "farngo"): em vez de lista vazia, os mais parecidos
        // com o termo, por letras em comum e ordem delas — ver
        // components/BuscaAproximada.js. Só roda neste caso, então quem
        // digita certo não paga nada a mais.
        if (resultados.length === 0 && busca !== "") {
            resultados = BuscaAproximada.ordenar(aproximaveis, busca, function (r) {
                return r.alvo;
            }, function (a, b) {
                return a.nome.localeCompare(b.nome);
            });
        } else {
            resultados.sort(function (a, b) {
                if (a.prioridade !== b.prioridade)
                    return a.prioridade - b.prioridade;

                return a.nome.localeCompare(b.nome);
            });
        }
        for (var j = 0; j < resultados.length; j++) {
            modeloFiltrado.append({
                "nome": resultados[j].nome,
                "valor": resultados[j].valor
            });
        }
    }

    function parseValor(strValor) {
        return parseFloat((strValor || "0").replace(",", "."));
    }

    // Um Shortcut, e não Keys.onPressed: o foco quase sempre está dentro da
    // barra de busca (é para lá que qualquer tecla imprimível o manda), e daí
    // o evento nunca chegaria à página. O atalho vale enquanto esta página
    // está na tela — "visible" cai sozinho quando a pilha empurra outra página
    // por cima ou quando o Balcão/Entrega/Salão sai de cena.
    //
    // autoRepeat desligado porque isto é irreversível: pop(null) é animado,
    // então a página continua visível por alguns quadros, e a repetição do
    // teclado lançaria o mesmo pedido duas vezes.
    Shortcut {
        // "Ctrl+Enter" é o Enter do teclado numérico; "Ctrl+Return", o da
        // tecla grande. Quem digita valores usa o numérico o tempo todo.
        sequences: ["Ctrl+Return", "Ctrl+Enter"]
        autoRepeat: false
        enabled: telaAcai.visible && telaAcai.podeConfirmar
        onActivated: telaAcai.confirmarPedido()
    }

    // Ctrl+Shift+Enter: fecha o copo em montagem e o guarda na fila, liberando os
    // adicionais para o próximo — o mesmo que o botão "Adicionar Copo".
    Shortcut {
        sequences: ["Ctrl+Shift+Return", "Ctrl+Shift+Enter"]
        autoRepeat: false
        enabled: telaAcai.visible
        onActivated: telaAcai.adicionarCopoAtual()
    }

    // Ctrl+Alt+Left: sai desta tela e volta para o pedido, como o Esc e o
    // Alt esquerdo + ← (ver Keys abaixo) — perguntando antes quando há itens
    // escolhidos, que seriam descartados (ver components/ConfirmarSaidaPedido.qml).
    // Left porque é para onde a seta do botão "Voltar" aponta.
    Shortcut {
        sequence: "Ctrl+Alt+Left"
        autoRepeat: false
        enabled: telaAcai.visible
        onActivated: confirmarSaida.sair()
    }

    // Esc ou Alt esquerdo + ←: volta para o Balcão/Entrega/Salão que abriu
    // esta tela, perguntando antes se há itens escolhidos (ver
    // components/ConfirmarSaidaPedido.qml). Com um popup aberto por cima, o
    // foco está nele e as teclas não chegam aqui: o Esc só fecha o popup.
    Keys.onEscapePressed: confirmarSaida.sair()
    Keys.onLeftPressed: function (event) {
        confirmarSaida.tratarSeta(event);
    }

    ConfirmarSaidaPedido {
        id: confirmarSaida

        pilha: telaAcai.pilha
        temItens: telaAcai.coposMontados.length > 0 || telaAcai.adicionaisAtual.length > 0
    }

    // Permite digitar direto na tela para pesquisar, sem precisar clicar
    // antes na barra de busca — qualquer tecla "imprimível" (letras,
    // números, acentos) foca a barra e já entra com o caractere digitado.
    Keys.onPressed: function (event) {
        if (!campoBusca.activeFocus && event.key >= Qt.Key_Space && event.key <= Qt.Key_ydiaeresis) {
            campoBusca.forceActiveFocus();
            campoBusca.text += event.text;
            event.accepted = true;
        }
    }

    // Ler o JSON do cardápio, interpretar e preencher o ListModel roda antes
    // do primeiro pixel se ficar solto em Component.onCompleted — nesta tela
    // isso é a diferença entre o popup de categoria fechar na hora e o app
    // parecer engasgado no clique (ver components/CargaDiferida.qml).
    CargaDiferida {
        id: carga

        tarefa: function() {
            carregarAcai();
        }
    }

    Component.onCompleted: carga.agendar()

    // Modelo base contendo os tamanhos, carregado de data/cardapio/acai.json
    ListModel {
        id: modeloTamanhos
    }

    // Modelo base contendo os adicionais, carregado de data/cardapio/acai.json
    ListModel {
        id: modeloAdicionaisBase
    }

    // Modelo auxiliar para exibir apenas os adicionais filtrados
    ListModel {
        id: modeloFiltrado
    }

    background: Rectangle {
        color: Estilo.global.background
        radius: Estilo.global.radius.xl
    }

    // Layout Principal
    // ===== MEDIDAS DO LAYOUT =====
    // Escolher itens (esquerda) e conferir o pedido (direita) eram 52% e 43%
    // da largura, sempre — o que em tela estreita virava duas colunas
    // apertadas demais para as duas coisas. Abaixo do ponto de virada elas
    // passam a ocupar a largura inteira, uma embaixo da outra, com a rolagem
    // do Flickable dando conta do resto. Mesmo padrão de Pizzas.qml.
    readonly property real larguraUtil: width - Estilo.global.padding.xl * 2
    readonly property real alturaUtil: height - Estilo.global.padding.xl * 2
    readonly property bool empilhado: larguraUtil < 760
    readonly property int larguraColunaEsquerda: empilhado ? larguraUtil : Math.round(larguraUtil * 0.545)
    readonly property int larguraColunaDireita: empilhado ? larguraUtil : larguraUtil - larguraColunaEsquerda - Estilo.global.spacing.xxl
    // Soma dos blocos de altura fixa da coluna direita mais o respiro entre
    // eles; o que sobra vai para a lista do pedido — e é isso que a mantém
    // com altura positiva mesmo numa janela baixa, onde a subtração crua
    // ficava negativa e o painel sumia.
    readonly property int alturaBlocosDireita: 180 + 60 + 42 + 65 + 46 + Estilo.global.spacing.lg * 5
    readonly property int alturaColunaDireita: empilhado ? alturaBlocosDireita + 180 : Math.max(alturaBlocosDireita + 120, alturaUtil)
    readonly property int alturaColunaEsquerda: empilhado ? Math.max(320, Math.round(alturaUtil * 0.7)) : alturaUtil

    // Layout Principal
    // Rola quando as duas colunas passam a ficar empilhadas (e, mesmo lado a
    // lado, quando a janela é baixa demais para a coluna direita inteira).
    Flickable {
        anchors.fill: parent
        anchors.margins: Estilo.global.padding.xl
        clip: true
        contentWidth: width
        contentHeight: Math.max(height, gradePrincipal.implicitHeight)
        boundsBehavior: Flickable.StopAtBounds

        ScrollBar.vertical: ScrollBar {
            policy: ScrollBar.AsNeeded
        }

        GridLayout {
            id: gradePrincipal

            width: parent.width
            columns: telaAcai.empilhado ? 1 : 2
            columnSpacing: Estilo.global.spacing.xxl
            rowSpacing: Estilo.global.spacing.xxl

            // ================= COLUNA DA ESQUERDA (Lista, Tamanho e Pesquisa) =================
            Column {
                Layout.preferredWidth: telaAcai.larguraColunaEsquerda
                Layout.preferredHeight: telaAcai.alturaColunaEsquerda
                Layout.alignment: Qt.AlignTop
                spacing: Estilo.global.spacing.lg

                Row {
                    spacing: Estilo.global.spacing.sm
                    Icone { nome: "fa6s.ice-cream"; cor: Estilo.category.acai.base; tamanho: Estilo.global.fontSize.title; anchors.verticalCenter: parent.verticalCenter }
                    Text {
                        text: "Monte o Copo de Açaí"
                        font.pixelSize: Estilo.global.fontSize.title
                        font.family: Estilo.global.fontFamily.title
                        color: Estilo.category.acai.base
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }

                Text {
                    text: totalAdicionaisAtual === 0 ? "Copo sem adicionais" : totalAdicionaisAtual + (totalAdicionaisAtual === 1 ? " adicional no copo atual" : " adicionais no copo atual")
                    font.pixelSize: Estilo.global.fontSize.lg
                    color: totalAdicionaisAtual > 0 ? Estilo.category.acai.pressed : Estilo.global.textSecondary
                    font.bold: totalAdicionaisAtual > 0
                }

                // BARRA DE PESQUISA
                Search {
                    id: campoBusca

                    width: parent.width
                    corDestaque: Estilo.category.acai.base
                    placeholderText: "Pesquisar adicional (ex: nutella, granola)..."
                    onTextChanged: {
                        filtrarAdicionais(text);
                        // Cada busca recomeça o destaque no primeiro resultado:
                        // é nele que o atendente está de olho.
                        listaAdicionaisView.currentIndex = modeloFiltrado.count > 0 ? 0 : -1;
                    }
                    // As setas andam pela lista sem tirar o foco da busca.
                    Keys.onDownPressed: telaAcai.moverDestaque(1)
                    Keys.onUpPressed: telaAcai.moverDestaque(-1)
                    // Enter com um só resultado na busca já adiciona esse
                    // adicional (mesmo efeito do botão "+") e limpa a busca.
                    // Enter escolhe o adicional destacado — que começa no
                    // primeiro resultado, o mais próximo do que foi digitado, e
                    // anda com as setas. Antes só agia com um único resultado.
                    onAccepted: {
                        if (modeloFiltrado.count === 0)
                            return ;
                        telaAcai.adicionarDestacado();
                        campoBusca.text = "";
                    }
                }

                // SELEÇÃO DE TAMANHO (3 Opções Exclusivas com fallback para 300 ML)
                Rectangle {
                    width: parent.width
                    height: 50
                    color: Estilo.global.surface
                    radius: Estilo.global.radius.md
                    border.color: Estilo.global.border

                    Row {
                        id: linhaTamanhos

                        // Ancorado às bordas (e não centralizado por conteúdo):
                        // a soma dos três CheckBox com o preço embutido no texto
                        // passa da largura desta coluna em telas menores, e o
                        // conteúdo vazava para fora do cartão dos dois lados —
                        // o rótulo "Tamanho:" saía cortado à esquerda e o
                        // "700 ML" à direita. Aqui a régua é a largura real
                        // disponível, e cada opção fica com uma fatia igual.
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.leftMargin: 12
                        anchors.rightMargin: 12
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: Estilo.global.spacing.lg

                        readonly property real larguraOpcao: (width - rotuloTamanho.width - (spacing * 3)) / 3

                        Text {
                            id: rotuloTamanho

                            text: "Tamanho:"
                            font.pixelSize: Estilo.global.fontSize.lg
                            font.bold: true
                            color: Estilo.global.text
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        // --- CHECKBOX 300 ML ---
                        CheckBox {
                            id: chk300

                            text: "300 ML (R$ " + precoTamanho("300 ML").toFixed(2).replace(".", ",") + ")"
                            checked: tamanhoSelecionado === "300 ML"
                            width: linhaTamanhos.larguraOpcao
                            anchors.verticalCenter: parent.verticalCenter
                            onClicked: {
                                tamanhoSelecionado = "300 ML";
                            }

                            contentItem: Text {
                                text: chk300.text
                                font.pixelSize: Estilo.global.fontSize.lg
                                font.bold: true
                                color: Estilo.global.text
                                leftPadding: chk300.indicator.width + chk300.spacing
                                verticalAlignment: Text.AlignVCenter
                                // A largura da opção vem da coluna (ver
                                // linhaTamanhos.larguraOpcao), então em tela
                                // apertada o rótulo encolhe até o mínimo antes
                                // de recorrer às reticências — nunca vaza.
                                fontSizeMode: Text.HorizontalFit
                                minimumPixelSize: 9
                                elide: Text.ElideRight
                            }

                            indicator: Rectangle {
                                implicitWidth: 20
                                implicitHeight: 20
                                x: chk300.leftPadding
                                y: parent.height / 2 - height / 2
                                radius: Estilo.global.radius.xs
                                border.color: chk300.checked ? Estilo.category.acai.base : Estilo.global.textDisabled
                                border.width: Estilo.global.borderWidth.thick
                                color: chk300.checked ? Estilo.category.acai.base : "transparent"

                                Icone {
                                    nome: "fa6s.check"
                                    cor: Estilo.global.textOnAccent
                                    tamanho: 12
                                    anchors.centerIn: parent
                                    visible: chk300.checked
                                }
                            }
                        }

                        // --- CHECKBOX 500 ML ---
                        CheckBox {
                            id: chk500

                            text: "500 ML (R$ " + precoTamanho("500 ML").toFixed(2).replace(".", ",") + ")"
                            checked: tamanhoSelecionado === "500 ML"
                            width: linhaTamanhos.larguraOpcao
                            anchors.verticalCenter: parent.verticalCenter
                            onClicked: {
                                tamanhoSelecionado = "500 ML";
                            }

                            contentItem: Text {
                                text: chk500.text
                                font.pixelSize: Estilo.global.fontSize.lg
                                font.bold: true
                                color: Estilo.global.text
                                leftPadding: chk500.indicator.width + chk500.spacing
                                verticalAlignment: Text.AlignVCenter
                                // A largura da opção vem da coluna (ver
                                // linhaTamanhos.larguraOpcao), então em tela
                                // apertada o rótulo encolhe até o mínimo antes
                                // de recorrer às reticências — nunca vaza.
                                fontSizeMode: Text.HorizontalFit
                                minimumPixelSize: 9
                                elide: Text.ElideRight
                            }

                            indicator: Rectangle {
                                implicitWidth: 20
                                implicitHeight: 20
                                x: chk500.leftPadding
                                y: parent.height / 2 - height / 2
                                radius: Estilo.global.radius.xs
                                border.color: chk500.checked ? Estilo.category.acai.base : Estilo.global.textDisabled
                                border.width: Estilo.global.borderWidth.thick
                                color: chk500.checked ? Estilo.category.acai.base : "transparent"

                                Icone {
                                    nome: "fa6s.check"
                                    cor: Estilo.global.textOnAccent
                                    tamanho: 12
                                    anchors.centerIn: parent
                                    visible: chk500.checked
                                }
                            }
                        }

                        // --- CHECKBOX 700 ML ---
                        CheckBox {
                            id: chk700

                            text: "700 ML (R$ " + precoTamanho("700 ML").toFixed(2).replace(".", ",") + ")"
                            checked: tamanhoSelecionado === "700 ML"
                            width: linhaTamanhos.larguraOpcao
                            anchors.verticalCenter: parent.verticalCenter
                            onClicked: {
                                tamanhoSelecionado = "700 ML";
                            }

                            contentItem: Text {
                                text: chk700.text
                                font.pixelSize: Estilo.global.fontSize.lg
                                font.bold: true
                                color: Estilo.global.text
                                leftPadding: chk700.indicator.width + chk700.spacing
                                verticalAlignment: Text.AlignVCenter
                                // A largura da opção vem da coluna (ver
                                // linhaTamanhos.larguraOpcao), então em tela
                                // apertada o rótulo encolhe até o mínimo antes
                                // de recorrer às reticências — nunca vaza.
                                fontSizeMode: Text.HorizontalFit
                                minimumPixelSize: 9
                                elide: Text.ElideRight
                            }

                            indicator: Rectangle {
                                implicitWidth: 20
                                implicitHeight: 20
                                x: chk700.leftPadding
                                y: parent.height / 2 - height / 2
                                radius: Estilo.global.radius.xs
                                border.color: chk700.checked ? Estilo.category.acai.base : Estilo.global.textDisabled
                                border.width: Estilo.global.borderWidth.thick
                                color: chk700.checked ? Estilo.category.acai.base : "transparent"

                                Icone {
                                    nome: "fa6s.check"
                                    cor: Estilo.global.textOnAccent
                                    tamanho: 12
                                    anchors.centerIn: parent
                                    visible: chk700.checked
                                }
                            }
                        }
                    }
                }

                ListView {
                    id: listaAdicionaisView

                    width: parent.width
                    // O desconto é o que cabeçalho/busca/filtros ocupam acima
                    // dela; o piso evita que a lista suma numa janela baixa.
                    height: Math.max(160, parent.height - 225)
                    model: modeloFiltrado
                    spacing: Estilo.global.spacing.sm
                    clip: true
                    // Só o destaque do teclado: o realce visual mora no
                    // delegate (a lista não tem foco, quem tem é a busca).
                    currentIndex: -1
                    highlightFollowsCurrentItem: false

                    ScrollBar.vertical: ScrollBar {
                        policy: ScrollBar.AlwaysOn
                        active: true
                    }

                    // Cada adicional tem um contador próprio (+ / -), permitindo
                    // atribuí-lo ao mesmo copo mais de uma vez (ex: 2x Nutella)
                    // sem reabrir esta tela — mesmo padrão de Bebidas.qml.
                    delegate: Rectangle {
                        id: itemRow

                        property int quantidade: quantidadeAdicionalAtual(model.nome)
                        // O item que as setas apontam e que o Enter escolhe.
                        readonly property bool destacado: index === listaAdicionaisView.currentIndex

                        width: listaAdicionaisView.width - (listaAdicionaisView.ScrollBar.vertical.visible ? listaAdicionaisView.ScrollBar.vertical.width : 0)
                        height: 52
                        radius: Estilo.global.radius.md
                        color: quantidade > 0 ? Estilo.category.acai.soft : (destacado ? Estilo.global.surfaceHover : Estilo.global.surface)
                        border.color: destacado ? Estilo.category.acai.pressed : (quantidade > 0 ? Estilo.category.acai.base : Estilo.global.border)
                        border.width: (destacado || quantidade > 0) ? 2 : 1

                        Row {
                            anchors.left: parent.left
                            anchors.leftMargin: 14
                            anchors.right: controles.left
                            anchors.rightMargin: 10
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: Estilo.global.spacing.md

                            Text {
                                text: model.nome
                                font.pixelSize: Estilo.global.fontSize.lg
                                font.bold: true
                                color: Estilo.global.text
                                width: parent.width - 90
                                elide: Text.ElideRight
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            Text {
                                text: "R$ " + model.valor
                                font.pixelSize: Estilo.global.fontSize.lg
                                color: Estilo.action.confirm.base
                                font.bold: true
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }

                        Row {
                            id: controles

                            anchors.right: parent.right
                            anchors.rightMargin: 10
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: Estilo.global.spacing.xs

                            Button {
                                width: 26
                                height: 26
                                padding: 0
                                visible: itemRow.quantidade > 0
                                onClicked: removerAdicionalAtual(model.nome)

                                contentItem: Text {
                                    text: "−"
                                    color: Estilo.global.surface
                                    font.family: Estilo.global.fontFamily.title
                                    horizontalAlignment: Text.AlignHCenter
                                    verticalAlignment: Text.AlignVCenter
                                }

                                background: Rectangle {
                                    radius: Estilo.global.radius.pill
                                    color: parent.down ? Estilo.action.danger.pressed : (parent.hovered ? Estilo.action.danger.hover : Estilo.action.danger.base)
                                }
                            }

                            Text {
                                text: itemRow.quantidade
                                visible: itemRow.quantidade > 0
                                font.bold: true
                                font.pixelSize: Estilo.global.fontSize.lg
                                color: Estilo.global.text
                                width: 16
                                horizontalAlignment: Text.AlignHCenter
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            Button {
                                width: 26
                                height: 26
                                padding: 0
                                onClicked: adicionarAdicionalAtual(model.nome, parseValor(model.valor))

                                contentItem: Text {
                                    text: "+"
                                    color: Estilo.global.surface
                                    font.family: Estilo.global.fontFamily.title
                                    horizontalAlignment: Text.AlignHCenter
                                    verticalAlignment: Text.AlignVCenter
                                }

                                background: Rectangle {
                                    radius: Estilo.global.radius.pill
                                    color: parent.down ? Estilo.category.acai.pressed : (parent.hovered ? Estilo.category.acai.hover : Estilo.category.acai.base)
                                }
                            }
                        }
                    }
                }
            }

            // ================= COLUNA DA DIREITA (Visualização, Legenda e Total) =================
            Column {
                Layout.preferredWidth: telaAcai.larguraColunaDireita
                Layout.preferredHeight: telaAcai.alturaColunaDireita
                Layout.alignment: Qt.AlignTop
                spacing: Estilo.global.spacing.lg

                // 1. Painel Visual
                Rectangle {
                    width: parent.width
                    height: 180
                    color: Estilo.global.surface
                    radius: Estilo.global.radius.lg
                    border.color: Estilo.global.borderCard

                    Column {
                        anchors.centerIn: parent
                        spacing: Estilo.global.spacing.md

                        Icone {
                            nome: "fa6s.ice-cream"
                            cor: Estilo.category.acai.base
                            tamanho: 80
                            anchors.horizontalCenter: parent.horizontalCenter
                            opacity: coposMontados.length > 0 ? 1 : Estilo.global.opacity.muted
                        }

                        Text {
                            text: coposMontados.length === 0 ? "Nenhum copo adicionado" : (coposMontados.length === 1 ? ("Açaí " + coposMontados[0].tamanho) : coposMontados.length + " copos adicionados")
                            font.pixelSize: Estilo.global.fontSize.lg
                            font.bold: true
                            color: Estilo.global.text
                            anchors.horizontalCenter: parent.horizontalCenter
                        }
                    }
                }

                // 2. Resumo do copo em montagem
                Rectangle {
                    width: parent.width
                    height: 60
                    color: Estilo.global.surface
                    radius: Estilo.global.radius.lg
                    border.color: Estilo.global.borderCard

                    Column {
                        anchors.centerIn: parent
                        spacing: 2
                        width: parent.width - 20

                        Text {
                            text: "COPO ATUAL — " + tamanhoSelecionado
                            font.pixelSize: Estilo.global.fontSize.xs
                            font.bold: true
                            color: Estilo.global.textSecondary
                        }

                        Text {
                            text: (totalAdicionaisAtual === 0 ? "Sem adicionais" : totalAdicionaisAtual + " adicional(is)") + " · R$ " + valorPreviaCopoAtual().toFixed(2).replace(".", ",")
                            font.pixelSize: Estilo.global.fontSize.lg
                            font.bold: true
                            color: Estilo.category.acai.base
                        }
                    }
                }

                // 3. Botão para fechar o copo atual e começar o próximo, sem
                // sair desta tela — é isso que permite montar mais de um copo
                // de uma vez.
                Button {
                    id: btnAdicionarCopo

                    width: parent.width
                    height: 42
                    onClicked: adicionarCopoAtual()

                    contentItem: Row {
                        spacing: Estilo.global.spacing.xs
                        anchors.centerIn: parent

                        Icone {
                            nome: "fa6s.plus"
                            cor: Estilo.global.textOnAccent
                            tamanho: 14
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        Text {
                            text: "Adicionar Copo (" + tamanhoSelecionado + ")"
                            font.pixelSize: Estilo.global.fontSize.lg
                            font.family: Estilo.global.fontFamily.title
                            color: Estilo.global.surface
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    background: Rectangle {
                        radius: Estilo.global.radius.pill
                        color: btnAdicionarCopo.down ? Estilo.action.confirm.pressed : (btnAdicionarCopo.hovered ? Estilo.action.confirm.hover : Estilo.action.confirm.base)
                        border.color: Estilo.action.confirm.border
                        border.width: Estilo.global.borderWidth.hairline
                    }
                }

                // 4. Copos já adicionados ao pedido — cada um pode ser removido
                // individualmente antes de confirmar.
                Rectangle {
                    width: parent.width
                    // O que sobra da coluna depois dos blocos de altura fixa
                    // (ver telaAcai.alturaBlocosDireita).
                    height: Math.max(120, parent.height - telaAcai.alturaBlocosDireita)
                    color: Estilo.global.surface
                    radius: Estilo.global.radius.lg
                    border.color: Estilo.global.borderCard
                    clip: true

                    Column {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: Estilo.global.spacing.xs

                        Text {
                            text: "AÇAÍ ADICIONADOS"
                            font.pixelSize: Estilo.global.fontSize.xs
                            font.bold: true
                            color: Estilo.global.textSecondary
                        }

                        Text {
                            text: "Nenhum copo adicionado ainda"
                            font.pixelSize: Estilo.global.fontSize.md
                            color: Estilo.global.textDisabled
                            font.italic: true
                            visible: coposMontados.length === 0
                        }

                        Flickable {
                            width: parent.width
                            height: parent.height - 24
                            clip: true
                            contentHeight: colunaCoposMontados.height
                            visible: coposMontados.length > 0
                            boundsBehavior: Flickable.StopAtBounds

                            ScrollBar.vertical: ScrollBar {
                                policy: ScrollBar.AsNeeded
                            }

                            Column {
                                id: colunaCoposMontados

                                width: parent.width
                                spacing: Estilo.global.spacing.xs

                                Repeater {
                                    model: coposMontados

                                    // Badge do tamanho e adicionais ficam à esquerda; valor e botão
                                    // de remover são ancorados na borda direita do cartão (posição
                                    // fixa) — mesmo padrão usado em Pizzas.qml/Lanches.qml.
                                    Rectangle {
                                        id: itemCopoMontado

                                        width: colunaCoposMontados.width
                                        height: 40
                                        radius: Estilo.global.radius.md
                                        color: Estilo.global.background
                                        border.color: Estilo.global.borderCard
                                        clip: true

                                        Rectangle {
                                            id: badgeTamanhoCopoMontado

                                            radius: Estilo.global.radius.sm
                                            width: textoBadgeTamanho.implicitWidth + 14
                                            height: textoBadgeTamanho.implicitHeight + 6
                                            color: Estilo.category.acai.base
                                            anchors.left: parent.left
                                            anchors.leftMargin: 8
                                            anchors.verticalCenter: parent.verticalCenter

                                            Text {
                                                id: textoBadgeTamanho

                                                text: modelData.tamanho
                                                color: Estilo.global.surface
                                                font.bold: true
                                                font.pixelSize: Estilo.global.fontSize.xs
                                                anchors.centerIn: parent
                                            }
                                        }

                                        // Remove só este copo montado.
                                        Button {
                                            id: btnRemoverCopoMontado

                                            width: 22
                                            height: 22
                                            padding: 0
                                            anchors.right: parent.right
                                            anchors.rightMargin: 8
                                            anchors.verticalCenter: parent.verticalCenter
                                            onClicked: removerCopoMontado(index)

                                            contentItem: Text {
                                                text: "×"
                                                color: Estilo.global.surface
                                                font.family: Estilo.global.fontFamily.title
                                                horizontalAlignment: Text.AlignHCenter
                                                verticalAlignment: Text.AlignVCenter
                                            }

                                            background: Rectangle {
                                                radius: Estilo.global.radius.pill
                                                color: parent.down ? Estilo.action.danger.pressed : (parent.hovered ? Estilo.action.danger.hover : Estilo.action.danger.base)
                                            }
                                        }

                                        Text {
                                            id: textoValorCopoMontado

                                            text: "R$ " + valorFinalCopo(modelData).toFixed(2).replace(".", ",")
                                            font.pixelSize: Estilo.global.fontSize.sm
                                            color: Estilo.global.textSecondary
                                            anchors.right: btnRemoverCopoMontado.left
                                            anchors.rightMargin: 8
                                            anchors.verticalCenter: parent.verticalCenter
                                        }

                                        Text {
                                            text: "Açaí " + modelData.tamanho + resumoAdicionaisCopo(modelData)
                                            font.pixelSize: Estilo.global.fontSize.md
                                            font.bold: true
                                            color: Estilo.global.text
                                            anchors.left: badgeTamanhoCopoMontado.right
                                            anchors.leftMargin: 8
                                            anchors.right: textoValorCopoMontado.left
                                            anchors.rightMargin: 8
                                            anchors.verticalCenter: parent.verticalCenter
                                            elide: Text.ElideRight
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                // 5. Valor Total
                Rectangle {
                    width: parent.width
                    height: 65
                    color: Estilo.global.text
                    radius: Estilo.global.radius.lg

                    Column {
                        anchors.centerIn: parent
                        spacing: 2

                        Text {
                            text: "VALOR TOTAL DO PEDIDO"
                            color: Estilo.global.textDisabled
                            font.pixelSize: Estilo.global.fontSize.xs
                            font.bold: true
                            anchors.horizontalCenter: parent.horizontalCenter
                        }

                        Text {
                            text: "R$ " + valorTotalPedido.toFixed(2).replace(".", ",")
                            color: Estilo.action.confirm.hover
                            font.pixelSize: Estilo.global.fontSize.xxl
                            font.bold: true
                            anchors.horizontalCenter: parent.horizontalCenter
                        }
                    }
                }

                // 6. Botões de Ação
                Row {
                    width: parent.width
                    spacing: Estilo.global.spacing.lg

                    // BOTÃO VOLTAR
                    Button {
                        id: btnVoltar

                        width: (parent.width - parent.spacing) / 2
                        height: 46
                        onClicked: pilha.pop()

                        contentItem: Text {
                            text: "Voltar"
                            font.pixelSize: Estilo.global.fontSize.xl
                            font.family: Estilo.global.fontFamily.title
                            color: Estilo.global.surface
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }

                        background: Rectangle {
                            radius: Estilo.global.radius.pill
                            color: btnVoltar.down ? Estilo.action.back.pressed : (btnVoltar.hovered ? Estilo.action.back.hover : Estilo.action.danger.base)
                            border.color: Estilo.action.back.pressed
                            border.width: Estilo.global.borderWidth.hairline
                        }
                    }

                    // BOTÃO CONFIRMAR
                    Button {
                        id: btnConfirmar

                        width: (parent.width - parent.spacing) / 2
                        height: 46
                        enabled: telaAcai.podeConfirmar
                        onClicked: telaAcai.confirmarPedido()

                        contentItem: Text {
                            text: "Confirmar"
                            font.pixelSize: Estilo.global.fontSize.xl
                            font.family: Estilo.global.fontFamily.title
                            color: Estilo.global.surface
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            opacity: btnConfirmar.enabled ? 1 : Estilo.global.opacity.subtle
                        }

                        background: Rectangle {
                            radius: Estilo.global.radius.pill
                            color: !btnConfirmar.enabled ? Estilo.global.surfaceDisabled : (btnConfirmar.down ? Estilo.category.acai.pressed : (btnConfirmar.hovered ? Estilo.category.acai.hover : Estilo.category.acai.base))
                            border.color: !btnConfirmar.enabled ? Estilo.global.surfaceDisabled : Estilo.category.acai.pressed
                            border.width: Estilo.global.borderWidth.hairline
                        }
                    }
                }
            }
        }

    }
}

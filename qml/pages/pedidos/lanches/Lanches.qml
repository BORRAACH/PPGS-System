import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import estilo 1.0
import "../../../components"
import "../../../components/Texto.js" as Texto
import "../../../components/BuscaAproximada.js" as BuscaAproximada
import "../MontagemItem.js" as Montagem

Page {
    id: telaLanches

    focus: true
    // "focus: true" sozinho não é suficiente: StackView assume o controle do
    // foco ao trocar de página, então é preciso pedir foco de novo quando
    // esta página vira a atual (senão digitar sem clicar antes não funciona).
    StackView.onActivated: forceActiveFocus()

    property var onPedidoSelecionado: null
    property var pilha: null
    // Lista para guardar os lanches selecionados — ao contrário de antes,
    // agora é possível selecionar mais de um lanche simultaneamente. Cada
    // lanche selecionado vira uma linha de pedido separada em Balcao/Entrega,
    // com o tipo de pão escolhido gravado na observação.
    property var selecionados: []
    // Lanche aguardando a escolha do pão no popup (nome + valorNum). null
    // quando nenhum popup de pão está em andamento.
    property var paoPendente: null
    // Tipos de pão disponíveis para qualquer lanche. "chave" indica o papel
    // (role) do modeloLanches/modeloFiltrado/paoPendente onde está o preço
    // daquele pão para o lanche em questão — cada pão tem seu próprio valor,
    // vindo direto de lanches.json (valor.pao_hamburguer/pao_frances/pao_baby).
    readonly property var tiposPao: [
        {
            "nome": "Pão de Hambúrguer",
            "icone": "fa6s.burger",
            "cor": Estilo.bread.hamburguer,
            // Pão padrão do lanche: não aparece no nome do pedido.
            "resumo": "",
            "chave": "valorHamburguer"
        },
        {
            "nome": "Pão Francês",
            "icone": "fa6s.bread-slice",
            "cor": Estilo.bread.frances,
            "resumo": "frances",
            "chave": "valorFrances"
        },
        {
            "nome": "Pão Baby",
            "icone": "fa6s.bread-slice",
            "cor": Estilo.bread.baby,
            "resumo": "baby",
            "chave": "valorBaby"
        }
    ]
    // Propriedade computada para o valor somado de todos os lanches selecionados
    readonly property real valorAtual: {
        var soma = 0;
        for (var i = 0; i < selecionados.length; i++) {
            soma += valorFinalLanche(selecionados[i]);
        }
        return soma;
    }

    // Soma do valor de todos os adicionais atribuídos a um lanche
    // selecionado — usado no total do pedido e no cartão da pré-comanda.
    function valorExtrasLanche(item) {
        var adicionais = item.adicionais || [];
        var soma = 0;
        for (var i = 0; i < adicionais.length; i++) {
            soma += adicionais[i].valorNum;
        }
        return soma;
    }

    function valorFinalLanche(item) {
        return item.valorNum + valorExtrasLanche(item);
    }

    // Resumo textual dos adicionais de um lanche, anexado ao nome dele no
    // cartão da pré-comanda (mesmo padrão de resumoExtrasPizza em
    // Pizzas.qml).
    function resumoAdicionaisLanche(item) {
        var adicionais = item.adicionais || [];
        if (adicionais.length === 0)
            return "";
        return " — " + adicionais.map(function (a) {
            return "+ " + a.nome;
        }).join(", ");
    }

    // Chamada pelo PopupAdicionaisLanches ao concluir a escolha — sempre
    // reconstrói o item e reatribui selecionados (em vez de mutar o
    // array/objeto in-place), porque QML só percebe a mudança de uma
    // "property var" quando ela é reatribuída, não quando seu conteúdo é
    // alterado por dentro.
    function atribuirAdicionalLanche(indice, adicional) {
        if (indice < 0 || indice >= selecionados.length)
            return;

        var lista = selecionados.slice();
        var atual = lista[indice];
        var adicionaisNovos = (atual.adicionais || []).slice();
        adicionaisNovos.push({
            "nome": adicional.nome,
            "valorNum": adicional.valorNum
        });
        lista[indice] = {
            "nome": atual.nome,
            "valorNum": atual.valorNum,
            "paoTipo": atual.paoTipo,
            "adicionais": adicionaisNovos
        };
        selecionados = lista;
    }

    // Cor do badge de um tipo de pão, usada na pré-comanda
    function corPao(nomePao) {
        for (var i = 0; i < tiposPao.length; i++) {
            if (tiposPao[i].nome === nomePao)
                return tiposPao[i].cor;
        }
        return Estilo.global.textSecondary;
    }

    // Resumo do tipo de pão para anexar ao nome do pedido (ex: "frances",
    // "baby"). Vazio para o pão de hambúrguer, que é o padrão implícito e
    // não precisa ser destacado no nome.
    function resumoPao(nomePao) {
        for (var i = 0; i < tiposPao.length; i++) {
            if (tiposPao[i].nome === nomePao)
                return tiposPao[i].resumo;
        }
        return "";
    }

    // Nome do papel (role) em que o preço daquele pão está guardado
    // (modeloLanches/modeloFiltrado/paoPendente), ex: "valorFrances".
    function chavePao(nomePao) {
        for (var i = 0; i < tiposPao.length; i++) {
            if (tiposPao[i].nome === nomePao)
                return tiposPao[i].chave;
        }
        return "valorHamburguer";
    }

    // Confirma o pão escolhido no popup para o lanche pendente e o adiciona
    // à lista de selecionados. O preço só é conhecido agora, pois cada pão
    // tem seu próprio valor (paoPendente carrega os 3 preços do lanche).
    // Chamado pelos botões de popupPao.
    function confirmarPao(nomePao) {
        if (!paoPendente)
            return ;

        selecionados = selecionados.concat([{
            "nome": paoPendente.nome,
            "valorNum": parseValor(paoPendente[chavePao(nomePao)]),
            "paoTipo": nomePao,
            "adicionais": []
        }]);
        paoPendente = null;
        popupPao.close();
    }

    function carregarLanches() {
        var xhr = new XMLHttpRequest();
        xhr.open("GET", Qt.resolvedUrl(raizDados + "data/cardapio/lanches.json"));
        xhr.onreadystatechange = function() {
            if (xhr.readyState === XMLHttpRequest.DONE) {
                if (xhr.status === 200 || xhr.status === 0) {
                    try {
                        var dados = JSON.parse(xhr.responseText);
                        modeloLanches.clear();
                        for (var i = 0; i < dados.length; i++) {
                            // O preço de cada pão vem direto do JSON (valor.pao_hamburguer/
                            // pao_frances/pao_baby) — achatado aqui em papéis (roles)
                            // separados, já que o ListModel não lida bem com objetos
                            // aninhados dentro de bindings do QML.
                            modeloLanches.append({
                                "nome": dados[i].nome,
                                "ingredientes": dados[i].ingredientes,
                                "valorHamburguer": dados[i].valor.pao_hamburguer,
                                "valorFrances": dados[i].valor.pao_frances,
                                "valorBaby": dados[i].valor.pao_baby
                            });
                        }
                        console.log("Lanches carregados:", modeloLanches.count);
                        filtrarLanches("");
                    } catch (e) {
                        console.error("Erro ao interpretar JSON:", e);
                    }
                } else {
                    console.error("Erro ao carregar lanches.json, status:", xhr.status);
                }
            }
        };
        xhr.send();
    }

    function filtrarLanches(texto) {
        modeloFiltrado.clear();
        var busca = texto ? Texto.normalizar(texto.trim()) : "";
        var resultados = [];
        // Os que não casaram, guardados para a busca aproximada (ver abaixo).
        var aproximaveis = [];
        for (var i = 0; i < modeloLanches.count; i++) {
            var item = modeloLanches.get(i);
            var nomeLower = Texto.normalizar(item.nome);
            var casa = busca === "" || nomeLower.indexOf(busca) !== -1;
            (casa ? resultados : aproximaveis).push({
                "nome": item.nome,
                "valorHamburguer": item.valorHamburguer,
                "valorFrances": item.valorFrances,
                "valorBaby": item.valorBaby,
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
            resultados.sort(function(a, b) {
                if (a.prioridade !== b.prioridade)
                    return a.prioridade - b.prioridade;

                return a.nome.localeCompare(b.nome);
            });
        }
        for (var j = 0; j < resultados.length; j++) {
            modeloFiltrado.append({
                "nome": resultados[j].nome,
                "valorHamburguer": resultados[j].valorHamburguer,
                "valorFrances": resultados[j].valorFrances,
                "valorBaby": resultados[j].valorBaby
            });
        }
    }

    function parseValor(strValor) {
        return parseFloat(strValor.replace(",", "."));
    }

    // Quantas unidades de um lanche (de qualquer tipo de pão) já foram
    // selecionadas — usado só para o indicador visual da lista, já que o
    // mesmo lanche pode ser escolhido várias vezes (inclusive com pães
    // diferentes em cada unidade).
    function quantidadeDe(nome) {
        var quantidade = 0;
        for (var i = 0; i < selecionados.length; i++) {
            if (selecionados[i].nome === nome)
                quantidade++;
        }
        return quantidade;
    }

    // Remove uma unidade específica (por índice) da pré-comanda — precisa
    // ser por índice, e não por nome, pois duas unidades do mesmo lanche
    // podem ter pães diferentes.
    function removerIndice(indice) {
        var lista = selecionados.slice();
        lista.splice(indice, 1);
        selecionados = lista;
    }

    // O item destacado, o texto da busca e o popup do pão, para fora da página
    // (usados pela verificação sem tela dos atalhos).
    readonly property int indiceDestacado: listaLanchesView.currentIndex
    property bool focoNaBusca: false
    onFocoNaBuscaChanged: { if (focoNaBusca) campoBusca.forceActiveFocus(); }
    property alias textoBusca: campoBusca.text
    readonly property bool popupPaoAberto: popupPao.visible

    // Escolhe o lanche destacado na lista (ver listaLanchesView.currentIndex)
    // — o alvo do Ctrl+Shift+Enter. Abre o popup do pão, como o clique: o
    // preço do lanche depende do pão, então não há como adicionar sem ele.
    function adicionarDestacado() {
        var indice = listaLanchesView.currentIndex;
        if (indice < 0 || indice >= modeloFiltrado.count)
            return ;
        var item = modeloFiltrado.get(indice);
        paoPendente = {
            "nome": item.nome,
            "valorHamburguer": item.valorHamburguer,
            "valorFrances": item.valorFrances,
            "valorBaby": item.valorBaby
        };
        popupPao.open();
    }

    // Move o destaque na lista (setas do campo de busca), sem tirar o foco de
    // onde se digita.
    function moverDestaque(passo) {
        if (modeloFiltrado.count === 0)
            return ;
        var destino = listaLanchesView.currentIndex + passo;
        listaLanchesView.currentIndex = Math.max(0, Math.min(modeloFiltrado.count - 1, destino));
        listaLanchesView.positionViewAtIndex(listaLanchesView.currentIndex, ListView.Contain);
    }

    // Há o que confirmar. Vale tanto para o botão quanto para o Ctrl+Enter, e
    // por isso mora aqui e não no "enabled" do botão — duas cópias
    // divergiriam, e o atalho passaria a lançar um pedido que o botão recusa.
    readonly property bool podeConfirmar: selecionados.length > 0

    // Envia sempre um array de itens — mesmo com 1 lanche selecionado — para
    // que Balcao/Entrega tratem todos os casos (1 ou mais lanches) da mesma
    // forma. O pão escolhido vai anexado ao nome do pedido (ex: "Hambúrguer
    // ( frances )"), não na observação. O pão de hambúrguer é o padrão e não
    // aparece no nome.
    //
    // A montagem do nome/valor mora em ../MontagemItem.js (ver o comentário
    // equivalente em pizzas/Pizzas.qml). A tradução do tipo de pão para o
    // sufixo do nome fica aqui porque a tabela `tiposPao` é local desta tela.
    //
    // Chamada pelo botão Confirmar e pelo Ctrl+Enter.
    function confirmarPedido() {
        if (selecionados.length === 0)
            return;

        var itens = selecionados.map(function (item) {
            return Montagem.montarLanche({
                "nome": item.nome,
                "resumoPao": resumoPao(item.paoTipo),
                "valorNum": item.valorNum,
                "adicionais": item.adicionais || []
            });
        });
        if (typeof onPedidoSelecionado === "function")
            onPedidoSelecionado(itens);
        pilha.pop(null);
    }

    // --- CTRL+ENTER: CONFIRMAR ---
    // Um Shortcut, e não o Keys.onPressed abaixo: o foco quase sempre está
    // dentro da barra de busca (é para lá que qualquer tecla imprimível o
    // manda), e daí o evento nunca chegaria à página. O atalho vale enquanto
    // esta página está na tela — "visible" cai sozinho quando a pilha empurra
    // outra página por cima ou quando o Balcão/Entrega/Salão sai de cena.
    //
    // Com o popup do pão ou o de adicionais aberto ele fica quieto: ali o
    // atendente está no meio de outra escolha, e confirmar levaria o lanche
    // embora sem o que ele estava justamente escolhendo.
    //
    // autoRepeat desligado porque isto é irreversível: pop(null) é animado,
    // então a página continua visível por alguns quadros, e a repetição do
    // teclado lançaria o mesmo pedido duas vezes.
    Shortcut {
        // "Ctrl+Enter" é o Enter do teclado numérico; "Ctrl+Return", o da
        // tecla grande. Quem digita valores usa o numérico o tempo todo.
        sequences: ["Ctrl+Return", "Ctrl+Enter"]
        autoRepeat: false
        enabled: telaLanches.visible && telaLanches.podeConfirmar && !popupPao.visible && !popupAdicionaisLanches.visible
        onActivated: telaLanches.confirmarPedido()
    }

    // Ctrl+Shift+Enter: escolhe o lanche destacado na lista (as setas movem o
    // destaque) e abre o popup do pão, como um clique.
    Shortcut {
        sequences: ["Ctrl+Shift+Return", "Ctrl+Shift+Enter"]
        autoRepeat: false
        enabled: telaLanches.visible && !popupPao.visible && !popupAdicionaisLanches.visible
        onActivated: telaLanches.adicionarDestacado()
    }

    // Ctrl+Alt+Left: sai desta tela e volta para o pedido, como o Esc e o
    // Alt esquerdo + ← (ver Keys abaixo) — perguntando antes quando há itens
    // escolhidos, que seriam descartados (ver components/ConfirmarSaidaPedido.qml).
    // Left porque é para onde a seta do botão "Voltar" aponta.
    Shortcut {
        sequence: "Ctrl+Alt+Left"
        autoRepeat: false
        enabled: telaLanches.visible && !popupPao.visible && !popupAdicionaisLanches.visible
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

        pilha: telaLanches.pilha
        temItens: telaLanches.selecionados.length > 0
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
            carregarLanches();
        }
    }

    Component.onCompleted: carga.agendar()

    // Modelo base contendo os lanches, carregado de data/cardapio/lanches.json
    // (caminho absoluto a partir de "raizProjeto", exposto pelo main.py)
    ListModel {
        id: modeloLanches
    }

    // Modelo auxiliar para exibir apenas os itens filtrados
    ListModel {
        id: modeloFiltrado
    }

    // --- POPUP DE ESCOLHA DO PÃO ---
    // Aberto sempre que um lanche é marcado na lista. Cancelar/fechar sem
    // escolher desfaz a seleção (o lanche não entra em "selecionados").
    //
    // Teclado igual ao do popup de categorias (pedidos/Pedido.qml): ↑ ↓ (e
    // ← →, Tab, Shift+Tab) andam pelos pães e pelo Cancelar, Enter ou espaço
    // escolhe. O item em foco cresce 20%, sem animação nenhuma.
    Popup {
        id: popupPao

        // 0..N-1 são os pães, N é o Cancelar.
        property int indiceFoco: 0
        readonly property int totalFocaveis: tiposPao.length + 1
        // Quanto o item em foco cresce. A faixa de cada botão é larga o
        // bastante para ele crescer sem passar da borda do popup.
        readonly property real escalaFoco: 1.2
        readonly property int larguraBotao: 300

        function moverFoco(passo) {
            indiceFoco = (indiceFoco + passo + totalFocaveis) % totalFocaveis;
        }

        function acionar(indice) {
            if (indice < tiposPao.length)
                confirmarPao(tiposPao[indice].nome);
            else
                popupPao.close();
        }

        modal: true
        focus: true
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        padding: Estilo.global.padding.popup
        parent: Overlay.overlay
        anchors.centerIn: parent

        Overlay.modal: Rectangle {
            color: Estilo.global.overlay
        }

        background: Rectangle {
            radius: Estilo.global.radius.xl
            color: Estilo.global.background
            border.color: Estilo.global.borderCard
        }

        onOpened: {
            indiceFoco = 0;
            colunaPao.forceActiveFocus();
        }
        onClosed: {
            paoPendente = null;
        }

        contentItem: Column {
            id: colunaPao

            spacing: 18
            focus: true
            Keys.onPressed: function (event) {
                if (event.key === Qt.Key_Up || event.key === Qt.Key_Left || event.key === Qt.Key_Backtab || (event.key === Qt.Key_Tab && (event.modifiers & Qt.ShiftModifier))) {
                    popupPao.moverFoco(-1);
                    event.accepted = true;
                } else if (event.key === Qt.Key_Down || event.key === Qt.Key_Right || event.key === Qt.Key_Tab) {
                    popupPao.moverFoco(1);
                    event.accepted = true;
                } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter || event.key === Qt.Key_Space) {
                    popupPao.acionar(popupPao.indiceFoco);
                    event.accepted = true;
                }
            }

            Text {
                text: paoPendente ? ("Qual pão para \"" + paoPendente.nome + "\"?") : ""
                font.pixelSize: Estilo.global.fontSize.xxl
                font.bold: true
                color: Estilo.global.text
                wrapMode: Text.WordWrap
                width: 300
                horizontalAlignment: Text.AlignHCenter
                anchors.horizontalCenter: parent.horizontalCenter
            }

            Column {
                spacing: Estilo.global.spacing.md
                width: popupPao.larguraBotao * popupPao.escalaFoco
                anchors.horizontalCenter: parent.horizontalCenter

                Repeater {
                    model: tiposPao

                    // Faixa da largura do botão JÁ crescido, com o botão no
                    // meio: é o que mantém o item em foco dentro do popup. O
                    // em foco fica por cima dos vizinhos.
                    delegate: Item {
                        width: popupPao.larguraBotao * popupPao.escalaFoco
                        height: 46
                        z: btnPao.emFoco ? 1 : 0

                        Button {
                            id: btnPao

                            readonly property bool emFoco: popupPao.indiceFoco === index

                            width: popupPao.larguraBotao
                            height: 46
                            anchors.horizontalCenter: parent.horizontalCenter
                            scale: emFoco ? popupPao.escalaFoco : 1
                            // O foco de teclado é do popup (colunaPao); o botão
                            // não o pega no clique, senão as setas parariam.
                            focusPolicy: Qt.NoFocus
                            onHoveredChanged: {
                                if (hovered)
                                    popupPao.indiceFoco = index;
                            }
                            onClicked: confirmarPao(modelData.nome)

                            // Cada pão tem seu próprio preço (vindo de lanches.json),
                            // por isso o valor aparece junto do botão em vez de só
                            // depois de escolhido.
                            contentItem: Item {
                                anchors.fill: parent
                                anchors.leftMargin: 16
                                anchors.rightMargin: 16

                                Icone {
                                    id: iconePao
                                    nome: modelData.icone
                                    cor: Estilo.global.textOnAccent
                                    tamanho: 15
                                    anchors.left: parent.left
                                    anchors.verticalCenter: parent.verticalCenter
                                }

                                Text {
                                    id: textoPrecoPao

                                    text: paoPendente ? ("R$ " + parseValor(paoPendente[modelData.chave]).toFixed(2).replace(".", ",")) : ""
                                    font.pixelSize: Estilo.global.fontSize.xl
                                    font.family: Estilo.global.fontFamily.title
                                    color: Estilo.global.textOnAccent
                                    anchors.right: parent.right
                                    anchors.verticalCenter: parent.verticalCenter
                                }

                                // Nome ancorado entre o ícone e o preço (com margem
                                // garantida) e não numa Row, para nunca "colar" no
                                // preço quando o nome do pão for mais longo.
                                Text {
                                    text: modelData.nome
                                    font.pixelSize: Estilo.global.fontSize.xl
                                    font.family: Estilo.global.fontFamily.title
                                    color: Estilo.global.textOnAccent
                                    anchors.left: iconePao.right
                                    anchors.leftMargin: 8
                                    anchors.right: textoPrecoPao.left
                                    anchors.rightMargin: 10
                                    anchors.verticalCenter: parent.verticalCenter
                                    elide: Text.ElideRight
                                }
                            }

                            background: Rectangle {
                                radius: Estilo.global.radius.pill
                                color: btnPao.down ? Qt.darker(modelData.cor, 1.2) : (btnPao.emFoco ? Qt.lighter(modelData.cor, 1.1) : modelData.cor)
                                border.width: btnPao.emFoco ? Estilo.global.borderWidth.focus : 0
                                border.color: Estilo.global.textOnAccent
                            }
                        }
                    }
                }
            }

            Button {
                id: btnCancelarPao

                readonly property bool emFoco: popupPao.indiceFoco === tiposPao.length

                text: "Cancelar"
                padding: Estilo.global.padding.md
                width: popupPao.larguraBotao
                anchors.horizontalCenter: parent.horizontalCenter
                scale: emFoco ? popupPao.escalaFoco : 1
                focusPolicy: Qt.NoFocus
                onHoveredChanged: {
                    if (hovered)
                        popupPao.indiceFoco = tiposPao.length;
                }
                onClicked: popupPao.close()

                contentItem: Text {
                    text: btnCancelarPao.text
                    font.family: Estilo.global.fontFamily.title
                    color: Estilo.global.textOnAccent
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }

                background: Rectangle {
                    radius: Estilo.global.radius.pill
                    color: btnCancelarPao.down ? Estilo.action.neutral.pressed : (btnCancelarPao.emFoco ? Estilo.action.neutral.hover : Estilo.action.neutral.base)
                    border.width: btnCancelarPao.emFoco ? Estilo.global.borderWidth.focus : 0
                    border.color: Estilo.global.textOnAccent
                }
            }
        }
    }

    PopupAdicionaisLanches {
        id: popupAdicionaisLanches

        lanchesSelecionados: telaLanches.selecionados
        onAtribuirAdicional: function (indice, adicional) {
            telaLanches.atribuirAdicionalLanche(indice, adicional);
        }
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
    readonly property int alturaBlocosDireita: 210 + 65 + 42 + 46 + Estilo.global.spacing.lg * 4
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
            columns: telaLanches.empilhado ? 1 : 2
            columnSpacing: Estilo.global.spacing.xxl
            rowSpacing: Estilo.global.spacing.xxl

            // ================= COLUNA DA ESQUERDA (Lista e Pesquisa) =================
            Column {
                Layout.preferredWidth: telaLanches.larguraColunaEsquerda
                Layout.preferredHeight: telaLanches.alturaColunaEsquerda
                Layout.alignment: Qt.AlignTop
                spacing: Estilo.global.spacing.lg

                Row {
                    spacing: Estilo.global.spacing.sm
                    Icone { nome: "fa6s.burger"; cor: Estilo.category.lanche.base; tamanho: Estilo.global.fontSize.title; anchors.verticalCenter: parent.verticalCenter }
                    Text {
                        text: "Escolha o(s) Lanche(s)"
                        font.pixelSize: Estilo.global.fontSize.title
                        font.family: Estilo.global.fontFamily.title
                        color: Estilo.category.lanche.base
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }

                Text {
                    text: selecionados.length === 0 ? "Nenhum lanche selecionado" : selecionados.length + (selecionados.length === 1 ? " lanche selecionado" : " lanches selecionados")
                    font.pixelSize: Estilo.global.fontSize.lg
                    color: selecionados.length > 0 ? Estilo.category.lanche.pressed : Estilo.global.textSecondary
                    font.bold: selecionados.length > 0
                }

                // BARRA DE PESQUISA
                Search {
                    id: campoBusca

                    width: parent.width
                    corDestaque: Estilo.category.lanche.base
                    placeholderText: "Pesquisar lanche (ex: bacon, salada)..."
                    onTextChanged: {
                        filtrarLanches(text);
                        // Cada busca recomeça o destaque no primeiro resultado:
                        // é nele que o atendente está de olho.
                        listaLanchesView.currentIndex = modeloFiltrado.count > 0 ? 0 : -1;
                    }
                    // As setas andam pela lista sem tirar o foco da busca —
                    // mesma mecânica do popup de busca do Ctrl+S.
                    Keys.onDownPressed: telaLanches.moverDestaque(1)
                    Keys.onUpPressed: telaLanches.moverDestaque(-1)
                    // Enter escolhe o lanche destacado — que começa no primeiro
                    // resultado, o mais próximo do que foi digitado, e anda com as
                    // setas — e abre o popup do pão, como um clique. Antes só
                    // agia com um único resultado na lista.
                    onAccepted: {
                        if (modeloFiltrado.count === 0)
                            return ;
                        telaLanches.adicionarDestacado();
                        campoBusca.text = "";
                    }
                }

                ListView {
                    id: listaLanchesView

                    width: parent.width
                    // O desconto é o que cabeçalho/busca/filtros ocupam acima
                    // dela; o piso evita que a lista suma numa janela baixa.
                    height: Math.max(160, parent.height - 155)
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

                    // Clicar num lanche sempre adiciona mais uma unidade (após
                    // escolher o pão) — não faz mais toggle de seleção, o que
                    // permite pedir o mesmo lanche várias vezes seguidas. A
                    // remoção acontece na pré-comanda (à direita), unidade por
                    // unidade.
                    delegate: Button {
                        id: btnItem

                        property int quantidade: quantidadeDe(model.nome)
                        // O lanche que as setas apontam e que o
                        // Ctrl+Shift+Enter escolhe.
                        readonly property bool destacado: index === listaLanchesView.currentIndex

                        width: listaLanchesView.width - (listaLanchesView.ScrollBar.vertical.visible ? listaLanchesView.ScrollBar.vertical.width : 0)
                        padding: Estilo.global.padding.md
                        onClicked: {
                            paoPendente = {
                                "nome": model.nome,
                                "valorHamburguer": model.valorHamburguer,
                                "valorFrances": model.valorFrances,
                                "valorBaby": model.valorBaby
                            };
                            popupPao.open();
                        }

                        // Mesmo estilo (Row com spacing 10) da lista de sabores em
                        // Pizzas.qml — sem preço aqui, já que cada pão tem seu
                        // próprio valor, só mostrado depois de escolhido (na
                        // pré-comanda, à direita).
                        contentItem: Row {
                            spacing: Estilo.global.spacing.md

                            Rectangle {
                                width: 20
                                height: 20
                                radius: btnItem.quantidade > 0 ? 10 : 4
                                border.color: btnItem.quantidade > 0 ? Estilo.category.lanche.base : Estilo.global.textDisabled
                                border.width: Estilo.global.borderWidth.thick
                                color: btnItem.quantidade > 0 ? Estilo.category.lanche.base : "transparent"
                                anchors.verticalCenter: parent.verticalCenter

                                Text {
                                    text: btnItem.quantidade
                                    color: Estilo.global.textOnAccent
                                    font.bold: true
                                    font.pixelSize: Estilo.global.fontSize.xs
                                    anchors.centerIn: parent
                                    visible: btnItem.quantidade > 0
                                }
                            }

                            Text {
                                text: model.nome
                                font.pixelSize: Estilo.global.fontSize.lg
                                font.bold: true
                                color: Estilo.global.text
                                width: parent.width - 30
                                elide: Text.ElideRight
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }

                        background: Rectangle {
                            radius: Estilo.global.radius.md
                            // O destacado (setas do teclado) tem borda própria:
                            // a cor de fundo continua dizendo se o lanche já
                            // foi escolhido, que é outra informação.
                            color: btnItem.quantidade > 0 ? Estilo.category.lanche.soft : (btnItem.down ? Estilo.global.surfacePressed : (btnItem.hovered || btnItem.destacado ? Estilo.global.surfaceHover : Estilo.global.surface))
                            border.color: btnItem.destacado ? Estilo.category.lanche.pressed : (btnItem.quantidade > 0 ? Estilo.category.lanche.base : Estilo.global.border)
                            border.width: (btnItem.destacado || btnItem.quantidade > 0) ? 2 : 1
                        }
                    }
                }
            }

            // ================= COLUNA DA DIREITA (Visualização, Legenda e Total) =================
            Column {
                Layout.preferredWidth: telaLanches.larguraColunaDireita
                Layout.preferredHeight: telaLanches.alturaColunaDireita
                Layout.alignment: Qt.AlignTop
                spacing: Estilo.global.spacing.lg

                // 1. Painel Visual
                Rectangle {
                    width: parent.width
                    height: 210
                    color: Estilo.global.surface
                    radius: Estilo.global.radius.lg
                    border.color: Estilo.global.borderCard

                    Column {
                        anchors.centerIn: parent
                        spacing: Estilo.global.spacing.md

                        Icone {
                            nome: "fa6s.burger"
                            cor: Estilo.category.lanche.base
                            tamanho: 90
                            anchors.horizontalCenter: parent.horizontalCenter
                            opacity: selecionados.length > 0 ? 1 : Estilo.global.opacity.muted
                        }

                        Text {
                            text: selecionados.length === 0 ? "Nenhum lanche selecionado" : (selecionados.length === 1 ? selecionados[0].nome : selecionados.length + " lanches selecionados")
                            font.pixelSize: Estilo.global.fontSize.lg
                            font.bold: true
                            color: Estilo.global.text
                            anchors.horizontalCenter: parent.horizontalCenter
                        }
                    }
                }

                // 2. Valor Total
                Rectangle {
                    width: parent.width
                    height: 65
                    color: Estilo.global.text
                    radius: Estilo.global.radius.lg

                    Column {
                        anchors.centerIn: parent
                        spacing: 2

                        Text {
                            text: "VALOR TOTAL"
                            color: Estilo.global.textDisabled
                            font.pixelSize: Estilo.global.fontSize.xs
                            font.bold: true
                            anchors.horizontalCenter: parent.horizontalCenter
                        }

                        Text {
                            text: "R$ " + valorAtual.toFixed(2).replace(".", ",")
                            color: Estilo.action.confirm.hover
                            font.pixelSize: Estilo.global.fontSize.xxl
                            font.bold: true
                            anchors.horizontalCenter: parent.horizontalCenter
                        }
                    }
                }

                // 3. Adicionais — opera sobre "selecionados", já que Lanches
                // não tem uma etapa separada de "montar e fechar" como Pizzas
                // (cada lanche entra em "selecionados" assim que o pão é
                // escolhido em popupPao).
                Button {
                    id: btnAdicionaisLanche

                    width: parent.width
                    height: 42
                    enabled: selecionados.length > 0
                    onClicked: popupAdicionaisLanches.open()

                    contentItem: Row {
                        spacing: Estilo.global.spacing.xs
                        anchors.centerIn: parent
                        opacity: btnAdicionaisLanche.enabled ? 1 : Estilo.global.opacity.subtle

                        Icone {
                            nome: "fa6s.plus"
                            cor: Estilo.global.textOnAccent
                            tamanho: 14
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        Text {
                            text: "Adicionais"
                            font.pixelSize: Estilo.global.fontSize.lg
                            font.family: Estilo.global.fontFamily.title
                            color: Estilo.global.textOnAccent
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    background: Rectangle {
                        radius: Estilo.global.radius.pill
                        color: !btnAdicionaisLanche.enabled ? Estilo.global.surfaceDisabled : (btnAdicionaisLanche.down ? Estilo.category.lanche.pressed : (btnAdicionaisLanche.hovered ? Estilo.category.lanche.hover : Estilo.category.lanche.base))
                        border.color: !btnAdicionaisLanche.enabled ? Estilo.global.surfaceDisabled : Estilo.category.lanche.pressed
                        border.width: Estilo.global.borderWidth.hairline
                    }
                }

                // 4. Pré-comanda: prévia do pedido que será enviado para
                // Balcao.qml/Entrega.qml, no mesmo formato de cartão usado pela
                // lista de comandas em Consulta.qml (badge colorido + título +
                // valor) — aqui o badge mostra o pão escolhido para cada lanche.
                Rectangle {
                    width: parent.width
                    // O que sobra da coluna depois dos blocos de altura fixa
                    // (ver telaLanches.alturaBlocosDireita).
                    height: Math.max(120, parent.height - telaLanches.alturaBlocosDireita)
                    color: Estilo.global.surface
                    radius: Estilo.global.radius.lg
                    border.color: Estilo.global.borderCard
                    clip: true

                    Column {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: Estilo.global.spacing.xs

                        Text {
                            text: "PRÉ-COMANDA"
                            font.pixelSize: Estilo.global.fontSize.xs
                            font.bold: true
                            color: Estilo.global.textSecondary
                        }

                        Text {
                            text: "Nenhum lanche selecionado"
                            font.pixelSize: Estilo.global.fontSize.md
                            color: Estilo.global.textDisabled
                            font.italic: true
                            visible: selecionados.length === 0
                        }

                        Flickable {
                            width: parent.width
                            height: parent.height - 24
                            clip: true
                            contentHeight: colunaPreComanda.height
                            visible: selecionados.length > 0
                            boundsBehavior: Flickable.StopAtBounds

                            ScrollBar.vertical: ScrollBar {
                                policy: ScrollBar.AsNeeded
                            }

                            Column {
                                id: colunaPreComanda

                                width: parent.width
                                spacing: Estilo.global.spacing.xs

                                Repeater {
                                    model: selecionados

                                    // Badge do pão e nome ficam à esquerda; valor e botão de
                                    // remover são ancorados na borda direita do cartão (posição
                                    // fixa) em vez de entrarem numa Row somada ao nome — assim
                                    // eles nunca "vazam" para fora do retângulo, e o nome ocupa
                                    // exatamente o espaço que sobra entre o badge e o valor.
                                    Rectangle {
                                        id: itemPreComanda

                                        width: colunaPreComanda.width
                                        height: 40
                                        radius: Estilo.global.radius.md
                                        color: Estilo.global.background
                                        border.color: Estilo.global.borderCard
                                        clip: true

                                        Rectangle {
                                            id: badgePaoPreComanda

                                            radius: Estilo.global.radius.sm
                                            width: textoBadgePao.implicitWidth + 14
                                            height: textoBadgePao.implicitHeight + 6
                                            color: corPao(modelData.paoTipo)
                                            anchors.left: parent.left
                                            anchors.leftMargin: 8
                                            anchors.verticalCenter: parent.verticalCenter

                                            Text {
                                                id: textoBadgePao

                                                text: modelData.paoTipo
                                                color: Estilo.global.textOnAccent
                                                font.bold: true
                                                font.pixelSize: Estilo.global.fontSize.xs
                                                anchors.centerIn: parent
                                            }
                                        }

                                        // Remove só esta unidade (por índice, já que duas
                                        // unidades do mesmo lanche podem ter pães diferentes).
                                        Button {
                                            id: btnRemoverPreComanda

                                            width: 22
                                            height: 22
                                            padding: 0
                                            anchors.right: parent.right
                                            anchors.rightMargin: 8
                                            anchors.verticalCenter: parent.verticalCenter
                                            onClicked: removerIndice(index)

                                            contentItem: Text {
                                                text: "×"
                                                color: Estilo.global.textOnAccent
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
                                            id: textoValorPreComanda

                                            text: "R$ " + valorFinalLanche(modelData).toFixed(2).replace(".", ",")
                                            font.pixelSize: Estilo.global.fontSize.sm
                                            color: Estilo.global.textSecondary
                                            anchors.right: btnRemoverPreComanda.left
                                            anchors.rightMargin: 8
                                            anchors.verticalCenter: parent.verticalCenter
                                        }

                                        Text {
                                            text: modelData.nome + resumoAdicionaisLanche(modelData)
                                            font.pixelSize: Estilo.global.fontSize.md
                                            font.bold: true
                                            color: Estilo.global.text
                                            anchors.left: badgePaoPreComanda.right
                                            anchors.leftMargin: 8
                                            anchors.right: textoValorPreComanda.left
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

                // 5. Botões de Ação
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
                            color: Estilo.global.textOnAccent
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
                        enabled: telaLanches.podeConfirmar
                        // O que ele faz mora em telaLanches.confirmarPedido(),
                        // porque o Ctrl+Enter chama exatamente a mesma coisa.
                        onClicked: telaLanches.confirmarPedido()

                        contentItem: Text {
                            text: "Confirmar"
                            font.pixelSize: Estilo.global.fontSize.xl
                            font.family: Estilo.global.fontFamily.title
                            color: Estilo.global.textOnAccent
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            opacity: btnConfirmar.enabled ? 1 : Estilo.global.opacity.subtle
                        }

                        background: Rectangle {
                            radius: Estilo.global.radius.pill
                            color: !btnConfirmar.enabled ? Estilo.global.surfaceDisabled : (btnConfirmar.down ? Estilo.category.lanche.pressed : (btnConfirmar.hovered ? Estilo.category.lanche.hover : Estilo.category.lanche.base))
                            border.color: !btnConfirmar.enabled ? Estilo.global.surfaceDisabled : Estilo.category.lanche.pressed
                            border.width: Estilo.global.borderWidth.hairline
                        }
                    }
                }
            }
        }

    }
}

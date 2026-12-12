import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import estilo 1.0
import "../../../components"
import "../../../components/Texto.js" as Texto
import "../../../components/BuscaAproximada.js" as BuscaAproximada
import "../MontagemItem.js" as Montagem

Page {
    // 2. Atualiza os preços internos das pizzas já selecionadas para o novo tamanho

    id: telaPizzas

    focus: true
    // "focus: true" sozinho não é suficiente: StackView assume o controle do
    // foco ao trocar de página, então é preciso pedir foco de novo quando
    // esta página vira a atual (senão digitar sem clicar antes não funciona).
    StackView.onActivated: forceActiveFocus()

    property var onPedidoSelecionado: null
    property var pilha: null
    // false quando aberta a partir de Salao.qml (via Pedido.qml) — comanda
    // de mesa não usa a promoção de pizza do dia (ver carregarPizzas()).
    property bool usarPromocoes: true
    // Sabores escolhidos para a pizza que está sendo montada agora
    property var selecionados: []
    // Pizzas já fechadas nesta visita (cada uma com seus sabores e tamanho
    // próprios) — permite montar mais de uma pizza sem sair desta tela.
    // Cada item: { sabores: [...], tamanho: "Grande", valorNum: 45.0,
    // borda: null | {nome, valorNum}, adicionais: [{sabor, nome, valorNum}] }.
    // Borda/adicionais só podem ser atribuídos aqui, nunca à pizza ainda em
    // montagem (ver btnAdicionaisBordas) — ela só ganha uma posição estável
    // nesta lista depois de "Adicionar Pizza".
    property var pizzasMontadas: []
    // Tamanho atualmente selecionado: "Grande", "Broto" ou "Mini"
    property string tamanhoSelecionado: "Grande"
    // Propriedade computada para o limite de sabores com base no tamanho
    readonly property int limiteSabores: tamanhoSelecionado === "Grande" ? 3 : 2
    // Propriedade computada para calcular o valor mais alto em tempo real
    readonly property real valorAtualMaior: {
        var maior = 0;
        for (var i = 0; i < selecionados.length; i++) {
            if (selecionados[i].valorNum > maior)
                maior = selecionados[i].valorNum;
        }
        return maior;
    }
    // Valor total do pedido: soma as pizzas já adicionadas + a pizza em
    // andamento (mesmo antes de clicar em "Adicionar Pizza").
    readonly property real valorTotalPedido: {
        var soma = 0;
        for (var i = 0; i < pizzasMontadas.length; i++) {
            soma += valorFinalPizza(pizzasMontadas[i]);
        }
        return soma + valorAtualMaior;
    }

    // Há o que confirmar: pizzas já fechadas, ou a que está em montagem.
    // Vale tanto para o botão quanto para o Ctrl+Enter, e por isso mora aqui
    // e não no "enabled" do botão — duas cópias divergiriam, e o atalho
    // passaria a lançar um pedido que o botão recusa.
    readonly property bool podeConfirmar: pizzasMontadas.length > 0 || selecionados.length > 0

    // Junta as pizzas já adicionadas com a pizza em andamento (se houver) e
    // envia tudo de uma vez. Chamada pelo botão Confirmar e pelo Ctrl+Enter.
    function confirmarPedido() {
        var listaFinal = pizzasMontadas.slice();
        if (selecionados.length > 0) {
            listaFinal.push({
                "sabores": selecionados.slice(),
                "tamanho": tamanhoSelecionado,
                "valorNum": valorAtualMaior,
                "borda": null,
                "adicionais": []
            });
        }
        if (listaFinal.length === 0)
            return;

        // A montagem do nome/valor mora em ../MontagemItem.js, não aqui: é
        // contrato com o Python (dividir_sabores reparseia o " / " e o
        // tamanho entre parênteses) e o lançamento rápido do Ctrl+S monta o
        // mesmo item por outro caminho. Duas cópias divergiriam em silêncio.
        var itens = listaFinal.map(Montagem.montarPizza);
        if (typeof onPedidoSelecionado === "function")
            onPedidoSelecionado(itens);
        pilha.pop(null);
    }

    // O sabor destacado e o texto da busca, para fora da página (usados pela
    // verificação sem tela).
    readonly property int indiceDestacado: listaPizzasView.currentIndex
    property alias textoBusca: campoBusca.text
    property bool focoNaBusca: false
    onFocoNaBuscaChanged: {
        if (focoNaBusca)
            campoBusca.forceActiveFocus();
    }

    // Escolhe o sabor destacado na lista (ver listaPizzasView.currentIndex) —
    // o alvo do Enter na busca. Um sabor já escolhido, ou a pizza já no limite
    // de sabores, não entra de novo.
    function adicionarDestacado() {
        var indice = listaPizzasView.currentIndex;
        if (indice < 0 || indice >= modeloFiltrado.count)
            return ;
        var item = modeloFiltrado.get(indice);
        if (isSelecionado(item.nome) || selecionados.length >= limiteSabores)
            return ;
        var lista = selecionados.slice();
        lista.push({
            "nome": item.nome,
            "valorNum": parseValor(item.valor)
        });
        selecionados = lista;
    }

    // Move o destaque na lista (setas do campo de busca), sem tirar o foco de
    // onde se digita.
    function moverDestaque(passo) {
        if (modeloFiltrado.count === 0)
            return ;
        var destino = listaPizzasView.currentIndex + passo;
        listaPizzasView.currentIndex = Math.max(0, Math.min(modeloFiltrado.count - 1, destino));
        listaPizzasView.positionViewAtIndex(listaPizzasView.currentIndex, ListView.Contain);
    }

    // Fecha a pizza em andamento (sabores + tamanho atuais) e a guarda em
    // pizzasMontadas, liberando a seleção de sabores para montar a próxima
    // pizza sem precisar reabrir esta tela.
    function adicionarPizzaAtual() {
        if (selecionados.length === 0)
            return;

        var lista = pizzasMontadas.slice();
        lista.push({
            "sabores": selecionados.slice(),
            "tamanho": tamanhoSelecionado,
            "valorNum": valorAtualMaior,
            "borda": null,
            "adicionais": []
        });
        pizzasMontadas = lista;
        selecionados = [];
    }

    function removerPizzaMontada(indice) {
        var lista = pizzasMontadas.slice();
        lista.splice(indice, 1);
        pizzasMontadas = lista;
    }

    // Soma do valor da borda (se houver) + todos os adicionais de uma pizza
    // já montada — usado no total do pedido e no cartão de cada pizza.
    function valorExtrasPizza(pizza) {
        var soma = pizza.borda ? pizza.borda.valorNum : 0;
        var adicionais = pizza.adicionais || [];
        for (var i = 0; i < adicionais.length; i++) {
            soma += adicionais[i].valorNum;
        }
        return soma;
    }

    function valorFinalPizza(pizza) {
        return pizza.valorNum + valorExtrasPizza(pizza);
    }

    // Resumo textual da borda/adicionais de uma pizza, exibido junto dos
    // sabores no cartão de "PIZZAS ADICIONADAS".
    function resumoExtrasPizza(pizza) {
        var partes = [];
        if (pizza.borda)
            partes.push(pizza.borda.nome);

        var adicionais = pizza.adicionais || [];
        for (var i = 0; i < adicionais.length; i++) {
            partes.push("+ " + adicionais[i].nome + " (" + (adicionais[i].sabor || "pizza inteira") + ")");
        }
        return partes.length > 0 ? " — " + partes.join(", ") : "";
    }

    // Chamadas pelo PopupAdicionaisBordas ao concluir a escolha — sempre
    // reconstroem o item e reatribuem pizzasMontadas (em vez de mutar o
    // array/objeto in-place), porque QML só percebe a mudança de uma
    // "property var" quando ela é reatribuída, não quando seu conteúdo é
    // alterado por dentro.
    function atribuirBorda(indicePizza, borda) {
        if (indicePizza < 0 || indicePizza >= pizzasMontadas.length)
            return;

        var lista = pizzasMontadas.slice();
        var atual = lista[indicePizza];
        lista[indicePizza] = {
            "sabores": atual.sabores,
            "tamanho": atual.tamanho,
            "valorNum": atual.valorNum,
            "borda": borda,
            "adicionais": atual.adicionais
        };
        pizzasMontadas = lista;
    }

    function atribuirAdicional(indicePizza, nomeSabor, adicional) {
        if (indicePizza < 0 || indicePizza >= pizzasMontadas.length)
            return;

        var lista = pizzasMontadas.slice();
        var atual = lista[indicePizza];
        var adicionaisNovos = (atual.adicionais || []).slice();
        adicionaisNovos.push({
            "sabor": nomeSabor,
            "nome": adicional.nome,
            "valorNum": adicional.valorNum
        });
        lista[indicePizza] = {
            "sabores": atual.sabores,
            "tamanho": atual.tamanho,
            "valorNum": atual.valorNum,
            "borda": atual.borda,
            "adicionais": adicionaisNovos
        };
        pizzasMontadas = lista;
    }

    // "promo_seg_qui.json" vale de segunda a quinta (getDay() 1-4);
    // "promo_sex_dom.json" vale de sexta a domingo (5, 6 ou 0) — ver
    // data/cardapio/promocoes/.
    function arquivoPromocaoAtual() {
        var diaSemana = new Date().getDay();
        return (diaSemana >= 1 && diaSemana <= 4) ? "promo_seg_qui.json" : "promo_sex_dom.json";
    }

    // Devolve {nome: {valorMini, valorBroto, valorGrande}} da promoção do
    // dia, ou {} se não existir/estiver ilegível — carregamento de pizzas
    // nunca deve travar por causa de uma promoção com problema. Síncrono
    // (3º argumento "false" do open()) de propósito: é um arquivo local
    // pequeno, e carregarPizzas() precisa do resultado pronto ANTES de
    // montar modeloPizzas, em vez de encadear dois callbacks assíncronos.
    function carregarPrecosPromocionais() {
        var arquivo = arquivoPromocaoAtual();
        var xhr = new XMLHttpRequest();
        xhr.open("GET", Qt.resolvedUrl(raizDados + "data/cardapio/promocoes/" + arquivo), false);
        xhr.send();
        if (xhr.status !== 200 && xhr.status !== 0)
            return {};

        try {
            var lista = JSON.parse(xhr.responseText);
        } catch (e) {
            console.error("Erro ao interpretar " + arquivo + ":", e);
            return {};
        }

        var porNome = {};
        for (var i = 0; i < lista.length; i++) {
            if (lista[i] && lista[i].nome)
                porNome[lista[i].nome] = lista[i];
        }
        return porNome;
    }

    function carregarPizzas() {
        var promocoes = usarPromocoes ? carregarPrecosPromocionais() : {};
        var xhr = new XMLHttpRequest();
        xhr.open("GET", Qt.resolvedUrl(raizDados + "data/cardapio/pizzas.json"));
        xhr.onreadystatechange = function () {
            if (xhr.readyState === XMLHttpRequest.DONE) {
                if (xhr.status === 200 || xhr.status === 0) {
                    try {
                        var dados = JSON.parse(xhr.responseText);
                        modeloPizzas.clear();
                        for (var i = 0; i < dados.length; i++) {
                            var item = dados[i];
                            // Sabor em promoção hoje: os três preços da
                            // promoção substituem os do cardápio normal —
                            // nome/ingredientes/id continuam vindo de
                            // pizzas.json (a promoção não precisa repetir
                            // isso, só o preço).
                            var promo = promocoes[item.nome];
                            if (promo) {
                                item = {
                                    "id": item.id,
                                    "nome": item.nome,
                                    "ingredientes": item.ingredientes,
                                    "valorMini": promo.valorMini !== undefined ? promo.valorMini : item.valorMini,
                                    "valorBroto": promo.valorBroto !== undefined ? promo.valorBroto : item.valorBroto,
                                    "valorGrande": promo.valorGrande !== undefined ? promo.valorGrande : item.valorGrande
                                };
                            }
                            modeloPizzas.append(item);
                        }
                        console.log("Pizzas carregadas:", modeloPizzas.count);
                        filtrarPizzas("");
                    } catch (e) {
                        console.error("Erro ao interpretar JSON:", e);
                    }
                } else {
                    console.error("Erro ao carregar pizzas.json, status:", xhr.status);
                }
            }
        };
        xhr.send();
    }

    function filtrarPizzas(texto) {
        modeloFiltrado.clear();
        var busca = texto ? Texto.normalizar(texto.trim()) : "";
        // Verifica rigorosamente se a quantidade atual atingiu o limite permitido pelo tamanho
        var limiteAtingido = (selecionados.length >= limiteSabores);
        var resultados = [];
        // Os que não casaram, guardados para a busca aproximada (ver abaixo).
        var aproximaveis = [];
        for (var i = 0; i < modeloPizzas.count; i++) {
            var item = modeloPizzas.get(i);
            var nomeLower = Texto.normalizar(item.nome);
            var selecionado = isSelecionado(item.nome);
            // Se o limite foi atingido, exibe APENAS os itens já selecionados.
            // Se ainda HÁ ESPAÇO (ex: 2 selecionados num limite de 3), exibe todos os disponíveis!
            if (limiteAtingido && !selecionado)
                continue;

            // Seleciona o valor correspondente ao tamanho ativo
            var valorExibicao = item.valorGrande;
            if (tamanhoSelecionado === "Broto")
                valorExibicao = item.valorBroto;
            else if (tamanhoSelecionado === "Mini")
                valorExibicao = item.valorMini;
            var casa = busca === "" || nomeLower.indexOf(busca) !== -1;
            (casa ? resultados : aproximaveis).push({
                "nome": item.nome,
                "valor": valorExibicao,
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

    // Função para atualizar o valorNum dos itens já selecionados quando troca de tamanho
    function reatualizarPrecosSelecionados() {
        var novaLista = [];
        for (var i = 0; i < selecionados.length; i++) {
            var nome = selecionados[i].nome;
            for (var j = 0; j < modeloPizzas.count; j++) {
                var p = modeloPizzas.get(j);
                if (p.nome === nome) {
                    var strVal = p.valorGrande;
                    if (tamanhoSelecionado === "Broto")
                        strVal = p.valorBroto;
                    else if (tamanhoSelecionado === "Mini")
                        strVal = p.valorMini;
                    novaLista.push({
                        "nome": nome,
                        "valorNum": parseValor(strVal)
                    });
                    break;
                }
            }
        }
        selecionados = novaLista;
    }

    function parseValor(strValor) {
        return parseFloat(strValor.replace(",", "."));
    }

    function isSelecionado(nome) {
        return selecionados.some(function (item) {
            return item.nome === nome;
        });
    }

    // --- CTRL+ENTER: CONFIRMAR ---
    // Um Shortcut, e não o Keys.onPressed abaixo: o foco quase sempre está
    // dentro da barra de busca (é para lá que qualquer tecla imprimível o
    // manda), e daí o evento nunca chegaria à página. O atalho vale enquanto
    // esta página está na tela — "visible" cai sozinho quando a pilha empurra
    // outra página por cima ou quando o Balcão/Entrega/Salão sai de cena.
    //
    // Com um popup de adicionais/bordas aberto ele fica quieto: ali o
    // atendente está no meio de outra escolha, e confirmar levaria a pizza
    // embora sem os extras que ele estava justamente escolhendo.
    //
    // autoRepeat desligado porque isto é irreversível: pop(null) é animado,
    // então a página continua visível por alguns quadros, e a repetição do
    // teclado lançaria o mesmo pedido duas vezes.
    Shortcut {
        // "Ctrl+Enter" é o Enter do teclado numérico; "Ctrl+Return", o da
        // tecla grande. Quem digita valores usa o numérico o tempo todo.
        sequences: ["Ctrl+Return", "Ctrl+Enter"]
        autoRepeat: false
        enabled: telaPizzas.visible && telaPizzas.podeConfirmar && !popupAdicionaisBordas.visible
        onActivated: telaPizzas.confirmarPedido()
    }

    // Ctrl+Shift+Enter: fecha a pizza em montagem e a guarda na fila, liberando a
    // seleção para a próxima — o mesmo que o botão "Adicionar Pizza".
    Shortcut {
        sequences: ["Ctrl+Shift+Return", "Ctrl+Shift+Enter"]
        autoRepeat: false
        enabled: telaPizzas.visible && !popupAdicionaisBordas.visible
        onActivated: telaPizzas.adicionarPizzaAtual()
    }

    // Ctrl+Alt+Left: sai desta tela e volta para o pedido, como o Esc e o
    // Alt esquerdo + ← (ver Keys abaixo) — perguntando antes quando há itens
    // escolhidos, que seriam descartados (ver components/ConfirmarSaidaPedido.qml).
    // Left porque é para onde a seta do botão "Voltar" aponta.
    Shortcut {
        sequence: "Ctrl+Alt+Left"
        autoRepeat: false
        enabled: telaPizzas.visible && !popupAdicionaisBordas.visible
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

        pilha: telaPizzas.pilha
        temItens: telaPizzas.podeConfirmar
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
            carregarPizzas();
        }
    }

    Component.onCompleted: carga.agendar()
    onSelecionadosChanged: {
        filtrarPizzas(campoBusca.text);
    }
    onTamanhoSelecionadoChanged: {
        // 1. Caso o novo limite seja menor do que o número de pizzas selecionadas, corta a lista
        if (selecionados.length > limiteSabores)
            selecionados = selecionados.slice(0, limiteSabores);
        else
            reatualizarPrecosSelecionados();
        // 3. Força a atualização da lista exibida considerando o novo limite e tamanho
        filtrarPizzas(campoBusca.text);
    }

    // Modelo base contendo os sabores, carregado de data/cardapio/pizzas.json
    // (caminho absoluto a partir de "raizProjeto", exposto pelo main.py)
    ListModel {
        id: modeloPizzas
    }

    // Modelo auxiliar para exibir apenas os itens filtrados
    ListModel {
        id: modeloFiltrado
    }

    PopupAdicionaisBordas {
        id: popupAdicionaisBordas

        pizzasMontadas: telaPizzas.pizzasMontadas
        onAtribuirBorda: function (indicePizza, borda) {
            telaPizzas.atribuirBorda(indicePizza, borda);
        }
        onAtribuirAdicional: function (indicePizza, nomeSabor, adicional) {
            telaPizzas.atribuirAdicional(indicePizza, nomeSabor, adicional);
        }
    }

    // ===== MEDIDAS DO LAYOUT =====
    // A tela é dividida em escolher sabores (esquerda) e conferir a pizza
    // montada (direita). As duas colunas eram 52% e 43% da largura, sempre —
    // o que em tela estreita virava duas colunas de ~250px, apertadas demais
    // para a lista de sabores E para o desenho da pizza. Abaixo do ponto de
    // virada elas passam a ocupar a largura inteira, uma embaixo da outra,
    // com a rolagem do Flickable dando conta do resto.
    readonly property real larguraUtil: width - Estilo.global.padding.xl * 2
    readonly property real alturaUtil: height - Estilo.global.padding.xl * 2
    readonly property bool empilhado: larguraUtil < 760
    readonly property int larguraColunaEsquerda: empilhado ? larguraUtil : Math.round(larguraUtil * 0.545)
    readonly property int larguraColunaDireita: empilhado ? larguraUtil : larguraUtil - larguraColunaEsquerda - Estilo.global.spacing.xxl
    // Soma dos blocos de altura fixa da coluna direita (pizza, legenda, os
    // dois botões, total, ações) mais o respiro entre eles. O que sobra vai
    // para a lista de pizzas montadas — e é isso que a mantém com altura
    // positiva mesmo numa janela baixa, onde a subtração crua ficava negativa
    // e o painel desaparecia.
    readonly property int alturaBlocosDireita: 210 + 110 + 42 + 42 + 65 + 46 + Estilo.global.spacing.lg * 6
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
            columns: telaPizzas.empilhado ? 1 : 2
            columnSpacing: Estilo.global.spacing.xxl
            rowSpacing: Estilo.global.spacing.xxl

            // ================= COLUNA DA ESQUERDA (Lista, Tamanho e Pesquisa) =================
            Column {
                Layout.preferredWidth: telaPizzas.larguraColunaEsquerda
                Layout.preferredHeight: telaPizzas.alturaColunaEsquerda
                Layout.alignment: Qt.AlignTop
                spacing: Estilo.global.spacing.lg

                Row {
                    spacing: Estilo.global.spacing.sm
                    Icone {
                        nome: "fa6s.pizza-slice"
                        cor: Estilo.action.danger.base
                        tamanho: Estilo.global.fontSize.title
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Text {
                        text: "Escolha até " + limiteSabores + (limiteSabores === 1 ? " Sabor" : " Sabores")
                        font.pixelSize: Estilo.global.fontSize.title
                        font.family: Estilo.global.fontFamily.title
                        color: Estilo.action.danger.base
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }

                Row {
                    spacing: Estilo.global.spacing.xs
                    Icone {
                        nome: "fa6s.triangle-exclamation"
                        cor: Estilo.category.pizza.base
                        tamanho: Estilo.global.fontSize.lg
                        visible: selecionados.length === limiteSabores
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Text {
                        text: selecionados.length === limiteSabores ? "Limite máximo de " + limiteSabores + " sabores atingido!" : selecionados.length + " de " + limiteSabores + " sabores selecionados"
                        font.pixelSize: Estilo.global.fontSize.lg
                        color: selecionados.length === limiteSabores ? Estilo.category.pizza.base : Estilo.global.textSecondary
                        font.bold: selecionados.length > 0
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }

                // BARRA DE PESQUISA
                Search {
                    id: campoBusca

                    width: parent.width
                    corDestaque: Estilo.action.danger.base
                    placeholderText: "Pesquisar sabor (ex: calabresa, chocolate)..."
                    enabled: selecionados.length < limiteSabores
                    onTextChanged: {
                        filtrarPizzas(text);
                        // Cada busca recomeça o destaque no primeiro resultado:
                        // é nele que o atendente está de olho.
                        listaPizzasView.currentIndex = modeloFiltrado.count > 0 ? 0 : -1;
                    }
                    // As setas andam pela lista sem tirar o foco da busca.
                    Keys.onDownPressed: telaPizzas.moverDestaque(1)
                    Keys.onUpPressed: telaPizzas.moverDestaque(-1)
                    // Enter com um só resultado na busca já seleciona esse sabor
                    // (mesmo efeito de um clique) e limpa a busca.
                    // Enter escolhe o sabor destacado — que começa no primeiro
                    // resultado, o mais próximo do que foi digitado, e anda com
                    // as setas. Antes só agia com um único resultado na lista, e
                    // com dois o Enter não fazia nada.
                    onAccepted: {
                        if (modeloFiltrado.count === 0)
                            return ;
                        telaPizzas.adicionarDestacado();
                        campoBusca.text = "";
                    }
                }

                // SELEÇÃO DE TAMANHO (3 Opções Exclusivas com fallback para Grande)
                Rectangle {
                    width: parent.width
                    height: 50
                    color: Estilo.global.surface
                    radius: Estilo.global.radius.md
                    border.color: Estilo.global.border

                    Row {
                        anchors.centerIn: parent
                        spacing: 18

                        Text {
                            text: "Tamanho:"
                            font.pixelSize: Estilo.global.fontSize.lg
                            font.bold: true
                            color: Estilo.global.text
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        // --- CHECKBOX GRANDE ---
                        CheckBox {
                            id: chkGrande

                            text: "Grande"
                            checked: tamanhoSelecionado === "Grande"
                            anchors.verticalCenter: parent.verticalCenter
                            enabled: true
                            onClicked: {
                                tamanhoSelecionado = "Grande";
                            }

                            contentItem: Text {
                                text: chkGrande.text
                                font.pixelSize: Estilo.global.fontSize.lg
                                font.bold: true
                                color: Estilo.global.text
                                leftPadding: chkGrande.indicator.width + chkGrande.spacing
                                verticalAlignment: Text.AlignVCenter
                            }

                            indicator: Rectangle {
                                implicitWidth: 20
                                implicitHeight: 20
                                x: chkGrande.leftPadding
                                y: parent.height / 2 - height / 2
                                radius: Estilo.global.radius.xs
                                border.color: chkGrande.checked ? Estilo.action.confirm.base : Estilo.global.textDisabled
                                border.width: Estilo.global.borderWidth.thick
                                color: chkGrande.checked ? Estilo.action.confirm.base : "transparent"

                                Icone {
                                    nome: "fa6s.check"
                                    cor: Estilo.global.textOnAccent
                                    tamanho: 12
                                    anchors.centerIn: parent
                                    visible: chkGrande.checked
                                }
                            }
                        }

                        // --- CHECKBOX BROTO ---
                        CheckBox {
                            id: chkBroto

                            text: "Broto"
                            checked: tamanhoSelecionado === "Broto"
                            anchors.verticalCenter: parent.verticalCenter
                            enabled: selecionados.length <= 2
                            onClicked: {
                                if (checked)
                                    tamanhoSelecionado = "Broto";
                                else
                                    tamanhoSelecionado = "Grande";
                            }

                            contentItem: Text {
                                text: chkBroto.text
                                font.pixelSize: Estilo.global.fontSize.lg
                                font.bold: true
                                color: chkBroto.enabled ? Estilo.global.text : Estilo.global.textDisabled
                                leftPadding: chkBroto.indicator.width + chkBroto.spacing
                                verticalAlignment: Text.AlignVCenter
                            }

                            indicator: Rectangle {
                                implicitWidth: 20
                                implicitHeight: 20
                                x: chkBroto.leftPadding
                                y: parent.height / 2 - height / 2
                                radius: Estilo.global.radius.xs
                                border.color: chkBroto.enabled ? (chkBroto.checked ? Estilo.action.confirm.base : Estilo.global.textDisabled) : Estilo.global.borderCard
                                border.width: Estilo.global.borderWidth.thick
                                color: chkBroto.enabled ? (chkBroto.checked ? Estilo.action.confirm.base : "transparent") : Estilo.global.inputDisabled

                                Icone {
                                    nome: "fa6s.check"
                                    cor: Estilo.global.textOnAccent
                                    tamanho: 12
                                    anchors.centerIn: parent
                                    visible: chkBroto.checked
                                }
                            }
                        }

                        // --- CHECKBOX MINI ---
                        CheckBox {
                            id: chkMini

                            text: "Mini"
                            checked: tamanhoSelecionado === "Mini"
                            anchors.verticalCenter: parent.verticalCenter
                            enabled: selecionados.length <= 2
                            onClicked: {
                                if (checked)
                                    tamanhoSelecionado = "Mini";
                                else
                                    tamanhoSelecionado = "Grande";
                            }

                            contentItem: Text {
                                text: chkMini.text
                                font.pixelSize: Estilo.global.fontSize.lg
                                font.bold: true
                                color: chkMini.enabled ? Estilo.global.text : Estilo.global.textDisabled
                                leftPadding: chkMini.indicator.width + chkMini.spacing
                                verticalAlignment: Text.AlignVCenter
                            }

                            indicator: Rectangle {
                                implicitWidth: 20
                                implicitHeight: 20
                                x: chkMini.leftPadding
                                y: parent.height / 2 - height / 2
                                radius: Estilo.global.radius.xs
                                border.color: chkMini.enabled ? (chkMini.checked ? Estilo.action.confirm.base : Estilo.global.textDisabled) : Estilo.global.borderCard
                                border.width: Estilo.global.borderWidth.thick
                                color: chkMini.enabled ? (chkMini.checked ? Estilo.action.confirm.base : "transparent") : Estilo.global.inputDisabled

                                Icone {
                                    nome: "fa6s.check"
                                    cor: Estilo.global.textOnAccent
                                    tamanho: 12
                                    anchors.centerIn: parent
                                    visible: chkMini.checked
                                }
                            }
                        }
                    }
                }

                ListView {
                    id: listaPizzasView

                    width: parent.width
                    // 225 é o que o cabeçalho, o contador e a busca ocupam acima
                    // dela; o piso evita que a lista suma numa janela baixa.
                    height: Math.max(160, parent.height - 225)
                    model: modeloFiltrado
                    spacing: Estilo.global.spacing.sm
                    clip: true
                    // Só o destaque do teclado: o realce visual mora no
                    // delegate (a lista não tem foco, quem tem é a busca).
                    currentIndex: -1
                    highlightFollowsCurrentItem: false

                    // 1. Adiciona a barra de rolagem à direita da lista
                    ScrollBar.vertical: ScrollBar {
                        policy: ScrollBar.AlwaysOn
                        active: true
                    }

                    delegate: Button {
                        id: btnItem

                        property bool checado: isSelecionado(model.nome)
                        // O sabor que as setas apontam e que o Enter escolhe.
                        readonly property bool destacado: index === listaPizzasView.currentIndex

                        // 2. Subtrai a largura da ScrollBar (aprox. 12px) para o botão não ficar embaixo dela
                        width: listaPizzasView.width - (listaPizzasView.ScrollBar.vertical.visible ? listaPizzasView.ScrollBar.vertical.width : 0)
                        padding: Estilo.global.padding.md
                        onClicked: {
                            var listaTemp = selecionados.slice();
                            if (checado) {
                                listaTemp = listaTemp.filter(function (item) {
                                    return item.nome !== model.nome;
                                });
                            } else {
                                if (listaTemp.length < limiteSabores)
                                    listaTemp.push({
                                        "nome": model.nome,
                                        "valorNum": parseValor(model.valor)
                                    });
                            }
                            selecionados = listaTemp;
                        }

                        contentItem: Row {
                            spacing: Estilo.global.spacing.md

                            Rectangle {
                                width: 20
                                height: 20
                                radius: Estilo.global.radius.xs
                                border.color: btnItem.checado ? Estilo.action.confirm.base : Estilo.global.textDisabled
                                border.width: Estilo.global.borderWidth.thick
                                color: btnItem.checado ? Estilo.action.confirm.base : "transparent"
                                anchors.verticalCenter: parent.verticalCenter

                                Icone {
                                    nome: "fa6s.check"
                                    cor: Estilo.global.textOnAccent
                                    tamanho: 12
                                    anchors.centerIn: parent
                                    visible: btnItem.checado
                                }
                            }

                            Text {
                                text: model.nome
                                font.pixelSize: Estilo.global.fontSize.lg
                                font.bold: true
                                color: Estilo.global.text
                                // Ajuste proporcional para não encostar nos preços
                                width: parent.width - 120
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

                        background: Rectangle {
                            radius: Estilo.global.radius.md
                            // O destacado (setas do teclado, alvo do Enter) tem
                            // borda própria: a cor de fundo continua dizendo se
                            // o sabor já entrou na pizza, que é outra coisa.
                            color: btnItem.checado ? Estilo.category.pizza.soft : (btnItem.down ? Estilo.global.surfacePressed : (btnItem.hovered || btnItem.destacado ? Estilo.global.surfaceHover : Estilo.global.surface))
                            border.color: btnItem.destacado ? Estilo.category.pizza.pressed : (btnItem.checado ? Estilo.action.confirm.base : Estilo.global.border)
                            border.width: (btnItem.destacado || btnItem.checado) ? 2 : 1
                        }
                    }
                }
            }

            // ================= COLUNA DA DIREITA (Visualização, Legenda e Total) =================
            Column {
                Layout.preferredWidth: telaPizzas.larguraColunaDireita
                Layout.preferredHeight: telaPizzas.alturaColunaDireita
                Layout.alignment: Qt.AlignTop
                spacing: Estilo.global.spacing.lg

                // 1. Painel da Pizza Visual
                Rectangle {
                    width: parent.width
                    height: 210
                    color: Estilo.global.surface
                    radius: Estilo.global.radius.lg
                    border.color: Estilo.global.borderCard

                    Canvas {
                        id: canvasPizza

                        width: 160
                        height: 160
                        anchors.centerIn: parent
                        onPaint: {
                            var ctx = getContext("2d");
                            ctx.reset();
                            var centroX = width / 2;
                            var centroY = height / 2;
                            var raio = width / 2 - 5;
                            // Massa e Borda
                            ctx.beginPath();
                            ctx.arc(centroX, centroY, raio, 0, 2 * Math.PI);
                            ctx.fillStyle = Estilo.illustration.pizzaDough;
                            ctx.fill();
                            ctx.lineWidth = 6;
                            ctx.strokeStyle = Estilo.illustration.pizzaCrust;
                            ctx.stroke();
                            var qtd = selecionados.length;
                            if (qtd === 0)
                                return;

                            var anguloFatia = (2 * Math.PI) / qtd;
                            for (var i = 0; i < qtd; i++) {
                                var inicio = i * anguloFatia - (Math.PI / 2);
                                if (qtd > 1) {
                                    ctx.beginPath();
                                    ctx.moveTo(centroX, centroY);
                                    ctx.lineTo(centroX + raio * Math.cos(inicio), centroY + raio * Math.sin(inicio));
                                    ctx.lineWidth = 2;
                                    ctx.strokeStyle = Estilo.illustration.pizzaSliceLine;
                                    ctx.stroke();
                                }
                                var anguloMeio = inicio + (anguloFatia / 2);
                                var distTexto = raio * 0.55;
                                var posX = centroX + distTexto * Math.cos(anguloMeio);
                                var posY = centroY + distTexto * Math.sin(anguloMeio);
                                ctx.font = "bold 18px sans-serif";
                                ctx.fillStyle = Estilo.illustration.pizzaSliceLine;
                                ctx.textAlign = "center";
                                ctx.textBaseline = "middle";
                                ctx.fillText((i + 1).toString(), posX, posY);
                            }
                        }

                        Connections {
                            function onSelecionadosChanged() {
                                canvasPizza.requestPaint();
                            }

                            target: telaPizzas
                        }
                    }
                }

                // 2. Legenda dos Sabores
                Rectangle {
                    width: parent.width
                    height: 110
                    color: Estilo.global.surface
                    radius: Estilo.global.radius.lg
                    border.color: Estilo.global.borderCard
                    clip: true

                    Column {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: Estilo.global.spacing.xs

                        Text {
                            text: "LEGENDA (" + tamanhoSelecionado.toUpperCase() + ")"
                            font.pixelSize: Estilo.global.fontSize.xs
                            font.bold: true
                            color: Estilo.global.textSecondary
                        }

                        Text {
                            text: "Nenhum sabor selecionado"
                            font.pixelSize: Estilo.global.fontSize.md
                            color: Estilo.global.textDisabled
                            font.italic: true
                            visible: selecionados.length === 0
                        }

                        Repeater {
                            model: selecionados

                            Row {
                                spacing: Estilo.global.spacing.md
                                width: parent.width

                                Rectangle {
                                    width: 18
                                    height: 18
                                    radius: Estilo.global.radius.md
                                    color: Estilo.action.danger.base
                                    anchors.verticalCenter: parent.verticalCenter

                                    Text {
                                        text: index + 1
                                        color: Estilo.global.textOnAccent
                                        font.pixelSize: Estilo.global.fontSize.xs
                                        font.bold: true
                                        anchors.centerIn: parent
                                    }
                                }

                                Text {
                                    text: modelData.nome
                                    font.pixelSize: Estilo.global.fontSize.md
                                    font.bold: true
                                    color: Estilo.global.text
                                    width: parent.width - 100
                                    elide: Text.ElideRight
                                    anchors.verticalCenter: parent.verticalCenter
                                }

                                Text {
                                    text: "R$ " + modelData.valorNum.toFixed(2).replace(".", ",")
                                    font.pixelSize: Estilo.global.fontSize.sm
                                    color: Estilo.global.textSecondary
                                    anchors.verticalCenter: parent.verticalCenter
                                }
                            }
                        }
                    }
                }

                // 3. Botão para fechar a pizza atual e começar a próxima, sem
                // sair desta tela — é isso que permite montar mais de uma pizza
                // de uma vez.
                Button {
                    id: btnAdicionarPizza

                    width: parent.width
                    height: 42
                    enabled: selecionados.length > 0
                    onClicked: adicionarPizzaAtual()

                    contentItem: Row {
                        spacing: Estilo.global.spacing.xs
                        anchors.centerIn: parent
                        opacity: btnAdicionarPizza.enabled ? 1 : Estilo.global.opacity.subtle

                        Icone {
                            nome: "fa6s.plus"
                            cor: Estilo.global.textOnAccent
                            tamanho: 14
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        Text {
                            text: "Adicionar Pizza (" + tamanhoSelecionado + ")"
                            font.pixelSize: Estilo.global.fontSize.lg
                            font.family: Estilo.global.fontFamily.title
                            color: Estilo.global.textOnAccent
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    background: Rectangle {
                        radius: Estilo.global.radius.pill
                        color: !btnAdicionarPizza.enabled ? Estilo.global.surfaceDisabled : (btnAdicionarPizza.down ? Estilo.action.confirm.pressed : (btnAdicionarPizza.hovered ? Estilo.action.confirm.hover : Estilo.action.confirm.base))
                        border.color: !btnAdicionarPizza.enabled ? Estilo.global.surfaceDisabled : Estilo.action.confirm.border
                        border.width: Estilo.global.borderWidth.hairline
                    }
                }

                // 3.1. Borda/adicional só fazem sentido numa pizza que já tem
                // sabores e tamanho fechados — por isso opera sobre
                // pizzasMontadas, não sobre a pizza em andamento (selecionados).
                Button {
                    id: btnAdicionaisBordas

                    width: parent.width
                    height: 42
                    enabled: pizzasMontadas.length > 0
                    onClicked: popupAdicionaisBordas.open()

                    contentItem: Row {
                        spacing: Estilo.global.spacing.xs
                        anchors.centerIn: parent
                        opacity: btnAdicionaisBordas.enabled ? 1 : Estilo.global.opacity.subtle

                        Icone {
                            nome: "fa6s.plus"
                            cor: Estilo.global.textOnAccent
                            tamanho: 14
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        Text {
                            text: "Adicionais ou Bordas"
                            font.pixelSize: Estilo.global.fontSize.lg
                            font.family: Estilo.global.fontFamily.title
                            color: Estilo.global.textOnAccent
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    background: Rectangle {
                        radius: Estilo.global.radius.pill
                        color: !btnAdicionaisBordas.enabled ? Estilo.global.surfaceDisabled : (btnAdicionaisBordas.down ? Estilo.category.adicional.pressed : (btnAdicionaisBordas.hovered ? Estilo.category.adicional.hover : Estilo.category.adicional.base))
                        border.color: !btnAdicionaisBordas.enabled ? Estilo.global.surfaceDisabled : Estilo.category.adicional.pressed
                        border.width: Estilo.global.borderWidth.hairline
                    }
                }

                // 4. Pizzas já adicionadas ao pedido — cada uma pode ser
                // removida individualmente antes de confirmar.
                Rectangle {
                    width: parent.width
                    // O que sobra da coluna depois dos blocos de altura fixa (ver
                    // telaPizzas.alturaBlocosDireita).
                    height: Math.max(120, parent.height - telaPizzas.alturaBlocosDireita)
                    color: Estilo.global.surface
                    radius: Estilo.global.radius.lg
                    border.color: Estilo.global.borderCard
                    clip: true

                    Column {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: Estilo.global.spacing.xs

                        Text {
                            text: "PIZZAS ADICIONADAS"
                            font.pixelSize: Estilo.global.fontSize.xs
                            font.bold: true
                            color: Estilo.global.textSecondary
                        }

                        Text {
                            text: "Nenhuma pizza adicionada ainda"
                            font.pixelSize: Estilo.global.fontSize.md
                            color: Estilo.global.textDisabled
                            font.italic: true
                            visible: pizzasMontadas.length === 0
                        }

                        Flickable {
                            width: parent.width
                            height: parent.height - 24
                            clip: true
                            contentHeight: colunaPizzasMontadas.height
                            visible: pizzasMontadas.length > 0
                            boundsBehavior: Flickable.StopAtBounds

                            ScrollBar.vertical: ScrollBar {
                                policy: ScrollBar.AsNeeded
                            }

                            Column {
                                id: colunaPizzasMontadas

                                width: parent.width
                                spacing: Estilo.global.spacing.xs

                                Repeater {
                                    model: pizzasMontadas

                                    // Badge do tamanho e sabores ficam à esquerda; valor e botão de
                                    // remover são ancorados na borda direita do cartão (posição
                                    // fixa), em vez de entrarem num Row somado aos sabores — assim
                                    // eles nunca "vazam" para fora do retângulo, e o texto dos
                                    // sabores ocupa exatamente o espaço que sobra entre o badge e o
                                    // valor (mesmo padrão usado em Lanches.qml).
                                    Rectangle {
                                        id: itemPizzaMontada

                                        width: colunaPizzasMontadas.width
                                        height: 40
                                        radius: Estilo.global.radius.md
                                        color: Estilo.global.background
                                        border.color: Estilo.global.borderCard
                                        clip: true

                                        Rectangle {
                                            id: badgeTamanhoPizzaMontada

                                            radius: Estilo.global.radius.sm
                                            width: textoBadgeTamanho.implicitWidth + 14
                                            height: textoBadgeTamanho.implicitHeight + 6
                                            color: Estilo.action.danger.base
                                            anchors.left: parent.left
                                            anchors.leftMargin: 8
                                            anchors.verticalCenter: parent.verticalCenter

                                            Text {
                                                id: textoBadgeTamanho

                                                text: modelData.tamanho
                                                color: Estilo.global.textOnAccent
                                                font.bold: true
                                                font.pixelSize: Estilo.global.fontSize.xs
                                                anchors.centerIn: parent
                                            }
                                        }

                                        // Remove só esta pizza montada.
                                        Button {
                                            id: btnRemoverPizzaMontada

                                            width: 22
                                            height: 22
                                            padding: 0
                                            anchors.right: parent.right
                                            anchors.rightMargin: 5
                                            anchors.verticalCenter: parent.verticalCenter
                                            onClicked: removerPizzaMontada(index)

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
                                            id: textoValorPizzaMontada

                                            text: "R$ " + valorFinalPizza(modelData).toFixed(2).replace(".", ",")
                                            font.pixelSize: Estilo.global.fontSize.sm
                                            color: Estilo.global.textSecondary
                                            anchors.right: btnRemoverPizzaMontada.left
                                            anchors.rightMargin: 8
                                            anchors.verticalCenter: parent.verticalCenter
                                        }

                                        Text {
                                            text: modelData.sabores.map(function (s) {
                                                return s.nome;
                                            }).join(" / ") + resumoExtrasPizza(modelData)
                                            font.pixelSize: Estilo.global.fontSize.md
                                            font.bold: true
                                            color: Estilo.global.text
                                            anchors.left: badgeTamanhoPizzaMontada.right
                                            anchors.leftMargin: 8
                                            anchors.right: textoValorPizzaMontada.left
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
                        enabled: telaPizzas.podeConfirmar
                        // O que ele faz mora em telaPizzas.confirmarPedido(),
                        // porque o Ctrl+Enter chama exatamente a mesma coisa.
                        onClicked: telaPizzas.confirmarPedido()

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
                            color: !btnConfirmar.enabled ? Estilo.global.surfaceDisabled : (btnConfirmar.down ? Estilo.action.confirm.pressed : (btnConfirmar.hovered ? Estilo.action.confirm.hover : Estilo.action.confirm.base))
                            border.color: !btnConfirmar.enabled ? Estilo.global.surfaceDisabled : Estilo.action.confirm.border
                            border.width: Estilo.global.borderWidth.hairline
                        }
                    }
                }
            }
        }

    }

    background: Rectangle {
        color: Estilo.global.background
        radius: Estilo.global.radius.xl
    }
}

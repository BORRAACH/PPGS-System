.pragma library

// Busca aproximada: o plano B das barras de pesquisa quando o termo digitado
// não casa com NADA — "farngo" em vez de "frango", "cocacloa" em vez de
// "coca-cola". Sem isto, uma letra trocada de lugar zerava a lista.
//
// QUANDO RODA. Só depois que a busca exata de cada tela (substring sobre o
// texto normalizado) devolveu zero itens. O caminho comum, de quem digita
// certo, não passa por aqui e não ficou um milissegundo mais caro.
//
// O QUE MEDE, por palavra do termo contra a palavra mais parecida do alvo:
//   1. "comuns": quantas letras do termo existem no alvo, contando repetição
//      (interseção de multiconjunto) — "farngo" x "frango" = 6. É barato,
//      O(m + n), e serve de filtro: a palavra que não tem ao menos 60% das
//      letras da palavra do termo nem chega à etapa 2.
//   2. "ordem": a maior subsequência comum (LCS) — quantas dessas letras
//      aparecem na MESMA ordem. "farngo" x "frango" = 5 ("frngo"), enquanto
//      um anagrama embaralhado fica bem abaixo. Desempata quem tem as mesmas
//      letras: aparece antes quem tem a ordem mais parecida com o que foi
//      digitado.
//   3. "palavra": em que palavra do alvo o par foi achado (0 = a primeira).
//      Com letras e ordem empatadas, o nome que COMEÇA com a palavra
//      procurada vem antes: "fargo" põe "Frango" e "Frango Bacon" na frente
//      de "Catu Frango" — antes o empate caía na ordem alfabética, e "Catu"
//      ganhava de "Frango" só por começar com C.
//   4. "distancia": diferença de tamanho entre a palavra do termo e a do
//      alvo, o último critério — "frango" está mais perto de "farngo" que
//      "frangolino".
//
// POR PALAVRA, e não contra o texto inteiro: comparar com o nome todo de
// "Frango com Catupiry e Bacon" daria vantagem a nome comprido só por ter mais
// letras, e o custo da LCS cresce com o tamanho do alvo. Cada palavra do termo
// procura a melhor palavra do alvo, e o item só entra se TODAS as palavras do
// termo acharem par — mesma regra da busca exata de várias palavras
// (services/buscaCardapio.py).
//
// Espelhado em services/buscaAproximada.py (Ctrl+S e lançamento rápido): as
// duas implementações têm que dar a mesma ordem, senão a mesma palavra errada
// acha coisas diferentes na tela de Pizzas e no Ctrl+S.

// Abaixo disto o termo é curto demais para "parecer" com algo: com 1 ou 2
// letras quase tudo casa por substring, e o que não casa não tem o que
// aproximar.
var MINIMO_LETRAS = 3;

// Fração das letras de cada palavra do termo que precisa existir na palavra
// do alvo. Abaixo disso o item fica de fora (decisão do usuário: esconder os
// fracos em vez de mostrar a lista inteira ordenada).
var FRACAO_MINIMA = 0.6;

// Contador de letras reutilizado entre chamadas, indexado pelo código do
// caractere. Alocado uma vez: criar um objeto/array por palavra comparada
// seria lixo para o coletor a cada tecla. Fica sempre zerado entre usos.
var _contagem = new Int32Array(65536);

// Linha única da DP da LCS, também reutilizada; cresce se aparecer palavra
// maior que ela.
var _linha = new Int32Array(64);

function _palavras(texto) {
    var partes = (texto || "").split(/\s+/);
    var resultado = [];
    for (var i = 0; i < partes.length; i++)
        if (partes[i] !== "")
            resultado.push(partes[i]);
    return resultado;
}

// O termo tem letras suficientes para acionar a busca aproximada?
// `termo` já normalizado (Texto.normalizar).
function aciona(termo) {
    var palavras = _palavras(termo);
    var letras = 0;
    for (var i = 0; i < palavras.length; i++)
        letras += palavras[i].length;
    return letras >= MINIMO_LETRAS;
}

// Letras de `palavraTermo` presentes em `palavraAlvo`, com repetição.
function _comuns(palavraTermo, palavraAlvo) {
    var i;
    for (i = 0; i < palavraTermo.length; i++)
        _contagem[palavraTermo.charCodeAt(i)]++;

    var total = 0;
    for (i = 0; i < palavraAlvo.length; i++) {
        var c = palavraAlvo.charCodeAt(i);
        if (_contagem[c] > 0) {
            _contagem[c]--;
            total++;
        }
    }

    // Devolve o contador a zero: só as posições que o termo tocou.
    for (i = 0; i < palavraTermo.length; i++)
        _contagem[palavraTermo.charCodeAt(i)] = 0;

    return total;
}

// Maior subsequência comum, com uma linha só de DP: O(m·n) de tempo e O(m)
// de memória, onde m é o tamanho da palavra do termo.
function _lcs(a, b) {
    var m = a.length;
    if (_linha.length < m + 1)
        _linha = new Int32Array(m + 1);

    var j;
    for (j = 0; j <= m; j++)
        _linha[j] = 0;

    for (var i = 0; i < b.length; i++) {
        var c = b.charCodeAt(i);
        var diagonal = 0;
        for (j = 1; j <= m; j++) {
            var acima = _linha[j];
            if (a.charCodeAt(j - 1) === c)
                _linha[j] = diagonal + 1;
            else if (_linha[j - 1] > acima)
                _linha[j] = _linha[j - 1];
            diagonal = acima;
        }
    }

    return _linha[m];
}

// Pontua `alvo` contra `termo` (os dois já normalizados). Devolve
// {comuns, ordem, palavra, distancia}, ou null quando o alvo não passa no limiar.
function pontuar(termo, alvo) {
    return _pontuarPalavras(_palavras(termo), _palavras(alvo));
}

function _pontuarPalavras(palavrasTermo, palavrasAlvo) {
    if (palavrasTermo.length === 0 || palavrasAlvo.length === 0)
        return null;

    var comuns = 0;
    var ordem = 0;
    var palavra = 0;
    var distancia = 0;

    for (var t = 0; t < palavrasTermo.length; t++) {
        var termo = palavrasTermo[t];
        var minimo = Math.ceil(termo.length * FRACAO_MINIMA);
        var melhorComuns = -1;
        var melhorOrdem = -1;
        var melhorPalavra = 0;
        var melhorDistancia = 0;

        for (var a = 0; a < palavrasAlvo.length; a++) {
            var alvo = palavrasAlvo[a];
            var c = _comuns(termo, alvo);
            // A etapa barata decide se a cara roda.
            if (c < minimo || c < melhorComuns)
                continue;

            var o = _lcs(termo, alvo);
            var d = Math.abs(alvo.length - termo.length);
            // Mesmo critério da ordenação final (ver comparar): com letras e
            // ordem empatadas fica a palavra que veio antes, porque o laço
            // anda do começo do alvo para o fim e só troca quando melhora.
            if (c > melhorComuns || o > melhorOrdem) {
                melhorComuns = c;
                melhorOrdem = o;
                melhorPalavra = a;
                melhorDistancia = d;
            }
        }

        // Uma palavra do termo sem par derruba o item inteiro.
        if (melhorComuns < 0)
            return null;

        comuns += melhorComuns;
        ordem += melhorOrdem;
        palavra += melhorPalavra;
        distancia += melhorDistancia;
    }

    return {
        "comuns": comuns,
        "ordem": ordem,
        "palavra": palavra,
        "distancia": distancia
    };
}

// Mais parecido primeiro: mais letras em comum, depois ordem mais parecida,
// depois o par achado mais perto do começo do alvo, depois tamanho mais
// próximo. 0 = empate.
function comparar(a, b) {
    return (b.comuns - a.comuns) || (b.ordem - a.ordem) || (a.palavra - b.palavra) || (a.distancia - b.distancia);
}

// Os `itens` que passam no limiar, do mais parecido com `termo` para o menos.
//
// `termo` já normalizado; `textoDe(item)` devolve o texto normalizado em que
// procurar. `desempate(a, b)` decide entre itens igualmente parecidos — sem
// ele, vale a ordem em que vieram. O desempate é sempre explícito porque o
// sort() do motor de JavaScript do Qt não é estável (ver
// pages/consulta/BuscaComandas.js:_achatar).
function ordenar(itens, termo, textoDe, desempate) {
    if (!aciona(termo))
        return [];

    var palavrasTermo = _palavras(termo);
    var achados = [];
    for (var i = 0; i < itens.length; i++) {
        var pontos = _pontuarPalavras(palavrasTermo, _palavras(textoDe(itens[i])));
        if (pontos !== null)
            achados.push({
                "item": itens[i],
                "pontos": pontos,
                "posicao": i
            });
    }

    achados.sort(function (a, b) {
        return comparar(a.pontos, b.pontos) || (desempate ? desempate(a.item, b.item) : 0) || (a.posicao - b.posicao);
    });

    var resultado = new Array(achados.length);
    for (var k = 0; k < achados.length; k++)
        resultado[k] = achados[k].item;
    return resultado;
}

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import estilo 1.0
import "../../components"

// O que o site mostra da loja (ver services/lojaSite.py). Cardápio, promoções,
// combos e taxas dos bairros não estão aqui: são os mesmos das telas de venda.
//
// Esgotado e "nunca entregamos" valem na hora, sem "Salvar": quem marca está no
// meio do movimento.
Page {
    id: telaLojaSite

    objectName: "telaLojaSite"

    property var ajustes: ({})
    property var itens: []
    property var bairros: []
    property string erro: ""
    readonly property var dias: ["Domingo", "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"]

    function carregar() {
        telaLojaSite.ajustes = pedidosWebController.ajustesDaLoja();
        telaLojaSite.itens = pedidosWebController.itensDaLoja();
        telaLojaSite.bairros = pedidosWebController.bairrosDaLoja();
    }

    function semAcento(texto) {
        return texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim().toLowerCase();
    }

    function salvar() {
        var horarios = {};
        for (var i = 0; i < repetidorDias.count; i++)
            horarios[String(i)] = repetidorDias.itemAt(i).horario();
        telaLojaSite.erro = pedidosWebController.salvarAjustesDaLoja({
            "whatsapp": campoWhatsapp.text,
            "aceitaPedidos": aceitaPedidos.checked,
            "aceitaReservas": aceitaReservas.checked,
            "pedidoMinimo": campoMinimo.text,
            "cidades": campoCidades.text.split(","),
            "horarios": horarios,
            "reserva": {
                "antecedenciaMin": campoAntecedencia.value,
                "dias": campoDias.value,
                "pessoas": campoPessoas.value
            }
        });
        if (telaLojaSite.erro === "") {
            telaLojaSite.carregar();
            filaNotificacoes.notificar("Dados do site salvos", true);
        }
    }

    Component.onCompleted: carregar()

    FilaNotificacoes {
        id: filaNotificacoes
    }

    background: Rectangle {
        color: Estilo.global.background
        radius: Estilo.global.radius.xl
    }

    component Titulo: Text {
        font.pixelSize: Estilo.global.fontSize.xl
        font.bold: true
        color: Estilo.global.text
    }

    component Ajuda: Text {
        Layout.fillWidth: true
        wrapMode: Text.WordWrap
        font.pixelSize: Estilo.global.fontSize.sm
        color: Estilo.global.textSecondary
    }

    component Campo: ColumnLayout {
        property string rotulo: ""
        property alias text: entrada.text
        property alias placeholderText: entrada.placeholderText

        Layout.fillWidth: true
        spacing: 2

        Text {
            text: parent.rotulo
            font.pixelSize: Estilo.global.fontSize.sm
            color: Estilo.global.text
        }

        CampoTexto {
            id: entrada

            Layout.fillWidth: true
            Accessible.name: parent.rotulo
        }
    }

    component Numero: RowLayout {
        property string antes: ""
        property string depois: ""
        property alias value: numero.value
        property alias to: numero.to

        spacing: Estilo.global.spacing.sm

        Text {
            text: parent.antes
            font.pixelSize: Estilo.global.fontSize.md
            color: Estilo.global.text
        }

        SpinnerCopias {
            id: numero

            Layout.preferredWidth: 100
            Accessible.name: parent.antes + " " + parent.depois
        }

        Text {
            text: parent.depois
            font.pixelSize: Estilo.global.fontSize.md
            color: Estilo.global.text
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: Estilo.global.spacing.lg

        RowLayout {
            Layout.fillWidth: true
            spacing: Estilo.global.spacing.md

            Botao {
                text: "Voltar"
                nomeIcone: "fa6s.arrow-left"
                variante: "ghost"
                onClicked: telaLojaSite.StackView.view.pop()
            }

            Text {
                Layout.fillWidth: true
                text: "Loja no site"
                font.pixelSize: Estilo.global.fontSize.title
                font.family: Estilo.global.fontFamily.title
                color: Estilo.global.text
            }

            Botao {
                text: "Salvar"
                nomeIcone: "fa6s.check"
                onClicked: telaLojaSite.salvar()
            }
        }

        Text {
            Layout.fillWidth: true
            visible: telaLojaSite.erro !== ""
            text: telaLojaSite.erro
            wrapMode: Text.WordWrap
            font.bold: true
            font.pixelSize: Estilo.global.fontSize.md
            color: Estilo.status.error.content
        }

        Flickable {
            id: rolagem

            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentHeight: colunas.implicitHeight
            boundsBehavior: Flickable.StopAtBounds

            ScrollBar.vertical: ScrollBar {
                policy: ScrollBar.AsNeeded
            }

            GridLayout {
                id: colunas

                width: rolagem.width - Estilo.global.padding.lg
                columns: width < 820 ? 1 : 2
                columnSpacing: Estilo.global.spacing.xxl
                rowSpacing: Estilo.global.spacing.xxl

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.alignment: Qt.AlignTop
                    spacing: Estilo.global.spacing.md

                    Titulo {
                        text: "Atendimento pelo site"
                    }

                    Switch {
                        id: aceitaPedidos

                        text: "Receber pedidos"
                        checked: telaLojaSite.ajustes.aceitaPedidos === true
                    }

                    Switch {
                        id: aceitaReservas

                        text: "Receber reservas de mesa"
                        checked: telaLojaSite.ajustes.aceitaReservas === true
                    }

                    Ajuda {
                        text: "Desligue para pausar. O cardápio continua no ar, e o cliente é avisado."
                    }

                    Campo {
                        id: campoWhatsapp

                        rotulo: "WhatsApp da loja, com DDD"
                        placeholderText: "(12) 99999-9999"
                        text: telaLojaSite.ajustes.whatsapp || ""
                    }

                    Titulo {
                        text: "Entrega"
                    }

                    Campo {
                        id: campoMinimo

                        rotulo: "Pedido mínimo (R$)"
                        text: telaLojaSite.ajustes.pedidoMinimo || ""
                    }

                    Campo {
                        id: campoCidades

                        rotulo: "Cidades vizinhas atendidas, separadas por vírgula"
                        placeholderText: "Em branco, só a cidade da pizzaria"
                        text: (telaLojaSite.ajustes.cidades || []).join(", ")
                    }

                    Titulo {
                        text: "Bairros em que nunca entregamos"
                    }

                    Ajuda {
                        text: "Marque estes bairros: o site recusa na hora e aprende com eles. Um bairro sem taxa, tão longe quanto os marcados, também é recusado. Os outros entram com a taxa a confirmar."
                    }

                    CampoTexto {
                        id: buscaBairro

                        Layout.fillWidth: true
                        placeholderText: "Procurar um bairro"
                        Accessible.name: placeholderText
                    }

                    Repeater {
                        // Sem busca, só os marcados. Um nome que ninguém conhece
                        // ainda pode ser marcado do jeito que foi escrito.
                        model: {
                            var termo = telaLojaSite.semAcento(buscaBairro.text);
                            var achados = telaLojaSite.bairros.filter(function (b) {
                                return termo === "" ? b.nunca : telaLojaSite.semAcento(b.nome).indexOf(termo) >= 0;
                            });
                            if (termo.length >= 3 && achados.length === 0)
                                return [{ "nome": buscaBairro.text.trim(), "nunca": false, "resumo": "bairro novo" }];
                            return termo === "" ? achados : achados.slice(0, 12);
                        }

                        delegate: CheckBox {
                            required property var modelData

                            text: modelData.nome + " (" + modelData.resumo + ")"
                            checked: modelData.nunca
                            onToggled: {
                                if (!pedidosWebController.marcarNuncaEntregamos(modelData.nome, checked))
                                    filaNotificacoes.notificar("Não foi possível marcar " + modelData.nome + ".", false);
                                telaLojaSite.bairros = pedidosWebController.bairrosDaLoja();
                            }
                        }
                    }

                    Titulo {
                        text: "Limites da reserva"
                    }

                    Numero {
                        id: campoAntecedencia

                        antes: "Pelo menos"
                        depois: "minutos antes"
                        to: 1440
                        value: telaLojaSite.ajustes.reserva ? telaLojaSite.ajustes.reserva.antecedenciaMin : 60
                    }

                    Numero {
                        id: campoDias

                        antes: "Até"
                        depois: "dias à frente"
                        to: 365
                        value: telaLojaSite.ajustes.reserva ? telaLojaSite.ajustes.reserva.dias : 30
                    }

                    Numero {
                        id: campoPessoas

                        antes: "Até"
                        depois: "pessoas"
                        to: 500
                        value: telaLojaSite.ajustes.reserva ? telaLojaSite.ajustes.reserva.pessoas : 30
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.alignment: Qt.AlignTop
                    spacing: Estilo.global.spacing.md

                    Titulo {
                        text: "Horário de funcionamento"
                    }

                    Repeater {
                        id: repetidorDias

                        model: telaLojaSite.dias

                        delegate: RowLayout {
                            id: linhaDia

                            required property string modelData
                            required property int index
                            readonly property var salvo: (telaLojaSite.ajustes.horarios || {})[String(index)] || null

                            function horario() {
                                return abre.checked ? { "abre": das.text, "fecha": ate.text } : null;
                            }

                            Layout.fillWidth: true
                            spacing: Estilo.global.spacing.sm

                            Switch {
                                id: abre

                                Layout.preferredWidth: 150
                                text: linhaDia.modelData
                                checked: linhaDia.salvo !== null
                            }

                            CampoTexto {
                                id: das

                                Layout.preferredWidth: 90
                                enabled: abre.checked
                                text: linhaDia.salvo ? linhaDia.salvo.abre : "19:00"
                                maximumLength: 5
                                Accessible.name: linhaDia.modelData + ", abre às"
                            }

                            Text {
                                text: "até"
                                font.pixelSize: Estilo.global.fontSize.md
                                color: Estilo.global.text
                            }

                            CampoTexto {
                                id: ate

                                Layout.preferredWidth: 90
                                enabled: abre.checked
                                text: linhaDia.salvo ? linhaDia.salvo.fecha : "23:59"
                                maximumLength: 5
                                Accessible.name: linhaDia.modelData + ", fecha às"
                            }
                        }
                    }

                    Ajuda {
                        text: "Se fecha depois da meia-noite, escreva a hora normalmente, como 19:00 até 01:30."
                    }

                    Titulo {
                        text: "Esgotados hoje"
                    }

                    Ajuda {
                        text: "Marque o que acabou: o site para de vender na hora. Desmarque quando voltar."
                    }

                    CampoTexto {
                        id: buscaItem

                        Layout.fillWidth: true
                        placeholderText: "Procurar um item do cardápio"
                        Accessible.name: placeholderText
                    }

                    Repeater {
                        // Sem busca, só o que já está marcado: o cardápio todo
                        // passa de cem itens.
                        model: {
                            var termo = buscaItem.text.trim().toLowerCase();
                            return telaLojaSite.itens.filter(function (i) {
                                return termo === "" ? i.esgotado : i.nome.toLowerCase().indexOf(termo) >= 0;
                            }).slice(0, 12);
                        }

                        delegate: CheckBox {
                            required property var modelData

                            text: modelData.nome + " (" + modelData.grupo + ")"
                            checked: modelData.esgotado
                            onToggled: {
                                if (!pedidosWebController.marcarEsgotado(modelData.codigo, checked))
                                    filaNotificacoes.notificar("Não foi possível marcar " + modelData.nome + ".", false);
                                telaLojaSite.itens = pedidosWebController.itensDaLoja();
                            }
                        }
                    }
                }
            }
        }
    }
}

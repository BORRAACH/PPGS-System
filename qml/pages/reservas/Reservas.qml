import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import estilo 1.0
import "../../components"
import "../../components/DestinoPedido.js" as Destino

// Agenda de reservas de mesa, a mesma em todas as máquinas (ver
// services/rede/reservas.py). O cliente do site escolhe dia, hora e quantas
// pessoas; quem escolhe a mesa é o atendente, ao confirmar.
//
// Nada aqui apaga uma reserva: cancelar e "não veio" podem ser desfeitos.
//
// Text.PlainText em tudo o que o cliente escreveu: ver PedidosWeb.qml.
Page {
    id: telaReservas

    objectName: "telaReservas"

    property var reservas: []
    property bool verAnteriores: false
    property bool criando: false
    property string erroDaNova: ""

    readonly property var rotulos: ({
        "aguardando": "Esperando a confirmação pelo WhatsApp",
        "confirmada": "Confirmada",
        "chegou": "Chegou",
        "cancelada": "Cancelada",
        "nao_veio": "Não veio"
    })

    function recarregar() {
        telaReservas.reservas = reservasController.listar().filter(function (r) {
            return telaReservas.verAnteriores ? r.passou : !r.passou;
        });
    }

    function nomeDoDia(dia) {
        var partes = dia.split("-");
        var data = new Date(Number(partes[0]), Number(partes[1]) - 1, Number(partes[2]));
        var hoje = new Date();
        hoje.setHours(0, 0, 0, 0);
        var distancia = Math.round((data - hoje) / 86400000);
        var semana = ["Domingo", "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"][data.getDay()];
        return (distancia === 0 ? "Hoje" : distancia === 1 ? "Amanhã" : semana) + ", " + partes[2] + "/" + partes[1];
    }

    function mudar(codigo, estado) {
        if (!reservasController.mudarEstado(codigo, estado))
            filaNotificacoes.notificar("Não foi possível alterar a reserva #" + codigo + ". Tente de novo.", false);
    }

    function chegou(reserva) {
        if (!reservasController.mudarEstado(reserva.codigo, "chegou")) {
            filaNotificacoes.notificar("Não foi possível alterar a reserva #" + reserva.codigo + ". Tente de novo.", false);
            return;
        }
        var aberta = salaoController.listarMesasAbertas().find(function (m) {
            return m.mesa === reserva.mesa;
        });
        telaReservas.StackView.view.push(raizProjeto + Destino.paginaDoTipo("Salão"), {
            "mesaInicialId": aberta ? aberta.id : "",
            "mesaNumeroInicial": reserva.mesa,
            "clienteInicial": reserva.nome
        });
    }

    function criar() {
        telaReservas.erroDaNova = reservasController.criar({
            "nome": campoNome.text,
            "telefone": campoTelefone.text,
            "dia": campoDia.text,
            "hora": campoHora.text,
            "pessoas": campoPessoas.value,
            "observacoes": campoObservacoes.text
        });
        if (telaReservas.erroDaNova !== "")
            return;
        [campoNome, campoTelefone, campoDia, campoHora, campoObservacoes].forEach(function (c) { c.clear(); });
        telaReservas.criando = false;
        telaReservas.verAnteriores = false;
        recarregar();
    }

    Component.onCompleted: recarregar()
    StackView.onActivated: recarregar()
    onVerAnterioresChanged: recarregar()

    Connections {
        target: reservasController

        function onReservasMudaram() {
            telaReservas.recarregar();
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
            spacing: Estilo.global.spacing.md

            Text {
                Layout.fillWidth: true
                text: telaReservas.verAnteriores ? "Reservas anteriores" : "Reservas"
                font.pixelSize: Estilo.global.fontSize.title
                font.family: Estilo.global.fontFamily.title
                color: Estilo.global.text
            }

            Botao {
                text: telaReservas.verAnteriores ? "Ver as próximas" : "Ver anteriores"
                variante: "ghost"
                onClicked: telaReservas.verAnteriores = !telaReservas.verAnteriores
            }

            Botao {
                visible: !telaReservas.criando
                text: "Nova reserva"
                nomeIcone: "fa6s.plus"
                onClicked: {
                    telaReservas.criando = true;
                    campoNome.forceActiveFocus();
                }
            }
        }

        // Para quem reservou por telefone ou direto no WhatsApp.
        Rectangle {
            Layout.fillWidth: true
            visible: telaReservas.criando
            implicitHeight: formulario.implicitHeight + 24
            radius: Estilo.global.radius.md
            color: Estilo.global.surface
            border.color: Estilo.global.borderCard

            ColumnLayout {
                id: formulario

                anchors.fill: parent
                anchors.margins: 12
                spacing: Estilo.global.spacing.md

                GridLayout {
                    Layout.fillWidth: true
                    columns: Responsivo.compacto ? 2 : 5
                    columnSpacing: Estilo.global.spacing.md
                    rowSpacing: Estilo.global.spacing.md

                    CampoTexto {
                        id: campoNome

                        Layout.fillWidth: true
                        placeholderText: "Nome"
                        maximumLength: 80
                        onAccepted: telaReservas.criar()
                    }

                    CampoTexto {
                        id: campoTelefone

                        Layout.fillWidth: true
                        placeholderText: "Telefone"
                        maximumLength: 30
                        onAccepted: telaReservas.criar()
                    }

                    CampoTexto {
                        id: campoDia

                        Layout.preferredWidth: 120
                        placeholderText: "Dia (24/12)"
                        maximumLength: 10
                        onAccepted: telaReservas.criar()
                    }

                    CampoTexto {
                        id: campoHora

                        Layout.preferredWidth: 130
                        placeholderText: "Hora (20:30)"
                        maximumLength: 5
                        onAccepted: telaReservas.criar()
                    }

                    RowLayout {
                        spacing: Estilo.global.spacing.sm

                        SpinnerCopias {
                            id: campoPessoas

                            Layout.preferredWidth: 90
                            to: 500
                            value: 2
                            Accessible.name: "Número de pessoas"
                        }

                        Text {
                            text: campoPessoas.value === 1 ? "pessoa" : "pessoas"
                            font.pixelSize: Estilo.global.fontSize.md
                            color: Estilo.global.text
                        }
                    }
                }

                CampoTexto {
                    id: campoObservacoes

                    Layout.fillWidth: true
                    placeholderText: "Observação (opcional)"
                    maximumLength: 300
                    onAccepted: telaReservas.criar()
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: Estilo.global.spacing.md

                    Text {
                        Layout.fillWidth: true
                        text: telaReservas.erroDaNova
                        wrapMode: Text.WordWrap
                        font.pixelSize: Estilo.global.fontSize.sm
                        font.bold: true
                        color: Estilo.status.error.content
                    }

                    Botao {
                        text: "Cancelar"
                        variante: "ghost"
                        onClicked: {
                            telaReservas.criando = false;
                            telaReservas.erroDaNova = "";
                        }
                    }

                    Botao {
                        text: "Salvar reserva"
                        onClicked: telaReservas.criar()
                    }
                }
            }
        }

        Text {
            visible: telaReservas.reservas.length === 0
            font.pixelSize: Estilo.global.fontSize.lg
            color: Estilo.global.textSecondary
            text: telaReservas.verAnteriores ? "Nenhuma reserva nos últimos 30 dias." : "Nenhuma reserva marcada."
        }

        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: Estilo.global.spacing.lg
            model: telaReservas.reservas
            boundsBehavior: Flickable.StopAtBounds

            ScrollBar.vertical: ScrollBar {
                policy: ScrollBar.AsNeeded
            }

            delegate: Column {
                id: cartao

                required property var modelData
                required property int index

                readonly property bool primeiraDoDia: index === 0 || telaReservas.reservas[index - 1].dia !== modelData.dia
                readonly property bool aberta: modelData.estado === "aguardando" || modelData.estado === "confirmada"
                // Outra reserva na mesa escolhida: pede um segundo clique.
                property string conflito: ""

                function confirmar() {
                    var mesa = escolhaMesa.value;
                    var outras = reservasController.naMesmaMesa(modelData.codigo, mesa);
                    if (outras.length > 0 && cartao.conflito === "") {
                        cartao.conflito = "A mesa " + mesa + " já está reservada às " + outras[0].hora + " para " + outras[0].nome + ".";
                        return;
                    }
                    if (!reservasController.confirmar(modelData.codigo, mesa))
                        filaNotificacoes.notificar("Não foi possível confirmar a reserva. Tente de novo.", false);
                }

                width: ListView.view.width
                spacing: Estilo.global.spacing.sm

                Text {
                    visible: cartao.primeiraDoDia
                    text: telaReservas.nomeDoDia(cartao.modelData.dia)
                    font.pixelSize: Estilo.global.fontSize.xl
                    font.bold: true
                    color: Estilo.global.text
                }

                Rectangle {
                    width: parent.width
                    implicitHeight: conteudo.implicitHeight + 24
                    radius: Estilo.global.radius.md
                    color: Estilo.global.surface
                    border.color: Estilo.global.borderCard

                    GridLayout {
                        id: conteudo

                        anchors.fill: parent
                        anchors.margins: 12
                        columns: Responsivo.compacto ? 1 : 2
                        columnSpacing: Estilo.global.spacing.xl
                        rowSpacing: Estilo.global.spacing.md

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
                                text: cartao.modelData.hora + " · " + cartao.modelData.nome + " · " + cartao.modelData.pessoas + (cartao.modelData.pessoas === 1 ? " pessoa" : " pessoas")
                            }

                            Text {
                                Layout.fillWidth: true
                                font.pixelSize: Estilo.global.fontSize.sm
                                font.bold: cartao.modelData.estado === "aguardando"
                                color: cartao.modelData.estado === "aguardando" ? Estilo.status.error.content : Estilo.global.text
                                text: telaReservas.rotulos[cartao.modelData.estado] + (cartao.modelData.mesa > 0 ? " · mesa " + cartao.modelData.mesa : "")
                            }

                            Text {
                                Layout.fillWidth: true
                                visible: cartao.modelData.observacoes !== ""
                                textFormat: Text.PlainText
                                wrapMode: Text.WordWrap
                                font.pixelSize: Estilo.global.fontSize.sm
                                color: Estilo.global.text
                                text: "Observação: " + cartao.modelData.observacoes
                            }

                            Text {
                                Layout.fillWidth: true
                                textFormat: Text.PlainText
                                elide: Text.ElideRight
                                font.pixelSize: Estilo.global.fontSize.xs
                                color: Estilo.global.textSecondary
                                text: "#" + cartao.modelData.codigo + (cartao.modelData.telefone !== "" ? " · " + cartao.modelData.telefone : "") + (cartao.modelData.origem === "site" ? " · pelo site" : "")
                            }

                            Text {
                                Layout.fillWidth: true
                                visible: cartao.conflito !== ""
                                textFormat: Text.PlainText
                                wrapMode: Text.WordWrap
                                font.pixelSize: Estilo.global.fontSize.sm
                                font.bold: true
                                color: Estilo.status.error.content
                                text: cartao.conflito
                            }
                        }

                        Flow {
                            Layout.fillWidth: Responsivo.compacto
                            spacing: Estilo.global.spacing.md

                            Text {
                                visible: cartao.aberta
                                height: escolhaMesa.height
                                verticalAlignment: Text.AlignVCenter
                                text: escolhaMesa.value > 0 ? "Mesa" : "Escolha a mesa"
                                font.pixelSize: Estilo.global.fontSize.md
                                color: Estilo.global.text
                            }

                            SpinnerCopias {
                                id: escolhaMesa

                                visible: cartao.aberta
                                // 0 = ainda não escolhida: confirmar por reflexo
                                // não pode cair na mesa 1.
                                from: 0
                                to: 200
                                value: cartao.modelData.mesa
                                textFromValue: function (valor) { return valor === 0 ? "–" : String(valor); }
                                valueFromText: function (texto) { return parseInt(texto) || 0; }
                                Accessible.name: "Mesa da reserva de " + cartao.modelData.nome
                                onValueChanged: cartao.conflito = ""
                            }

                            Botao {
                                visible: cartao.modelData.estado === "aguardando" || (cartao.modelData.estado === "confirmada" && escolhaMesa.value !== cartao.modelData.mesa)
                                text: cartao.conflito !== "" ? "Confirmar mesmo assim" : cartao.modelData.estado === "aguardando" ? "Confirmar" : "Trocar de mesa"
                                nomeIcone: "fa6s.check"
                                enabled: escolhaMesa.value > 0
                                onClicked: cartao.confirmar()
                            }

                            Botao {
                                visible: cartao.modelData.estado === "confirmada"
                                text: "Chegou"
                                nomeIcone: "fa6s.utensils"
                                onClicked: telaReservas.chegou(cartao.modelData)
                            }

                            Botao {
                                visible: cartao.modelData.estado === "confirmada"
                                text: "Não veio"
                                variante: "secundario"
                                onClicked: telaReservas.mudar(cartao.modelData.codigo, "nao_veio")
                            }

                            Botao {
                                visible: cartao.aberta
                                text: "Cancelar reserva"
                                variante: "secundario"
                                tom: Estilo.action.danger
                                onClicked: telaReservas.mudar(cartao.modelData.codigo, "cancelada")
                            }

                            Botao {
                                visible: !cartao.aberta
                                text: "Desfazer"
                                variante: "ghost"
                                onClicked: telaReservas.mudar(cartao.modelData.codigo, cartao.modelData.mesa > 0 ? "confirmada" : "aguardando")
                            }
                        }
                    }
                }
            }
        }
    }
}

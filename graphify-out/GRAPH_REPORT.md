# Graph Report - PPGS-System  (2026-12-21)

## Corpus Check
- 162 files · ~214,107 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 122 file(s) not represented in the graph (top: .qml 98, .tex 7, (none) 6)
- WARNING: 122 of 313 files seen (39%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 3185 nodes · 7125 edges · 145 communities (105 shown, 40 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 139 edges (avg confidence: 0.88)
- Token cost: 158,955 input · 3,886 output

## Graph Freshness
- Built from commit: `861f90b5`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- .definirLocalizacaoPorEndereco
- SessaoPareamento
- cardapioService.py
- atualizador.py
- ConsultaController
- UsuariosController
- indicePedidos.py
- cnefe.py
- SalaoController
- senhaDono.py
- validacaoEndereco.py
- RedeService
- buscaCardapio.py
- comandaParserService.py
- indiceRuas.py
- historicoEnderecos.py
- Descoberta
- ordenar_enderecos
- FechamentoController
- pedido
- protegido
- comandaEstiloService.py
- Aplicacao
- os
- requisicaoHttp.py
- pyqtSlot
- EstatisticasController
- bootstrap.py
- linux.py
- historicoEventos.py
- grafoRuas.py
- montar_runtime.py
- usuarios.py
- _EscritaParaLog
- seguranca.py
- preConfig.py
- os
- RotasController
- re
- estatisticasService.py
- ._montar_recibo_fechamento
- rascunhosPedido.py
- tombstones.py
- cofreLocal.py
- alteracoesComandas.py
- sequenciaComandas.py
- diagnosticar_impressora.py
- _bloco_tabela_rascunho
- comandaTextoService.py
- edicoesCaixa.py
- taxasBairro.py
- reservas.py
- despesasCaixa.py
- extrasCaixa.py
- combosService.py
- formatar_campo
- baixaComandas.py
- splashInicializacao.py
- clientes.py
- Controllers (`controllers/`)
- windows.py
- novo_id
- ValidacaoEnderecoController
- dev_watch.py
- ReceptorProcesso
- montadorIndiceRuas.py
- redeQml.py
- montar_pdf.py
- ErroSeguranca
- time
- graphify
- PedidosWebService
- lojaSite.py
- iniciar.py
- MontagemExtras.js
- comandaImagemService.py
- normalizar_endereco
- BarramentoEventos
- SugestoesEnderecoService
- DestinoPedido.js
- _linhas_com_estilo
- instalar_captura_de_mensagens_qt
- gerar.py
- json
- areaEntrega.py
- normalizar
- ResumoExtras.js
- Texto.js
- BuscaComandas.js
- MontagemItem.js
- Formato.js
- impressoraWindows.py
- escrever
- StatusInicializacaoService
- localizacaoServidor.py
- ReservasController
- ._salvarComanda
- .receber
- RoteiroLancamento.js
- descoberta.py
- contrato.py
- Paleta Forno Design System
- montar
- pyqtSlot
- configurar_impressora_bematech.py
- .buscarEnderecos
- TemaController
- Caixa
- aquecer_familias
- Docker Compose Mesh Test
- pizzeria-system
- EntregaController
- titulo_em_raster
- retirar
- PrinterService
- pareamento_teste.py
- conta.py
- test_receptor.py
- Processo
- subprocess
- comandaComparacaoService.py
- _tracos_de_texto
- Resposta
- impressoraFixada.py
- Grafo
- assinar_release.py
- BuscaAproximada.js
- RascunhosController
- Equações do sistema
- aplicar_remoto

## God Nodes (most connected - your core abstractions)
1. `protegido()` - 168 edges
2. `RedeService` - 107 edges
3. `FechamentoController` - 83 edges
4. `SugestoesEnderecoService` - 42 edges
5. `normalizar()` - 41 edges
6. `ConsultaController` - 36 edges
7. `UsuariosController` - 35 edges
8. `PedidosWebService` - 33 edges
9. `novo_id()` - 31 edges
10. `SalaoController` - 29 edges

## Surprising Connections (you probably didn't know these)
- `Serviços de domínio (`services/`)` --references--> `SugestoesEnderecoService`  [INFERRED]
  CONTEXTO_CLAUDE_WEB.md → services/sugestoesEndereco.py
- `Controllers (`controllers/`)` --references--> `BalcaoController`  [INFERRED]
  CONTEXTO_CLAUDE_WEB.md → controllers/balcaoController.py
- `Como o projeto funciona` --references--> `BalcaoController`  [INFERRED]
  README.md → controllers/balcaoController.py
- `Controllers (`controllers/`)` --references--> `ComandaEstiloController`  [INFERRED]
  CONTEXTO_CLAUDE_WEB.md → services/comandaEstiloService.py
- `Nós mais conectados (pontos de maior impacto ao mexer)` --references--> `ComandaEstiloController`  [INFERRED]
  CONTEXTO_CLAUDE_WEB.md → services/comandaEstiloService.py

## Import Cycles
- 3-file cycle: `services/comandaEstiloService.py -> services/comandaImagemService.py -> services/comandaParserService.py -> services/comandaEstiloService.py`

## Hyperedges (group relationships)
- **Design System Foundations** — design_paleta_forno, qml_estilo_fontes_caprasimo, qml_estilo_fontes_figtree, design_food_color_palette [INFERRED 0.85]

## Communities (145 total, 40 thin omitted)

### Community 0 - ".definirLocalizacaoPorEndereco"
Cohesion: 0.18
Nodes (3): _features_de(), concluir(), concluir()

### Community 1 - "SessaoPareamento"
Cohesion: 0.15
Nodes (4): chave_indice_clientes(), _derivar(), ErroSeguranca, SessaoPareamento

### Community 2 - "cardapioService.py"
Cohesion: 0.06
Nodes (21): resumo(), tick(), _caminho_arquivo(), _caminho_versoes(), CardapioController, carregar(), _carregar_versoes(), _categoria() (+13 more)

### Community 3 - "atualizador.py"
Cohesion: 0.06
Nodes (31): _arquivos_cardapio_modificados_localmente(), _atualizar(), _branch_atual(), _caminho_relativo_cardapio(), checar_atualizacoes(), _commits_atras(), _desfazer_guarda_cardapio_local(), _eh_repositorio_git() (+23 more)

### Community 6 - "indicePedidos.py"
Cohesion: 0.08
Nodes (26): _calcular_impressao(), _caminho_conflitos(), _caminho_eventos(), _carregar(), carregar_conflitos(), carregar_indice(), _carregar_para_gravar(), conflito() (+18 more)

### Community 7 - "cnefe.py"
Cohesion: 0.08
Nodes (26): bairros_da_rua(), baixar_e_montar(), buscar_ruas(), caminho_banco(), _carregado(), casa(), _casa_termo(), codigo_municipio() (+18 more)

### Community 8 - "SalaoController"
Cohesion: 0.08
Nodes (8): _itens_pendentes_cozinha(), _itens_reais(), SalaoController, _vai_para_cozinha(), _valor_total_itens(), _maquina_local(), novo_id(), registrar()

### Community 9 - "senhaDono.py"
Cohesion: 0.13
Nodes (12): aplicar_remoto(), _bytes_da_senha(), _caminho_arquivo(), carregar(), conferir(), definida(), definir(), _derivar() (+4 more)

### Community 10 - "validacaoEndereco.py"
Cohesion: 0.08
Nodes (31): cep_da_rua(), cep_digitos(), _cep_util(), faixa_de_numeros(), _fechar(), _fim_do_par(), _float(), formatar_cep() (+23 more)

### Community 12 - "buscaCardapio.py"
Cohesion: 0.08
Nodes (21): analisar_item_comanda(), _aplicar_promocao(), _aproximados(), aquecer(), _arquivo_promocao_do_dia(), _assinatura_dos_arquivos(), buscar(), _carregar_promocoes() (+13 more)

### Community 13 - "comandaParserService.py"
Cohesion: 0.08
Nodes (17): campos_comparaveis(), _texto_limpo(), endereco_da_comanda(), carimbo_arquivo(), codigo_comanda(), data_arquivo_aaaammdd(), dividir_endereco_numero(), eh_suspeita() (+9 more)

### Community 14 - "indiceRuas.py"
Cohesion: 0.10
Nodes (23): termos_de_busca(), base(), bloco_da_chave(), buscar_bairros(), buscar_ruas(), _caminho_arquivo(), _carregar(), chave_rua() (+15 more)

### Community 15 - "historicoEnderecos.py"
Cohesion: 0.13
Nodes (19): aplicar_remoto(), aprendido(), buscar_bairros(), buscar_ruas(), _caminho_arquivo(), carregar(), _casa(), chave() (+11 more)

### Community 16 - "Descoberta"
Cohesion: 0.09
Nodes (3): Descoberta, DescobertaBroadcast, DescobertaZeroconf

### Community 17 - "ordenar_enderecos"
Cohesion: 0.22
Nodes (5): escolher_bairro(), ordenar_enderecos(), do_bairro(), formatada(), uma()

### Community 19 - "pedido"
Cohesion: 0.14
Nodes (7): pedido(), Base, Http, Limites, Pedidos, perguntar(), Robos

### Community 21 - "comandaEstiloService.py"
Cohesion: 0.07
Nodes (29): _aplicar_estilo_remoto(), atributos_campo(), _atributos_campo_padrao(), _caminho_arquivo(), _carregar(), _comando_tamanho_fonte(), _comando_tamanho_px(), fonte_impressao() (+21 more)

### Community 22 - "Aplicacao"
Cohesion: 0.12
Nodes (7): aberta(), _expediente(), problema_da_reserva(), Aplicacao, _confirmacao_do_pedido(), _Publicado, Recusa

### Community 23 - "os"
Cohesion: 0.08
Nodes (4): codigo(), dados_separados(), semear_dados(), porta_livre()

### Community 24 - "requisicaoHttp.py"
Cohesion: 0.15
Nodes (5): baixar_arquivo(), _corpo(), ErroRequisicao, obter_json(), obter_texto()

### Community 26 - "EstatisticasController"
Cohesion: 0.12
Nodes (3): EstatisticasController, trabalho(), _hoje_iso()

### Community 28 - "bootstrap.py"
Cohesion: 0.10
Nodes (30): _abrir(), assinatura_valida(), baixar_verificado(), buscar_manifesto(), caminho_atual(), carregar_chave_publica(), configuracao(), executar_app() (+22 more)

### Community 30 - "linux.py"
Cohesion: 0.14
Nodes (13): _classificar_porta(), coletar_impressoras(), _descricao_e_status(), _destino_padrao(), _dispositivos_conectados_agora(), _dispositivos_por_impressora(), _executar(), _extrair_porta() (+5 more)

### Community 31 - "historicoEventos.py"
Cohesion: 0.10
Nodes (18): tick(), aplicar(), _caminho(), _carregar(), contar_autorizacoes(), _detalhe_de(), listar(), obter() (+10 more)

### Community 32 - "grafoRuas.py"
Cohesion: 0.09
Nodes (18): medir(), atualizar(), trabalhar(), _levantar(), _marca(), casas_por_bairro(), baixar_elementos(), caminho_cache() (+10 more)

### Community 33 - "montar_runtime.py"
Cohesion: 0.23
Nodes (9): _baixar(), _dependencias_do_projeto(), _habilitar_site_packages(), _hash_da_composicao(), _instalar_dependencias(), main(), _podar(), _sha256() (+1 more)

### Community 34 - "usuarios.py"
Cohesion: 0.15
Nodes (12): apagar(), aplicar_edicao_remota(), _caminho_arquivo(), carregar(), codigo_em_uso(), editar(), existe_algum(), listar() (+4 more)

### Community 35 - "_EscritaParaLog"
Cohesion: 0.18
Nodes (5): configurar_logging(), _EscritaParaLog, _instalar_captura_de_excecoes(), _ao_escapar_excecao(), _ao_escapar_excecao_em_thread()

### Community 37 - "seguranca.py"
Cohesion: 0.14
Nodes (6): _caminho_chave(), carregar_chave(), desenquadrar(), gerar_chave(), ler_json(), salvar_chave()

### Community 38 - "preConfig.py"
Cohesion: 0.16
Nodes (13): _comandos_de_instalacao(), _configurar_estilo_qt_quick(), _dependencias_aplicaveis(), _dica_pacote_da_distro(), _em_ambiente_virtual(), _erro_de_import(), garantir_dependencias(), _garantir_modulo() (+5 more)

### Community 40 - "os"
Cohesion: 0.10
Nodes (3): caminho_arquivo_log(), _raiz_dados(), _iniciar_rede()

### Community 42 - "re"
Cohesion: 0.15
Nodes (7): coletar_informacoes_impressoras(), _coletar_sem_cache(), enviar_para_impressora(), invalidar_cache(), _imprimir_relatorio(), eh_bematech_mp4200th(), InfoImpressora

### Community 43 - "estatisticasService.py"
Cohesion: 0.16
Nodes (11): agregar(), _caminho(), carregar(), _centavos(), data_valida(), datas_do_periodo(), _hora(), listar_dias() (+3 more)

### Community 45 - "rascunhosPedido.py"
Cohesion: 0.09
Nodes (12): BalcaoController, apagar(), _caminho(), _ler(), listar(), _normalizar_id(), obter(), pasta() (+4 more)

### Community 46 - "tombstones.py"
Cohesion: 0.16
Nodes (12): _formatar(), id_para_instante(), mais_novo(), _caminho_arquivo(), carregar(), _carregar_tudo(), mesclar(), _migrar_formato_antigo() (+4 more)

### Community 47 - "cofreLocal.py"
Cohesion: 0.19
Nodes (16): _caminho_arquivo(), _caminho_marca(), _caminho_windows(), _chave_linux(), _chave_windows(), cifrar(), decifrar(), _decodificar() (+8 more)

### Community 48 - "alteracoesComandas.py"
Cohesion: 0.21
Nodes (9): aplicar(), _caminho_arquivo(), carregar(), dias_com_alteracoes(), listar_do_dia(), obter(), registrar(), resumo() (+1 more)

### Community 49 - "sequenciaComandas.py"
Cohesion: 0.17
Nodes (10): reservar(), _caminho_arquivo(), carregar(), dia(), dias_recentes(), _maior_numero(), mesclar_dia(), purgar_antigos() (+2 more)

### Community 50 - "diagnosticar_impressora.py"
Cohesion: 0.21
Nodes (8): _executavel_powershell(), listar_impressoras(), log(), main(), _payload_teste(), _payload_teste_raster(), _verificar_fila_windows(), aplicar()

### Community 51 - "_bloco_tabela_rascunho"
Cohesion: 0.12
Nodes (6): _bloco_tabela_rascunho(), _Celula, _colunas_rascunho(), _largura_da_coluna_valor(), _texto_adicional(), _texto_borda()

### Community 52 - "comandaTextoService.py"
Cohesion: 0.09
Nodes (15): _acomodar_tamanho(), _como_lista_de_dicts(), dividir_sabores(), eh_desconto_combo(), _extras_adicionais(), _formatar_borda(), formatar_tabela(), item_preenchido() (+7 more)

### Community 53 - "edicoesCaixa.py"
Cohesion: 0.19
Nodes (9): aplicar(), _caminho_arquivo(), carregar(), contar_do_usuario(), listar_do_dia(), obter(), registrar(), resumo() (+1 more)

### Community 54 - "taxasBairro.py"
Cohesion: 0.13
Nodes (13): TaxasBairroController, aplicar_remoto(), _caminho_arquivo(), carregar(), chave_de(), com_cidade(), definir(), _limpar() (+5 more)

### Community 55 - "reservas.py"
Cohesion: 0.12
Nodes (18): salvar_bytes(), alterar(), aplicar_remoto(), _caminho_arquivo(), carregar(), criar(), _gravar(), _inteiro() (+10 more)

### Community 56 - "despesasCaixa.py"
Cohesion: 0.22
Nodes (8): apagar(), aplicar_edicao_remota(), _caminho_arquivo(), carregar(), editar(), listar_do_dia(), registrar(), _salvar()

### Community 57 - "extrasCaixa.py"
Cohesion: 0.22
Nodes (8): apagar(), aplicar_edicao_remota(), _caminho_arquivo(), carregar(), editar(), listar_do_dia(), registrar(), _salvar()

### Community 58 - "combosService.py"
Cohesion: 0.11
Nodes (17): agenda_vale_em(), calcular(), caminho_arquivo(), carregar(), _chave(), com_desconto(), combo_disponivel_em(), _data_valida() (+9 more)

### Community 59 - "formatar_campo"
Cohesion: 0.16
Nodes (6): _item_sem_precos(), _linhas_itens_producao(), formatar_campo(), _montar_linha_exemplo(), formatar_coluna_pedido(), Impressora

### Community 60 - "baixaComandas.py"
Cohesion: 0.27
Nodes (7): _caminho_arquivo(), carregar(), esta_fechada(), mesclar(), purgar_apagadas(), registrar(), _salvar()

### Community 62 - "splashInicializacao.py"
Cohesion: 0.16
Nodes (4): _desenhar(), iniciar(), _SemSplash, _Splash

### Community 63 - "clientes.py"
Cohesion: 0.22
Nodes (13): aplicar_remoto(), buscar(), _caminho_arquivo(), carregar(), chave_de(), _coordenada(), digitos(), _limpar() (+5 more)

### Community 64 - "Controllers (`controllers/`)"
Cohesion: 0.14
Nodes (13): Arquitetura em camadas, Como me ajudar, Contexto do projeto: PPGS System (pizzeria_system), Controllers (`controllers/`), Convenções e regras do repositório, Dados, Estado atual do trabalho (em 2026-09-24, branch `master`), Limitações conhecidas (+5 more)

### Community 65 - "windows.py"
Cohesion: 0.14
Nodes (12): _classificar_porta(), coletar_impressoras(), _coletar_nativo(), _coletar_via_powershell(), _consultar_status_esc_pos(), _consultar_status_esc_pos_tcp(), _executar_powershell(), _executavel_powershell() (+4 more)

### Community 66 - "novo_id"
Cohesion: 0.13
Nodes (11): carregar_json(), pasta_pedidos(), pasta_sincronizacao(), raiz_dados(), salvar_json(), aplicar_remoto(), _caminho_arquivo(), carregar() (+3 more)

### Community 67 - "ValidacaoEnderecoController"
Cohesion: 0.06
Nodes (6): ClientesController, ValidacaoEnderecoController, trabalho(), trabalho(), formatar_endereco(), carregado()

### Community 68 - "dev_watch.py"
Cohesion: 0.24
Nodes (7): _arquivos_observados(), _encerrar_processo(), _esperar_workspace_da_janela(), _iniciar_processo(), main(), _mover_janela_para_workspace(), _workspace_da_janela()

### Community 69 - "ReceptorProcesso"
Cohesion: 0.13
Nodes (8): dados(), carregar(), ConfiguracaoInvalida, ler(), _origem(), so_local(), ReceptorProcesso, Configuracao

### Community 70 - "montadorIndiceRuas.py"
Cohesion: 0.23
Nodes (8): baixar_cidade(), _baixar_overpass(), _consulta_overpass(), consultar_correios(), _distancia_m(), ErroMontagem, _ponto(), _sem_acento()

### Community 71 - "redeQml.py"
Cohesion: 0.18
Nodes (3): FabricaRedeQml, _GerenciadorComUserAgent, instalar()

### Community 72 - "montar_pdf.py"
Cohesion: 0.10
Nodes (15): ambiente(), Documento, fechar(), numero(), Erro, Firefox, Formula, formula() (+7 more)

### Community 75 - "time"
Cohesion: 0.10
Nodes (9): apagar_antigos(), main(), _manter(), _registrador(), _sair_com_o_sistema(), _contexto(), SemResposta, SemVerificacao (+1 more)

### Community 76 - "graphify"
Cohesion: 0.29
Nodes (6): Atualização antes de todo commit, Consultas, graphify, pizzeria_system, Quando o usuário já rodou `git add .`, Regras gerais

### Community 77 - "PedidosWebService"
Cohesion: 0.07
Nodes (8): codigo_valido(), codigos(), estado(), recebe_aqui(), _mapa(), PedidosWebService, _resumo_do_bairro(), _valores()

### Community 78 - "lojaSite.py"
Cohesion: 0.13
Nodes (17): contato(), chave(), limpar(), _adicional_de_pizza(), _cardapio(), centavos(), _combos(), _de_preco_unico() (+9 more)

### Community 79 - "iniciar.py"
Cohesion: 0.22
Nodes (8): _avisar(), _executar_empacotado(), main(), _pasta_do_exe(), _pythons_candidatos(), _raiz_do_projeto(), _resolver_python(), _trocar_runtime()

### Community 80 - "MontagemExtras.js"
Cohesion: 0.26
Nodes (9): adicionaisDaLinha(), bordaDaLinha(), _comoObjeto(), formatarMoeda(), gravarNaLinha(), precoDe(), precoMetadeDe(), valorAjustado() (+1 more)

### Community 81 - "comandaImagemService.py"
Cohesion: 0.10
Nodes (19): _altura_da_linha(), _desenhar_icone(), _desenhar_modelo_classico(), _desenhar_modelo_rascunho(), _desenhar_separador(), _desenhar_titulo(), _despejar_palavra(), _empacotar() (+11 more)

### Community 82 - "normalizar_endereco"
Cohesion: 0.15
Nodes (9): _do_registro(), Mapa, _resposta(), _sem_tipo(), bairros_equivalentes(), normalizar_endereco(), palavras_distintivas(), _sem_acento() (+1 more)

### Community 85 - "DestinoPedido.js"
Cohesion: 0.24
Nodes (5): acrescentarAoModelo(), _comoLinha(), garantirLinhaEmBranco(), inserirEmModelo(), _linhaEmBranco()

### Community 90 - "gerar.py"
Cohesion: 0.06
Nodes (33): densidade_beta(), Eixos, exemplo(), gravar(), inteiro(), legenda(), ler(), main() (+25 more)

### Community 91 - "json"
Cohesion: 0.11
Nodes (11): _chave_item(), _itens_vistos(), caixa_de_pedidos(), ChaveRepetida, Cheia, _resumo(), _caminho_arquivo(), carregar() (+3 more)

### Community 92 - "areaEntrega.py"
Cohesion: 0.14
Nodes (11): bairros(), _caminho_decisoes(), _centavos(), _decidir(), _decisoes(), marcar_nunca(), _media(), montar() (+3 more)

### Community 93 - "normalizar"
Cohesion: 0.22
Nodes (9): normalizar(), adicionar(), _limpar(), marcar_correios(), preparar(), _normalizar_bairro(), _normalizar_rua(), _ordenar_bairros() (+1 more)

### Community 94 - "ResumoExtras.js"
Cohesion: 0.54
Nodes (7): comoObjeto(), extrasDoItem(), extrasDoSabor(), linhaBorda(), linhasDoItem(), saboresDe(), textoAdicional()

### Community 95 - "Texto.js"
Cohesion: 0.43
Nodes (6): capitalizarCampo(), capitalizarCampoFrase(), capitalizarFrase(), capitalizarNomes(), _maiusculaSegura(), _minusculaSegura()

### Community 96 - "BuscaComandas.js"
Cohesion: 0.39
Nodes (8): _achatar(), construirIndice(), _faixaPorPrefixo(), _limiteInferior(), _marcarPrefixo(), _ordenadoPor(), ordenar(), _porSemelhanca()

### Community 97 - "MontagemItem.js"
Cohesion: 0.46
Nodes (6): formatarMoeda(), montarAcai(), montarLanche(), montarPizza(), montarSimples(), _somaAdicionais()

### Community 98 - "Formato.js"
Cohesion: 0.43
Nodes (4): formatar(), moeda(), moedaCurta(), numero()

### Community 99 - "impressoraWindows.py"
Cohesion: 0.25
Nodes (8): _configurar_porta_serial(), _estado_nativo(), _executavel_powershell(), garantir_impressora_bematech(), _garantir_via_powershell(), _log(), _logar_resultado(), _tarefas_de_fundo()

### Community 100 - "escrever"
Cohesion: 0.12
Nodes (8): escrever(), ajustes(), _caminho_ajustes(), publicar(), salvar_ajustes(), ComLoja, Ajustes, Prazo

### Community 103 - "localizacaoServidor.py"
Cohesion: 0.24
Nodes (7): _cidade_da_pizzaria(), bbox(), _caminho_arquivo(), carregar(), _limite_entrega(), normalizar_registro(), salvar()

### Community 105 - "._salvarComanda"
Cohesion: 0.14
Nodes (8): categoria_campo(), linhas_espacamento_secoes(), linhas_separador_antes(), _modalidade_do_exemplo(), ordem_secoes(), gerar_codigo_pedido(), linhas_modalidade(), montar_linhas_por_ordem()

### Community 106 - ".receber"
Cohesion: 0.15
Nodes (5): ler(), marcar_esgotado(), Base, Chegada, Conferencia

### Community 108 - "descoberta.py"
Cohesion: 0.20
Nodes (4): criar_descoberta(), enderecos_para_anunciar(), _ip_por_rota(), _ips_das_interfaces()

### Community 109 - "contrato.py"
Cohesion: 0.26
Nodes (14): _adicional(), _codigo(), consulta_de_entrega(), _endereco(), envelope(), ForaDoContrato, _inteiro(), _item() (+6 more)

### Community 110 - "Paleta Forno Design System"
Cohesion: 0.50
Nodes (4): Food Color Palette Reference, Paleta Forno Design System, Caprasimo Font License, Figtree Font License

### Community 111 - "montar"
Cohesion: 0.22
Nodes (4): montar(), item(), Conta, Contrato

### Community 113 - "pyqtSlot"
Cohesion: 0.15
Nodes (4): _bairros_do_photon(), ordenar_bairros(), responder(), _unicos()

### Community 114 - "configurar_impressora_bematech.py"
Cohesion: 0.27
Nodes (12): aplicar_modo_raw_imediatamente(), configurar_fila_cups(), encontrar_dispositivo_tty(), encontrar_stty(), enviar_teste(), executar(), exigir_root(), garantir_cups_instalado() (+4 more)

### Community 117 - "Caixa"
Cohesion: 0.19
Nodes (3): Caixa, caixa_de_reservas(), ReservasDoSite

### Community 118 - "aquecer_familias"
Cohesion: 0.29
Nodes (3): aquecer_familias(), aquecer_icones_pagamento(), familias_locais()

### Community 122 - "EntregaController"
Cohesion: 0.07
Nodes (18): P2P Architecture Documentation, _endereco_para_qr(), EntregaController, Atalho de duplo clique no Windows (.exe), Colocar no ar, Como instalar e rodar, Como o projeto funciona, Dependências (+10 more)

### Community 123 - "titulo_em_raster"
Cohesion: 0.15
Nodes (8): modelo_impressao(), _comandos_raster(), desenhar_qr_endereco(), _desenho_do_modelo(), fonte_disponivel(), link_mapa(), para_raster(), qr_endereco_em_raster()

### Community 124 - "retirar"
Cohesion: 0.23
Nodes (3): retirar(), reserva(), Reservas

### Community 126 - "pareamento_teste.py"
Cohesion: 0.10
Nodes (9): ao_mudar_pareamento(), ao_pedido_de_entrada(), log(), tick(), terminar(), tick(), uma_vez(), _argumentos_do_cadastro() (+1 more)

### Community 127 - "conta.py"
Cohesion: 0.10
Nodes (18): _acai(), calcular(), Cardapio, _desconto_de_combo(), _extras(), Indisponivel, _lanche(), _pizza() (+10 more)

### Community 128 - "test_receptor.py"
Cohesion: 0.07
Nodes (5): Limite, origem_da_conexao(), IconProvider, FalsaCloudflare, Isolamento

### Community 130 - "subprocess"
Cohesion: 0.33
Nodes (5): _caminho_pid(), _eh_o_servidor(), executar(), _nome_do_processo(), _pasta_base()

### Community 131 - "comandaComparacaoService.py"
Cohesion: 0.24
Nodes (4): comparar(), diferencas_entre(), _formatar(), _resumir_item()

### Community 132 - "_tracos_de_texto"
Cohesion: 0.22
Nodes (5): _espessura_do_traco(), _linhas_entre_itens(), _texto_visivel(), _tracos_da_comanda(), _tracos_de_texto()

### Community 135 - "impressoraFixada.py"
Cohesion: 0.38
Nodes (3): _caminho_arquivo(), carregar_nome_fixado(), salvar_nome_fixado()

### Community 137 - "assinar_release.py"
Cohesion: 0.24
Nodes (5): _arquivos_do_app(), empacotar(), gerar_chaves(), main(), _sha256()

### Community 138 - "BuscaAproximada.js"
Cohesion: 0.47
Nodes (8): aciona(), comparar(), _comuns(), _lcs(), ordenar(), _palavras(), pontuar(), _pontuarPalavras()

### Community 140 - "Equações do sistema"
Cohesion: 0.50
Nodes (3): Equações do sistema, Novo documento, Refazer um documento

### Community 148 - "aplicar_remoto"
Cohesion: 0.24
Nodes (6): aplicar_montagem(), aplicar_remoto(), _grafia_preferida(), _mesclar_rua(), preparar_ruas(), _salvar()

## Knowledge Gaps
- **6 isolated node(s):** `pizzeria-system`, `Caprasimo Font License`, `Figtree Font License`, `Food Color Palette Reference`, `Docker Compose Mesh Test` (+1 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1194 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **40 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `protegido()` connect `pyqtSlot` to `.definirLocalizacaoPorEndereco`, `cardapioService.py`, `ConsultaController`, `UsuariosController`, `pyqtSlot`, `SalaoController`, `RascunhosController`, `ordenar_enderecos`, `protegido`, `comandaEstiloService.py`, `os`, `EstatisticasController`, `QTcpSocket`, `pyqtSlot`, `os`, `rascunhosPedido.py`, `taxasBairro.py`, `.criarRede`, `Controllers (`controllers/`)`, `ValidacaoEnderecoController`, `.registrarEdicaoCaixa`, `PedidosWebService`, `SugestoesEnderecoService`, `._recalcular_maquina_impressora`, `ReservasController`, `._salvarComanda`, `pyqtSlot`, `.buscarEnderecos`, `TemaController`, `EntregaController`?**
  _High betweenness centrality (0.159) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `protegido()` (e.g. with `decorar()` and `Nós mais conectados (pontos de maior impacto ao mexer)`) actually correct?**
  _`protegido()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `pizzeria-system`, `Caprasimo Font License`, `Figtree Font License` to the rest of the system?**
  _6 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `cardapioService.py` be split into smaller, more focused modules?**
  _Cohesion score 0.055944055944055944 - nodes in this community are weakly interconnected._
- **Why does `RedeService` connect `RedeService` to `Controllers (`controllers/`)`, `pyqtSlot`, `._aplicar_localizacao`, `pyqtProperty`, `os`, `._tentar_conectar_a_peer`, `BarramentoEventos`, `.criarRede`, `PrinterService`, `._recalcular_maquina_impressora`, `._processar_mensagem`, `QTcpSocket`?**
  _High betweenness centrality (0.092) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `RedeService` (e.g. with `Nós mais conectados (pontos de maior impacto ao mexer)` and `Rede P2P (`services/rede/`), o coração do sistema`) actually correct?**
  _`RedeService` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `atualizador.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06386066763425254 - nodes in this community are weakly interconnected._
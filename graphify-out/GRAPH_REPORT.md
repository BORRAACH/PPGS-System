# Graph Report - PPGS-System  (2026-12-12)

## Corpus Check
- 131 files · ~179,212 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 110 file(s) not represented in the graph (top: .qml 96, (none) 6, .ttf 5)
- WARNING: 110 of 245 files seen (45%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 2554 nodes · 5285 edges · 154 communities (97 shown, 57 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 68 edges (avg confidence: 0.9)
- Token cost: 158,955 input · 3,886 output

## Graph Freshness
- Built from commit: `898ac9d9`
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
- sugestoesEndereco.py
- FechamentoController
- ClientesController
- protegido
- comandaEstiloService.py
- _mesclar_campos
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
- ._calcular_resumo_dia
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
- Como instalar e rodar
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
- dados
- montadorIndiceRuas.py
- redeQml.py
- re
- ErroSeguranca
- graphify
- PedidosWebService
- relogio.py
- iniciar.py
- MontagemExtras.js
- comandaImagemService.py
- BarramentoEventos
- SugestoesEnderecoService
- DestinoPedido.js
- _linhas_com_estilo
- instalar_captura_de_mensagens_qt
- localizacaoServidor.py
- fechamentoCache.py
- protegido
- normalizar
- ResumoExtras.js
- Texto.js
- BuscaComandas.js
- MontagemItem.js
- Formato.js
- impressoraWindows.py
- TaxasBairroController
- StatusInicializacaoService
- endereco_da_comanda
- ._montarComandaCozinha
- RoteiroLancamento.js
- os
- Paleta Forno Design System
- pyqtSlot
- configurar_impressora_bematech.py
- .buscarEnderecos
- TemaController
- aquecer_familias
- Docker Compose Mesh Test
- pizzeria-system
- EntregaController
- titulo_em_raster
- BalcaoController
- PrinterService
- pareamento_teste.py
- pedidosWebService.py
- iconProvider.py
- subprocess
- rua_equivalente
- _tracos_de_texto
- formatar_endereco
- .salvarConfiguracaoCompleta
- Grafo
- assinar_release.py
- BuscaAproximada.js
- formatar_com_atributos
- ._listar_mesas_locais
- _aplicar_estilo_remoto
- .imprimirComandaExemplo
- aplicar_remoto
- _itens_pendentes_cozinha
- _salvar
- Controllers (`controllers/`)
- categoria_campo
- modelo_impressao

## God Nodes (most connected - your core abstractions)
1. `protegido()` - 149 edges
2. `RedeService` - 107 edges
3. `FechamentoController` - 83 edges
4. `SugestoesEnderecoService` - 42 edges
5. `ConsultaController` - 36 edges
6. `UsuariosController` - 35 edges
7. `normalizar()` - 33 edges
8. `normalizar_endereco()` - 31 edges
9. `SalaoController` - 29 edges
10. `ComandaEstiloController` - 28 edges

## Surprising Connections (you probably didn't know these)
- `Controllers (`controllers/`)` --references--> `SalaoController`  [INFERRED]
  CONTEXTO_CLAUDE_WEB.md → controllers/salaoController.py
- `Nós mais conectados (pontos de maior impacto ao mexer)` --references--> `SalaoController`  [INFERRED]
  CONTEXTO_CLAUDE_WEB.md → controllers/salaoController.py
- `Rede P2P (`services/rede/`), o coração do sistema` --references--> `ErroSeguranca`  [INFERRED]
  CONTEXTO_CLAUDE_WEB.md → services/rede/seguranca.py
- `Nós mais conectados (pontos de maior impacto ao mexer)` --references--> `RedeService`  [INFERRED]
  CONTEXTO_CLAUDE_WEB.md → services/rede/redeService.py
- `Rede P2P (`services/rede/`), o coração do sistema` --references--> `RedeService`  [INFERRED]
  CONTEXTO_CLAUDE_WEB.md → services/rede/redeService.py

## Import Cycles
- 3-file cycle: `services/comandaEstiloService.py -> services/comandaImagemService.py -> services/comandaParserService.py -> services/comandaEstiloService.py`

## Hyperedges (group relationships)
- **Design System Foundations** — design_paleta_forno, qml_estilo_fontes_caprasimo, qml_estilo_fontes_figtree, design_food_color_palette [INFERRED 0.85]

## Communities (154 total, 57 thin omitted)

### Community 0 - ".definirLocalizacaoPorEndereco"
Cohesion: 0.18
Nodes (3): _features_de(), concluir(), concluir()

### Community 1 - "SessaoPareamento"
Cohesion: 0.15
Nodes (3): Rede P2P (`services/rede/`), o coração do sistema, chave_indice_clientes(), SessaoPareamento

### Community 2 - "cardapioService.py"
Cohesion: 0.10
Nodes (19): resumo(), tick(), _caminho_arquivo(), _caminho_versoes(), carregar(), _carregar_versoes(), _categoria(), _categorias_por_arquivo() (+11 more)

### Community 3 - "atualizador.py"
Cohesion: 0.06
Nodes (31): _arquivos_cardapio_modificados_localmente(), _atualizar(), _branch_atual(), _caminho_relativo_cardapio(), checar_atualizacoes(), _commits_atras(), _desfazer_guarda_cardapio_local(), _eh_repositorio_git() (+23 more)

### Community 6 - "indicePedidos.py"
Cohesion: 0.08
Nodes (27): pasta_pedidos(), _calcular_impressao(), _caminho_conflitos(), _caminho_eventos(), _carregar(), carregar_conflitos(), carregar_indice(), _carregar_para_gravar() (+19 more)

### Community 7 - "cnefe.py"
Cohesion: 0.08
Nodes (24): bairros_da_rua(), baixar_e_montar(), buscar_ruas(), caminho_banco(), _carregado(), casa(), _casa_termo(), codigo_municipio() (+16 more)

### Community 9 - "senhaDono.py"
Cohesion: 0.15
Nodes (12): aplicar_remoto(), _bytes_da_senha(), _caminho_arquivo(), carregar(), conferir(), definida(), definir(), _derivar() (+4 more)

### Community 10 - "validacaoEndereco.py"
Cohesion: 0.09
Nodes (31): cep_da_rua(), do_bairro(), cep_digitos(), _cep_util(), faixa_de_numeros(), _fechar(), _fim_do_par(), _float() (+23 more)

### Community 12 - "buscaCardapio.py"
Cohesion: 0.08
Nodes (21): analisar_item_comanda(), _aplicar_promocao(), _aproximados(), aquecer(), _arquivo_promocao_do_dia(), _assinatura_dos_arquivos(), buscar(), _carregar_promocoes() (+13 more)

### Community 13 - "comandaParserService.py"
Cohesion: 0.07
Nodes (17): campos_comparaveis(), comparar(), diferencas_entre(), _formatar(), _resumir_item(), carimbo_arquivo(), codigo_comanda(), data_arquivo_aaaammdd() (+9 more)

### Community 14 - "indiceRuas.py"
Cohesion: 0.16
Nodes (14): aplicar_montagem(), base(), bloco_da_chave(), _caminho_arquivo(), _carregar(), chaves_consultadas(), contagens(), gravar_pendente() (+6 more)

### Community 15 - "historicoEnderecos.py"
Cohesion: 0.09
Nodes (23): termos_de_busca(), _coletar_nativo(), _fabricante_do_driver(), _porta_tcp(), aplicar_remoto(), aprendido(), buscar_bairros(), buscar_ruas() (+15 more)

### Community 16 - "Descoberta"
Cohesion: 0.09
Nodes (3): Descoberta, DescobertaBroadcast, DescobertaZeroconf

### Community 17 - "sugestoesEndereco.py"
Cohesion: 0.21
Nodes (9): bairros_equivalentes(), escolher_bairro(), normalizar_endereco(), palavras_distintivas(), _unico_equivalente(), ordenar_enderecos(), do_bairro(), formatada() (+1 more)

### Community 21 - "comandaEstiloService.py"
Cohesion: 0.15
Nodes (12): atributos_campo(), _atributos_campo_padrao(), _caminho_arquivo(), _carregar(), _herdar_estilo_do_nome_do_item(), _limitar_linhas_separador(), linha_endereco_qr(), linhas_espacamento_corte() (+4 more)

### Community 22 - "_mesclar_campos"
Cohesion: 0.33
Nodes (3): limitar_tamanho_fonte(), _mesclar_campos(), _estilo_de_campo()

### Community 24 - "requisicaoHttp.py"
Cohesion: 0.11
Nodes (6): baixar_arquivo(), _corpo(), ErroRequisicao, obter_json(), obter_texto(), _nominatim_reverse()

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
Cohesion: 0.14
Nodes (14): tick(), aplicar(), _caminho(), _carregar(), contar_autorizacoes(), _detalhe_de(), listar(), obter() (+6 more)

### Community 32 - "grafoRuas.py"
Cohesion: 0.12
Nodes (12): baixar_elementos(), _caminho_cache(), comparar_entregas(), _consulta_overpass(), _distancia_m(), ErroRota, ler_cache(), _maior_componente_forte() (+4 more)

### Community 33 - "montar_runtime.py"
Cohesion: 0.14
Nodes (9): _baixar(), _dependencias_do_projeto(), _habilitar_site_packages(), _hash_da_composicao(), _instalar_dependencias(), main(), _podar(), _sha256() (+1 more)

### Community 34 - "usuarios.py"
Cohesion: 0.15
Nodes (12): apagar(), aplicar_edicao_remota(), _caminho_arquivo(), carregar(), codigo_em_uso(), editar(), existe_algum(), listar() (+4 more)

### Community 35 - "_EscritaParaLog"
Cohesion: 0.15
Nodes (7): caminho_arquivo_log(), configurar_logging(), _EscritaParaLog, _instalar_captura_de_excecoes(), _ao_escapar_excecao(), _ao_escapar_excecao_em_thread(), _raiz_dados()

### Community 37 - "seguranca.py"
Cohesion: 0.12
Nodes (7): raiz_dados(), _caminho_chave(), carregar_chave(), _derivar(), desenquadrar(), gerar_chave(), salvar_chave()

### Community 38 - "preConfig.py"
Cohesion: 0.15
Nodes (12): _comandos_de_instalacao(), _configurar_estilo_qt_quick(), _dependencias_aplicaveis(), _dica_pacote_da_distro(), _em_ambiente_virtual(), _erro_de_import(), garantir_dependencias(), _garantir_modulo() (+4 more)

### Community 40 - "os"
Cohesion: 0.10
Nodes (4): RascunhosController, reservar(), _iniciar_rede(), gerar_codigo_pedido()

### Community 42 - "re"
Cohesion: 0.20
Nodes (6): coletar_informacoes_impressoras(), _coletar_sem_cache(), enviar_para_impressora(), invalidar_cache(), _imprimir_relatorio(), InfoImpressora

### Community 43 - "estatisticasService.py"
Cohesion: 0.16
Nodes (11): agregar(), _caminho(), carregar(), _centavos(), data_valida(), datas_do_periodo(), _hora(), listar_dias() (+3 more)

### Community 45 - "rascunhosPedido.py"
Cohesion: 0.19
Nodes (10): apagar(), _caminho(), _ler(), listar(), _normalizar_id(), obter(), pasta(), purgar_antigos() (+2 more)

### Community 46 - "tombstones.py"
Cohesion: 0.17
Nodes (11): mais_novo(), _caminho_arquivo(), carregar(), _carregar_tudo(), mesclar(), _migrar_formato_antigo(), _migrar_valor_antigo(), purgar_antigos() (+3 more)

### Community 47 - "cofreLocal.py"
Cohesion: 0.19
Nodes (16): _caminho_arquivo(), _caminho_marca(), _caminho_windows(), _chave_linux(), _chave_windows(), cifrar(), decifrar(), _decodificar() (+8 more)

### Community 48 - "alteracoesComandas.py"
Cohesion: 0.18
Nodes (10): aplicar(), _caminho_arquivo(), carregar(), dias_com_alteracoes(), listar_do_dia(), obter(), registrar(), resumo() (+2 more)

### Community 49 - "sequenciaComandas.py"
Cohesion: 0.18
Nodes (9): _caminho_arquivo(), carregar(), dia(), dias_recentes(), _maior_numero(), mesclar_dia(), purgar_antigos(), reservar() (+1 more)

### Community 50 - "diagnosticar_impressora.py"
Cohesion: 0.15
Nodes (9): _executavel_powershell(), listar_impressoras(), log(), main(), _payload_teste(), _payload_teste_raster(), _verificar_fila_windows(), aplicar() (+1 more)

### Community 51 - "_bloco_tabela_rascunho"
Cohesion: 0.12
Nodes (6): _bloco_tabela_rascunho(), _Celula, _colunas_rascunho(), _largura_da_coluna_valor(), _texto_adicional(), _texto_borda()

### Community 52 - "comandaTextoService.py"
Cohesion: 0.16
Nodes (9): _como_lista_de_dicts(), dividir_sabores(), eh_desconto_combo(), _extras_adicionais(), _formatar_borda(), item_preenchido(), _linhas_de_list_model(), montar_grupos() (+1 more)

### Community 53 - "edicoesCaixa.py"
Cohesion: 0.19
Nodes (9): aplicar(), _caminho_arquivo(), carregar(), contar_do_usuario(), listar_do_dia(), obter(), registrar(), resumo() (+1 more)

### Community 54 - "taxasBairro.py"
Cohesion: 0.25
Nodes (11): aplicar_remoto(), _caminho_arquivo(), carregar(), chave_de(), definir(), _limpar(), _normalizar(), obter() (+3 more)

### Community 55 - "Como instalar e rodar"
Cohesion: 0.15
Nodes (12): P2P Architecture Documentation, Atalho de duplo clique no Windows (.exe), Como instalar e rodar, Como o projeto funciona, Dependências, Durante o desenvolvimento, Estrutura do projeto, PPGS System (+4 more)

### Community 56 - "despesasCaixa.py"
Cohesion: 0.22
Nodes (8): apagar(), aplicar_edicao_remota(), _caminho_arquivo(), carregar(), editar(), listar_do_dia(), registrar(), _salvar()

### Community 57 - "extrasCaixa.py"
Cohesion: 0.22
Nodes (8): apagar(), aplicar_edicao_remota(), _caminho_arquivo(), carregar(), editar(), listar_do_dia(), registrar(), _salvar()

### Community 58 - "combosService.py"
Cohesion: 0.07
Nodes (19): _valor_total_itens(), normalizar_preco(), agenda_vale_em(), calcular(), caminho_arquivo(), carregar(), _chave(), com_desconto() (+11 more)

### Community 59 - "formatar_campo"
Cohesion: 0.15
Nodes (8): _linhas_itens_producao(), formatar_campo(), _acomodar_tamanho(), formatar_coluna_pedido(), formatar_tabela(), largura_visivel(), _linhas_do_nome(), quebrar_linha()

### Community 60 - "baixaComandas.py"
Cohesion: 0.22
Nodes (8): _caminho_arquivo(), carregar(), esta_fechada(), mesclar(), purgar_apagadas(), registrar(), _salvar(), carregar_json()

### Community 62 - "splashInicializacao.py"
Cohesion: 0.16
Nodes (4): _desenhar(), iniciar(), _SemSplash, _Splash

### Community 63 - "clientes.py"
Cohesion: 0.19
Nodes (14): salvar_bytes(), aplicar_remoto(), buscar(), _caminho_arquivo(), carregar(), chave_de(), _coordenada(), digitos() (+6 more)

### Community 64 - "Controllers (`controllers/`)"
Cohesion: 0.22
Nodes (8): Como me ajudar, Contexto do projeto: PPGS System (pizzeria_system), Convenções e regras do repositório, Estado atual do trabalho (em 2026-09-24, branch `master`), Limitações conhecidas, Nós mais conectados (pontos de maior impacto ao mexer), O que é, Serviços de domínio (`services/`)

### Community 65 - "windows.py"
Cohesion: 0.20
Nodes (9): _classificar_porta(), coletar_impressoras(), _coletar_via_powershell(), _consultar_status_esc_pos(), _consultar_status_esc_pos_tcp(), _executar_powershell(), _executavel_powershell(), imprimir() (+1 more)

### Community 66 - "novo_id"
Cohesion: 0.22
Nodes (7): salvar_json(), aplicar_remoto(), _caminho_arquivo(), carregar(), obter_dia(), registrar(), _salvar()

### Community 67 - "ValidacaoEnderecoController"
Cohesion: 0.13
Nodes (3): ValidacaoEnderecoController, trabalho(), trabalho()

### Community 68 - "dev_watch.py"
Cohesion: 0.24
Nodes (7): _arquivos_observados(), _encerrar_processo(), _esperar_workspace_da_janela(), _iniciar_processo(), main(), _mover_janela_para_workspace(), _workspace_da_janela()

### Community 69 - "dados"
Cohesion: 0.18
Nodes (5): codigo(), dados(), dados_separados(), semear_dados(), carregar_configuracao()

### Community 70 - "montadorIndiceRuas.py"
Cohesion: 0.23
Nodes (8): baixar_cidade(), _baixar_overpass(), _consulta_overpass(), consultar_correios(), _distancia_m(), ErroMontagem, _ponto(), _sem_acento()

### Community 71 - "redeQml.py"
Cohesion: 0.18
Nodes (3): FabricaRedeQml, _GerenciadorComUserAgent, instalar()

### Community 72 - "re"
Cohesion: 0.19
Nodes (3): main(), verifica(), eh_bematech_mp4200th()

### Community 74 - "ErroSeguranca"
Cohesion: 0.14
Nodes (4): enquadrar(), ErroSeguranca, ler_json(), SessaoSegura

### Community 76 - "graphify"
Cohesion: 0.29
Nodes (6): Atualização antes de todo commit, Consultas, graphify, pizzeria_system, Quando o usuário já rodou `git add .`, Regras gerais

### Community 78 - "relogio.py"
Cohesion: 0.20
Nodes (8): _analisar(), _formatar(), id_para_instante(), instante_do_id(), _maquina_local(), _microssegundos_agora(), novo_id(), observar()

### Community 79 - "iniciar.py"
Cohesion: 0.22
Nodes (8): _avisar(), _executar_empacotado(), main(), _pasta_do_exe(), _pythons_candidatos(), _raiz_do_projeto(), _resolver_python(), _trocar_runtime()

### Community 80 - "MontagemExtras.js"
Cohesion: 0.26
Nodes (9): adicionaisDaLinha(), bordaDaLinha(), _comoObjeto(), formatarMoeda(), gravarNaLinha(), precoDe(), precoMetadeDe(), valorAjustado() (+1 more)

### Community 81 - "comandaImagemService.py"
Cohesion: 0.10
Nodes (19): _altura_da_linha(), _desenhar_icone(), _desenhar_modelo_classico(), _desenhar_modelo_rascunho(), _desenhar_separador(), _desenhar_titulo(), _desenho_do_modelo(), _despejar_palavra() (+11 more)

### Community 85 - "DestinoPedido.js"
Cohesion: 0.24
Nodes (5): acrescentarAoModelo(), _comoLinha(), garantirLinhaEmBranco(), inserirEmModelo(), _linhaEmBranco()

### Community 90 - "localizacaoServidor.py"
Cohesion: 0.14
Nodes (12): aciona(), _lcs(), ordenar(), _palavras(), pontuar(), _pontuar_palavras(), bbox(), _caminho_arquivo() (+4 more)

### Community 91 - "fechamentoCache.py"
Cohesion: 0.33
Nodes (5): _caminho_arquivo(), carregar(), listar_dias(), _pasta_fechamentos(), salvar()

### Community 92 - "protegido"
Cohesion: 0.12
Nodes (3): protegido(), decorar(), CardapioController

### Community 93 - "normalizar"
Cohesion: 0.21
Nodes (10): normalizar(), adicionar(), chave_rua(), _limpar(), marcar_correios(), preparar(), _normalizar_bairro(), _normalizar_rua() (+2 more)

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
Cohesion: 0.32
Nodes (7): _configurar_porta_serial(), _estado_nativo(), _executavel_powershell(), garantir_impressora_bematech(), _garantir_via_powershell(), _log(), _logar_resultado()

### Community 103 - "endereco_da_comanda"
Cohesion: 0.25
Nodes (5): _texto_limpo(), _cidade_da_pizzaria(), endereco_da_comanda(), extrair_endereco_qr(), limpar_codigos_impressora()

### Community 105 - "._montarComandaCozinha"
Cohesion: 0.19
Nodes (5): _item_sem_precos(), linhas_espacamento_secoes(), linhas_modalidade(), montar_linhas_por_ordem(), quebrar_linhas()

### Community 108 - "os"
Cohesion: 0.10
Nodes (8): _vai_para_cozinha(), criar_descoberta(), enderecos_para_anunciar(), _ip_por_rota(), _ips_das_interfaces(), _caminho_arquivo(), carregar_nome_fixado(), salvar_nome_fixado()

### Community 110 - "Paleta Forno Design System"
Cohesion: 0.50
Nodes (4): Food Color Palette Reference, Paleta Forno Design System, Caprasimo Font License, Figtree Font License

### Community 113 - "pyqtSlot"
Cohesion: 0.22
Nodes (4): _bairros_do_photon(), ordenar_bairros(), responder(), _unicos()

### Community 114 - "configurar_impressora_bematech.py"
Cohesion: 0.27
Nodes (12): aplicar_modo_raw_imediatamente(), configurar_fila_cups(), encontrar_dispositivo_tty(), encontrar_stty(), enviar_teste(), executar(), exigir_root(), garantir_cups_instalado() (+4 more)

### Community 118 - "aquecer_familias"
Cohesion: 0.29
Nodes (3): aquecer_familias(), aquecer_icones_pagamento(), familias_locais()

### Community 123 - "titulo_em_raster"
Cohesion: 0.19
Nodes (7): _comandos_raster(), desenhar_qr_endereco(), _empacotar(), fonte_disponivel(), link_mapa(), para_raster(), qr_endereco_em_raster()

### Community 126 - "pareamento_teste.py"
Cohesion: 0.16
Nodes (6): ao_mudar_pareamento(), ao_pedido_de_entrada(), log(), tick(), _argumentos_do_cadastro(), tick()

### Community 127 - "pedidosWebService.py"
Cohesion: 0.32
Nodes (6): _brl(), _centavos(), converter_para_formulario(), item_para_formulario(), resumir(), _troco_para_formulario()

### Community 130 - "subprocess"
Cohesion: 0.33
Nodes (5): _caminho_pid(), _eh_o_servidor(), executar(), _nome_do_processo(), _pasta_base()

### Community 131 - "rua_equivalente"
Cohesion: 0.22
Nodes (6): buscar_bairros(), buscar_ruas(), _montar_busca(), _para_sugestao(), _preparar_busca(), rua_equivalente()

### Community 132 - "_tracos_de_texto"
Cohesion: 0.22
Nodes (5): _espessura_do_traco(), _linhas_entre_itens(), _texto_visivel(), _tracos_da_comanda(), _tracos_de_texto()

### Community 135 - ".salvarConfiguracaoCompleta"
Cohesion: 0.22
Nodes (5): _obter_estilo_reconciliacao(), _payload_estilo(), _publicar_estilo_atual(), _resumo_estilo(), _salvar()

### Community 137 - "assinar_release.py"
Cohesion: 0.33
Nodes (5): _arquivos_do_app(), empacotar(), gerar_chaves(), main(), _sha256()

### Community 138 - "BuscaAproximada.js"
Cohesion: 0.47
Nodes (8): aciona(), comparar(), _comuns(), _lcs(), ordenar(), _palavras(), pontuar(), _pontuarPalavras()

### Community 139 - "formatar_com_atributos"
Cohesion: 0.22
Nodes (5): _comando_tamanho_fonte(), _comando_tamanho_px(), fonte_impressao(), formatar_com_atributos(), _multiplicador_fonte()

### Community 142 - "_aplicar_estilo_remoto"
Cohesion: 0.25
Nodes (3): _aplicar_estilo_remoto(), _mesclar_ordem(), _posicao_padrao()

### Community 143 - ".imprimirComandaExemplo"
Cohesion: 0.25
Nodes (3): _modalidade_do_exemplo(), _montar_linha_exemplo(), ordem_secoes()

### Community 148 - "aplicar_remoto"
Cohesion: 0.33
Nodes (4): aplicar_remoto(), _grafia_preferida(), _mesclar_rua(), preparar_ruas()

### Community 149 - "_itens_pendentes_cozinha"
Cohesion: 0.33
Nodes (3): _chave_item(), _itens_pendentes_cozinha(), _itens_reais()

### Community 150 - "_salvar"
Cohesion: 0.40
Nodes (3): instalar_leitura(), _invalidar_caches(), _salvar()

### Community 151 - "Controllers (`controllers/`)"
Cohesion: 0.50
Nodes (4): Arquitetura em camadas, Controllers (`controllers/`), Dados, Páginas QML (`qml/pages/`)

## Knowledge Gaps
- **6 isolated node(s):** `pizzeria-system`, `Caprasimo Font License`, `Figtree Font License`, `Food Color Palette Reference`, `Docker Compose Mesh Test` (+1 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1040 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **57 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `protegido()` connect `protegido` to `.definirLocalizacaoPorEndereco`, `SessaoPareamento`, `pyqtSlot`, `cardapioService.py`, `ConsultaController`, `UsuariosController`, `.listarComandasRecentes`, `.salvarConfiguracaoCompleta`, `SalaoController`, `formatar_endereco`, `._listar_mesas_locais`, `.imprimirComandaExemplo`, `pyqtSlot`, `.listarComandas`, `ClientesController`, `protegido`, `comandaEstiloService.py`, `pyqtSlot`, `EstatisticasController`, `QTcpSocket`, `pyqtSlot`, `os`, `._calcular_resumo_dia`, `combosService.py`, `.criarRede`, `Controllers (`controllers/`)`, `ValidacaoEnderecoController`, `.registrarEdicaoCaixa`, `PedidosWebService`, `SugestoesEnderecoService`, `._recalcular_maquina_impressora`, `._montar_recibo_extra`, `TaxasBairroController`, `.listarComandasAbertas`, `os`, `pyqtSlot`, `.buscarEnderecos`, `TemaController`, `._autorizar_escrita`, `EntregaController`, `BalcaoController`, `pedidosWebService.py`?**
  _High betweenness centrality (0.158) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `protegido()` (e.g. with `decorar()` and `Nós mais conectados (pontos de maior impacto ao mexer)`) actually correct?**
  _`protegido()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `pizzeria-system`, `Caprasimo Font License`, `Figtree Font License` to the rest of the system?**
  _6 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `cardapioService.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0990990990990991 - nodes in this community are weakly interconnected._
- **Why does `RedeService` connect `RedeService` to `Controllers (`controllers/`)`, `SessaoPareamento`, `pyqtSlot`, `._aplicar_localizacao`, `pyqtProperty`, `os`, `._tentar_conectar_a_peer`, `QTcpSocket`, `BarramentoEventos`, `.criarRede`, `._recalcular_maquina_impressora`, `._processar_mensagem`, `PrinterService`?**
  _High betweenness centrality (0.125) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `RedeService` (e.g. with `Nós mais conectados (pontos de maior impacto ao mexer)` and `Rede P2P (`services/rede/`), o coração do sistema`) actually correct?**
  _`RedeService` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `atualizador.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06386066763425254 - nodes in this community are weakly interconnected._
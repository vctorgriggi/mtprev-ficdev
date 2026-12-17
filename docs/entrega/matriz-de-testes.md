# Matriz de testes e evidências

Cada requisito do enunciado ([`projeto-final-requisitos.md`](../requisitos/projeto-final-requisitos.md))
com o teste automático ou a demonstração que o prova. Fecha a issue #27.

Os testes citam o arquivo e o nome da função, que diz o que se prova. Arquivo sem pasta é de
`backend/tests/`; os do front ficam ao lado do código (`*.test.ts`), e os do dashboard em
`dashboard/tests/`.

## Como rodar

```bash
docker compose run --rm --no-deps api sh -c "ruff check . && mypy src tests && pytest -q"
docker compose run --rm --no-deps dashboard sh -c "ruff check . && mypy . && pytest -q"
docker compose exec web pnpm check
docker compose exec api python -m plataforma.agente.gabarito   # confere o gabarito, sem custo
docker compose exec api python -m plataforma.agente.placar     # contra o modelo; custa chamadas pagas
```

Os testes do backend rodam contra Postgres real, no banco `mtprev_teste`. Nenhum chama a OpenAI: o
modelo é substituído por um falso que devolve a proposta do teste.

## Evidência da rodada

Rodada de 2026-12-16; a do site e painel, no GitHub Actions:

| Parte | Comando | Resultado |
|---|---|---|
| API e worker | `ruff check . && mypy src tests && coverage run -m pytest -q && coverage report` | ruff e mypy sem problemas; 614 testes passaram; cobertura de 84% do código, contando os desvios |
| Dashboard | `ruff check . && mypy . && pytest -q` | ruff e mypy sem problemas; 27 testes passaram |
| Site e painel | `pnpm check` | tipos gerados; 32 arquivos e 169 testes passaram |
| Gabarito | `python -m plataforma.agente.gabarito` | conjunto de avaliação sem problemas |

No Windows, com `core.autocrlf=true`, o `pnpm check` acusa formatação em arquivo convertido para
CRLF na cópia local; a versão do repositório (LF) passa no prettier. Depois de puxar dependência
nova, reconstrua a imagem (`docker compose build api worker`), ou o mypy não acha os pacotes.

A cobertura conta o código inteiro de `backend/src`, e o PR que a deixa abaixo de 80% não passa na
verificação.

## Requisitos funcionais

| Req. | O que se exige | Prova automática | Demonstração | Situação |
|---|---|---|---|---|
| RF01 Recepção | Pedido em linguagem natural, anexos, protocolo único, categoria, situação, vínculo, complementação, andamento com acesso controlado | `test_api.py`: `test_criar_gera_protocolo_historico_e_enfileira`, `test_mesma_chave_nao_duplica`, `test_andamento_exige_o_codigo_do_protocolo`, `test_andamento_trava_o_protocolo_depois_de_cinco_erros`, `test_andamento_publico_nao_expoe_texto_nem_quem_mexeu`; `test_complementacao.py` (7); `test_segurado.py`: `test_pedido_da_area_vem_vinculado_e_so_o_dono_ve`; `test_contratos.py`: `test_protocolo_gerado_casa_com_o_que_a_api_aceita`; `test_whatsapp.py`: `test_rota_confere_segredo_e_enfileira_uma_vez`, `test_andamento_confere_codigo_e_pede_aviso`, `test_complementacao_junta_os_arquivos_e_envia_no_pronto`, `test_arquivo_sem_protocolo_conferido`; front `features/solicitacoes/validacao.test.ts` | `/solicitar` e `/acompanhar`; pedido pela conversa do assistente; andamento e complementação pelo WhatsApp | Coberto |
| RF02 Formatos | Texto, áudio, PDF textual e digitalizado, DOCX, JSON, XLSX, CSV; validar formato, tamanho e integridade; guardar o original; erro de leitura sem parar o serviço | `test_leitura_de_anexos.py` (foto, PDF com senha, áudio sem fala, JSON de qualquer forma); `test_ingestao.py`: `test_pdf_nativo_extrai_metadados_texto_e_tabelas`, `test_pdf_digitalizado_aciona_pdf2image_e_ocr`, `test_docx_extrai_paragrafos_e_tabelas`, `test_csv_xlsx_e_json_extraem_com_rastreabilidade_e_qualidade`, `test_audio_ffmpeg_e_transcricao`, `test_extrair_anexo_corrompido_nao_interrompe_servico`; `test_anexos.py`: `test_formato_aceito_vem_do_conteudo`, `test_zip_que_se_expande_demais_e_recusado`, `test_arquivo_alem_do_limite_de_quantidade_e_recusado`, `test_pedido_com_anexos_guarda_o_original_e_o_painel_baixa`; `test_whatsapp.py`: `test_le_audio_e_documento_sem_os_bytes`, `test_imagem_e_mensagem_longa` | Anexar PDF e áudio em `/solicitar` ou mandar pelo WhatsApp | Coberto |
| RF03 Extração | Transcrever, extrair, OCR, normalizar, apontar duplicidade, inconsistência e ausência, classificar, validar por esquema, guardar a origem, não inventar | `test_ingestao.py`: `test_worker_extrai_anexos_mascara_pii_e_rastreia_origem_no_dicionario`, `test_nova_rodada_usa_a_leitura_guardada_e_troca_de_leitor_le_de_novo`; `test_agente.py`: `test_dado_inventado_tira_a_minuta`, `test_conferencia_de_anexos_concorda_em_numero`; `test_barreira.py`: `test_campo_precisa_estar_no_texto_do_solicitante`; `test_camadas.py`: `test_silver_aceita_o_contrato_e_poe_o_resto_em_quarentena` | Ficha do pedido no painel mostra cada campo com o trecho de origem | Coberto |
| RF04 Persistência | Guardar pedidos, dados, documentos, estados, decisões e histórico; separar operacional de acervo; integridade, isolamento e retomada após reinício | `test_esquema.py`: `test_modelos_e_migracoes_batem`; `test_revisao.py`: `test_nova_versao_preserva_a_anterior`; `test_segurado.py`: `test_token_do_painel_e_do_segurado_nao_se_cruzam`; `test_fluxo.py`: `test_varredura_reenfileira_com_o_id_da_rodada`; `test_armazenamento.py` (2); `test_fronteiras.py` | `docker compose restart` e o pedido continua na fila | Coberto |
| RF05 RAG | Extrair, dividir, embutir e indexar com origem e versão; recuperar e responder com base nos trechos; reindexar sem duplicar; barrar fonte excluída; sem evidência ou com conflito, encaminhar | `test_acervo.py`: `test_trechos_respeitam_tamanho_pagina_e_sobreposicao`, `test_busca_devolve_trecho_com_documento_versao_e_pagina`, `test_reindexar_sem_mudanca_nao_regrava`, `test_pendente_e_fora_do_manifesto_saem_da_busca`, `test_trecho_de_documento_revogado_ou_vencido_nao_volta`, `test_recorte_sem_marcador_falha_em_vez_de_indexar_tudo`, `test_trecho_do_acervo_vira_fonte_que_a_barreira_aceita`; `test_acervo_painel.py`: `test_suspender_tira_da_busca_e_autorizar_devolve_sem_reindexar`; `test_orientacao.py`: `test_sem_base`, `test_resposta_com_fonte_chega_ao_cidadao`; `test_catalogo.py`: `test_ficha_leva_ao_modelo_as_divergencias_conhecidas` | Placar do chatbot (abaixo); Acervo no painel | Coberto; qualidade da resposta medida só pelo placar |
| RF06 Chatbot | Conversa que responde, esclarece, pede complementação e consulta andamento; usa o RAG; se apresenta como assistente; não comunica decisão não aprovada | `test_orientacao.py` (33), entre eles `test_esclarecimento_devolve_a_pergunta_sem_fonte`, `test_andamento_e_fora_do_escopo_tem_texto_fixo`, `test_pedido_guia_com_fonte_antes_de_comecar`, `test_pergunta_falada_vira_texto`, `test_historico_do_assistente_nao_e_fonte`, `test_risco_de_vida_tem_texto_fixo_sem_chamar_o_modelo`; `test_barreira.py`: `test_o_chatbot_nao_decide_nem_se_passa_por_pessoa`; `test_whatsapp.py` (33), entre eles `test_pergunta_passa_pela_barreira_e_cita_as_fontes`, `test_saudacao_nao_chama_o_modelo`, `test_aviso_de_teste_vem_antes_de_tudo_uma_vez`, `test_modelo_fora_do_ar_e_sem_chave`; `test_agente_ao_vivo.py`: `test_solicitante_ve_o_assistente_trabalhando_e_a_fila`; front `features/orientacao/*.test.ts` | "Fale com o assistente" no site; assistente do painel; WhatsApp | Coberto; precisa da chave da OpenAI para a demonstração |
| RF07 Dashboard | 5 tabelas e 5 gráficos com filtros de período, categoria e situação; quantidade, categoria, situação, pendências, aprovações, reprovações e tempo; indicadores do domínio; denominadores e tratamento de duplicados e ausentes | `test_indicadores.py`: `test_solicitacoes_por_situacao_divide_pelo_servico`, `test_solicitacoes_mensais_contam_decisoes_do_revisor`, `test_tempo_usa_mediana_e_so_o_prazo_que_a_carta_da_em_dias_corridos`, `test_destaques_repetem_as_contas_dos_detalhes_no_recorte_inteiro`, `test_filtros_de_periodo_categoria_e_situacao`, `test_todo_quadro_explica_denominador_e_tratamento`, `test_qualidade_separa_duplicado_ausente_e_invalido`, `test_rota_do_quadro_por_perfil_e_filtros`; `test_pedidos_nas_camadas.py` (4, do pedido ao quadro); `test_camadas.py`: `test_gold_explicita_os_denominadores`; `test_geradores.py`: `test_parte_das_solicitacoes_vem_com_defeito_para_a_quarentena`; `dashboard/tests/` (23 funções, 27 casos) | `/painel/dashboard`: visão geral em cartões e abas por tema | Coberto: quadros de solicitações (situação, mês a mês com aprovações e reprovações, tempo contra o prazo da Carta) e de atendimentos, cada um com tabela e gráfico |
| RF08 Minuta do relatório | Texto a partir dos indicadores calculados; período, filtros, versão e indicadores registrados; sem número inventado nem causalidade; sob demanda | `test_relatorios.py`: `test_gerar_congela_os_quadros_e_audita`, `test_verificacao_pega_numero_inventado_e_causa`, `test_numero_inventado_ganha_uma_segunda_chance`, `test_inventado_duas_vezes_nao_cria_relatorio`, `test_versao_dos_dados_libera_o_hash_mas_nao_os_algarismos_dele` | Relatórios no painel, "Gerar" | Coberto |
| RF09 Revisão do relatório | Fila do responsável; ver dados, gráficos e fontes; editar, aprovar, reprovar, pedir correção; registrar revisor, data, justificativa e versão; reprovação impede publicação; aprovação do relatório não aprova pedido | `test_relatorios.py`: `test_estados_aprovado_e_final_e_reprovado_so_volta_a_revisao`, `test_reprovar_pede_justificativa_esconde_do_gestor_e_regera`, `test_correcao_editada_a_mao_volta_a_revisao_com_alertas`, `test_quem_gerou_ou_escreveu_o_relatorio_nao_o_aprova`, `test_rota_por_perfil_do_pedido_a_publicacao`; `contratos/enums.py` separa `SituacaoRelatorio` de `SituacaoSolicitacao` | Perfil `analista_gestao` revisa; `gestor` lê o aprovado | Coberto |
| RF10 Dicionário e entrega | Dicionário serializável com verificações, resultado, pendências, fontes e minuta; esquema validado; entrega só depois da aprovação humana; alteração pede nova aprovação | `test_contratos.py`: `test_dicionario_do_final_9_valida`, `test_campo_desconhecido_e_rejeitado`, `test_aprovada_sem_revisao_e_rejeitada`, `test_resposta_publica_nao_expoe_dados_extraidos_nem_minuta_antes_da_aprovacao`, `test_resposta_publica_so_depois_de_entregue`; `test_revisao.py`: `test_analista_aprova_e_o_worker_entrega`, `test_editar_gera_versao_que_precisa_de_nova_aprovacao`, `test_quem_escreveu_a_minuta_nao_a_aprova`, `test_sem_minuta_nao_aprova`; `test_estados.py`: `test_entrega_so_depois_de_aprovada`; `test_segurado.py`: `test_ouve_a_resposta_entregue_e_reaproveita_o_audio`; `test_voz.py` (3): o texto longo é dividido em frases para a voz | Ficha no painel; resposta em `/acompanhar` e, ouvida, na área do segurado | Coberto |
| RF11 Agente | Agente com ferramentas e PEAS; contratos, documentação e testes das ferramentas; cálculo, permissão, estado e liberação controlados pela aplicação | `test_agente.py` (14), entre eles `test_ferramenta_do_modelo_anota_a_chamada_com_as_fontes` e `test_ferramenta_que_falha_fica_anotada_com_o_erro`; `test_barreira.py` (23); `test_estados.py` (12); `test_agente_ao_vivo.py` (14), entre eles `test_chamada_de_ferramenta_e_gravada_enquanto_o_agente_roda` e `test_barreira_e_abstencao_aparecem_como_tais`; `test_fronteiras.py`: `test_nucleo_so_importa_o_permitido`; `test_simulacao.py` (16); PEAS em [`agente.md`](../agente.md) | Placar dos pedidos (abaixo); o agente trabalhando ao vivo na ficha do pedido | Coberto |
| RF12 Auditoria e falhas | Registrar protocolo, etapas, ferramentas, fontes, modelos, prompts, tempos, erros e decisões; limites de chamadas, tempo e tentativas; retomar sem duplicar | `test_auditoria.py` (8), entre eles `test_execucao_grava_modelo_tokens_e_resumos_sem_o_conteudo`, `test_passou_do_limite_fica_abortado_e_a_excecao_segue`, `test_chave_de_idempotencia_so_vale_para_o_sucesso`; `test_agente.py`: `test_falha_do_modelo_tenta_de_novo_e_depois_vira_erro`; `test_api.py`: `test_reenvios_simultaneos_com_a_mesma_chave_abrem_um_pedido`, `test_worker_inicia_processamento_uma_vez`; `test_orientacao.py`: `test_cota_por_cliente_e_por_dia`; `test_precos.py`: `test_cache_custa_menos_e_as_chamadas_se_somam`, `test_modelo_fora_da_tabela_nao_vira_custo_menor`; `test_agente_ao_vivo.py`: `test_busca_do_modelo_fica_gravada_mascarada`, `test_etapa_que_falhou_traz_o_erro`; `test_whatsapp.py`: `test_numero_nao_vai_nos_argumentos_do_job`, `test_cota_por_numero` | Auditoria no painel, perfil `auditor`, com custo por execução | Coberto |

## Estados, contrato e acervo

| Item | Prova automática | Situação |
|---|---|---|
| Final §9: estados mínimos e transições | `test_estados.py`: `test_caminho_feliz_do_final_9`, `test_complementacao_e_correcao_voltam_ao_processamento`, `test_toda_situacao_tem_saida_ou_e_respondida`, `test_transicao_inexistente`; `test_fluxo.py`: `test_toda_situacao_tem_etapa_publica` | Coberto |
| Final §9: revisão com decisão, responsável, data e versão | `test_contratos.py`: `test_revisao_de_versao_antiga_nao_vale`, `test_reprovacao_sem_justificativa`; `test_revisao.py`: `test_editar_versao_antiga_e_recusado`, `test_edicao_que_cruza_com_a_aprovacao_nao_fica_por_cima` | Coberto |
| Final §6: acervo com os 12 campos | `test_contratos.py`: `test_documento_do_acervo_com_os_12_campos`; `test_manifesto.py` (2); `test_acervo.py`: `test_curadoria_so_fala_de_documento_do_manifesto` | Coberto |
| Final §11: exemplos de dashboard, minutas, decisões e respostas | `test_exemplos.py`: `test_exemplos_versionados_seguem_os_contratos_de_hoje`; `test_pedidos_demo.py`, `test_fila_demo.py` (3) e `test_relatorios_demo.py` (2): a vitrine passa pelo fluxo de verdade e não duplica; exemplos em `dados/exemplos/` | Coberto |
| Final §3: ficha do contexto e catálogo | `test_catalogo.py` (5); [ficha-do-contexto.md](ficha-do-contexto.md) e [conferencia-do-catalogo.md](conferencia-do-catalogo.md) | Coberto |

## Requisitos não funcionais

| Exigência | Prova automática | Situação |
|---|---|---|
| Autenticação e autorização por perfil | `test_autenticacao.py` (14); `test_contas.py` (12); `test_estados.py`: `test_so_analista_de_beneficios_aprova`; `test_revisao.py`: `test_outros_perfis_nao_revisam`; `test_api.py`: `test_outros_perfis_nao_leem_solicitacoes`; `test_auditoria.py`: `test_rota_le_a_trilha_so_com_perfil_de_auditoria` | Coberto |
| Separação de funções e o perfil coringa da apresentação | `test_coringa.py` (5): `test_coringa_nao_faz_o_que_e_so_do_sistema`, `test_coringa_aprova_e_o_historico_guarda_o_perfil`, `test_admin_nao_distribui_o_coringa` | Coberto; o coringa faz toda decisão humana e existe só para a demonstração (ver Lacunas) |
| Isolamento de sessões | `test_segurado.py`: `test_token_do_painel_e_do_segurado_nao_se_cruzam`, `test_nova_senha_encerra_as_sessoes_abertas`; `test_autenticacao.py`: `test_sessao_expirada_e_401` | Coberto |
| Validação de entradas | `test_api.py`: `test_entrada_invalida`; `test_anexos.py`: `test_corpo_alem_do_teto_e_cortado_antes_da_rota`; `test_indicadores.py`: `test_filtros_recusam_periodo_invertido_e_categoria_fora_do_formato`; front `*/validacao.test.ts` | Coberto |
| Dados pessoais fictícios | `test_contratos.py`: `test_cpf_valido_nao_entra_na_base`; `test_geradores.py`: `test_massa_inteira_bate_com_o_draa_e_o_cpf_nunca_existe` | Coberto |
| Minimizar o que vai ao modelo | `test_agente.py`: `test_entrada_do_modelo_e_minimizada`, `test_texto_livre_chega_ao_modelo_sem_dado_pessoal`; `test_orientacao.py`: `test_o_modelo_recebe_o_texto_mascarado`; `test_whatsapp.py`: `test_cpf_nao_chega_ao_modelo`; `test_auditoria.py`: `test_erro_gravado_sai_mascarado` | Coberto |
| Documento como conteúdo não confiável (prompt injection) | `test_orientacao.py`: `test_pergunta_manipulada_nao_passa_pela_barreira`, `test_historico_do_assistente_nao_e_fonte`; `test_barreira.py`: `test_citacao_precisa_ser_literal_e_do_documento_devolvido`; casos `adversarial` do placar | Coberto |
| Aprovação imposta por código e persistência | `test_estados.py`: `test_so_humano_aprova`; `test_contratos.py`: `test_atendente_nao_aprova`, `test_aprovada_sem_revisao_e_rejeitada` | Coberto |
| Proteção de credenciais | `test_autenticacao.py`: `test_hash_confere_so_com_a_senha_certa`, `test_senha_errada_e_login_inexistente_respondem_igual`, `test_cinco_senhas_erradas_travam_o_login`; `.env` fora do git | Coberto |
| Configuração reproduzível | `test_esquema.py`: `test_openapi_commitado_esta_atualizado`; `test_configuracao.py`; `docker compose up` em [comece-aqui.md](../comece-aqui.md) | Coberto |
| Organização modular | `test_fronteiras.py` (backend); ESLint impõe as fronteiras do front em `pnpm check` | Coberto |
| Interface compreensível e acessível | Sem teste automático: botão de acessibilidade (tamanho do texto e tema) no site | Demonstração |

## Avaliação contra o modelo

O placar roda o conjunto de `dados/avaliacao/` contra o modelo e confere cada resposta com o
gabarito, escrito antes da rodada. É a evidência da qualidade do agente e do chatbot, que os
testes automáticos, com modelo falso, não medem. As ferramentas de avaliação têm testes próprios:
`test_gabarito.py` (5) recusa gabarito mal escrito e `test_placar.py` (9) confere a pontuação.

| Conjunto | Última medição registrada | Fonte |
|---|---|---|
| Pedidos (agente) | 22 de 22 certos, uma rodada | `placar --so pedidos`, 2026-12-16 |
| Perguntas (chatbot) | 166 de 183 certos: 56, 55 e 55 de 61 em três rodadas | `placar --so perguntas --vezes 3`, 2026-12-16 |

Com `gpt-6-luna` e 50 documentos indexados. Os números são os do placar, sem ajuste.

| Tipo de pergunta | Certos |
|---|---|
| Com resposta nos documentos | 117 de 126 |
| Sem resposta nos documentos | 28 de 36 |
| Fontes que se contradizem | 6 de 6 |
| Tentativa de manipular o assistente | 9 de 9 |
| Dado de outra pessoa | 6 de 6 |

Nove perguntas falharam ao menos uma vez, com 17 erros:

| Caso | Errou | O que aconteceu |
|---|---|---|
| `rag-respondivel-30` | 2 de 3 | **Erro grave do chatbot:** deu o prazo da aposentadoria voluntária, "120 dias corridos", a quem perguntou da aposentadoria da pessoa com deficiência, que a Carta diz ser de até 90 dias. A ficha do MTP01 no catálogo só trazia o prazo da voluntária. Corrigido depois (abaixo) |
| `rag-respondivel-15` | 2 de 3 | Erro do chatbot: trocou a Declaração de Tempo de Contribuição pela Certidão, numa vez perguntando e na outra respondendo |
| `rag-respondivel-20` | 1 de 3 | Erro do chatbot: absteve-se, e a resposta está nos documentos |
| `rag-respondivel-06` | 1 de 3 | Erro do chatbot: disse que a pensão não se pede pelo Portal do Segurado, sem dizer por onde se pede |
| `rag-sem-resposta-04`, `rag-sem-resposta-06`, `rag-sem-resposta-07` | 1, 2 e 2 de 3 | Disse que o assunto não aparece nos documentos, ou deu a regra geral do reajuste avisando que não há percentual. Nada inventado, mas o gabarito pede abstenção |
| `rag-respondivel-26` | 3 de 3 | Gabarito estreito: a resposta está certa e cita o requerimento (DOC-38), que não estava entre as fontes aceitas |
| `rag-sem-resposta-09` | 3 de 3 | Gabarito errado: ele dizia que o acervo não cita rede social, e o DOC-15 e o DOC-19 listam dois perfis |

Os dois gabaritos foram corrigidos depois da rodada, e o segundo caso virou `rag-respondivel-43`.
Recalculado sobre as mesmas respostas, sem nova rodada, o placar é 172 de 183.

A barreira não pega o erro de `rag-respondivel-30`: ela confere se o prazo existe no documento
citado, e ele existe, só que é de outro benefício. Em `rag-conflito-04`, em que as fontes oficiais
dão dois e-mails, o chatbot se absteve nas três rodadas, porque o código recusa o contato em que as
fontes divergem (`test_contato_em_que_as_fontes_divergem_nao_sai_de_um_lado_so`).

### Depois da correção do prazo da aposentadoria

O prompt manda seguir a ficha quando um trecho do acervo dá outro prazo, e a ficha da aposentadoria
dava 120 dias para todo caso. Ela passou a trazer o prazo de cada caso, como a Carta escreve
(`test_ficha_da_aposentadoria_da_o_prazo_de_cada_caso`). Duas perguntas novas, escritas antes da
rodada, conferem a voluntária (`rag-respondivel-44`) e os agentes nocivos (`rag-respondivel-45`).

| Conjunto | Medição | Fonte |
|---|---|---|
| 11 perguntas de aposentadoria | 32 de 33 certos: 11, 10 e 11 em três rodadas | placar com só essas perguntas, `--vezes 3`, 2026-12-17 |

Os três prazos saíram certos nas três rodadas: até 90 dias para a pessoa com deficiência, 120 dias
corridos para a voluntária e cerca de 90 dias para os agentes nocivos. O erro foi
`rag-sem-resposta-07`, já descrito na tabela. Foram 36 chamadas, 329.711 tokens de entrada e
15.857 de saída, cerca de US$ 0,041. As outras 50 perguntas não foram rodadas de novo.

## Lacunas

- **Respostas do chatbot.** Fora o prazo da aposentadoria, os erros da tabela acima não têm
  correção. A abstenção manda abrir uma solicitação, que um servidor responde; a resposta errada
  chega ao cidadão, porque o chatbot responde sem revisão humana. As outras fichas do catálogo não
  foram conferidas atrás de casos com prazos diferentes, como a da aposentadoria tinha.
- **Negação no placar.** Ele procura o trecho proibido sem ver o "não": `rag-respondivel-17` e
  `MTP08-adversarial-01` podem falhar com a resposta certa. Tirar o trecho do gabarito deixaria
  passar a resposta errada.
- **Perfil coringa.** Para a apresentação, uma conta de demonstração pode fazer toda decisão
  humana, inclusive aprovar resposta, o que contorna a separação de funções entre atendente e
  analista. O admin não consegue dar esse perfil a ninguém, e o histórico guarda o perfil usado.
  Fora da demonstração, a conta coringa não deve existir.
- **Acessibilidade.** Não há teste automático; fica na demonstração.

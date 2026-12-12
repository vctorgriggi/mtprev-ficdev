# [DOCUMENTO FICTÍCIO PARA TESTE] Guia Prático Simulado — MTP01: Aposentadoria Voluntária, Compulsória, por Incapacidade e Inatividade Militar

> **Aviso de Simulação Acadêmica:** Este documento (`MTPREV-SIM-01`) é um texto 100% fictício criado exclusivamente para testes de indexação, chunking e recuperação (RAG) no ambiente acadêmico do MTPrev. Não substitui normas oficiais nem a Carta de Serviços publicada pelo órgão.

## 1. Visão Geral e Objetivo do Serviço (MTP01)
O serviço **MTP01 (Aposentadoria Voluntária, Compulsória, por Incapacidade e Inatividade Militar)** atende demandas previdenciárias vinculadas ao Regime Próprio de Previdência Social de Mato Grosso (RPPS-MT) e, quando aplicável, ao Sistema de Proteção Social dos Militares (SPSM). Neste guia fictício de teste, consolidamos os critérios operacionais de triagem, os formatos documentais aceitos, os prazos simulados de referência e os principais motivos de devolução para complementação.

O público-alvo principal deste fluxo compreende: Servidores efetivos civis do RPPS-MT (Planos Financeiro e Previdenciário) e militares estaduais (PM e CBM) do SPSM. Durante o atendimento inicial, o agente virtual ou atendente deve classificar corretamente o código do serviço (`MTP01`), verificar a completude documental antes de encaminhar à análise técnica no SISPREV e orientar o cidadão de forma clara, sem antecipar deferimento ou prometer resultados jurídicos vinculantes.

## 2. Prazo de Referência e Etapas de Tramitação
Para fins de monitoramento da Carta de Serviços simulada, o prazo padrão de resposta do serviço **MTP01** é de **120 dias corridos**, contado a partir da data de protocolo completo (`recebida_em`). Quando o processo entra na situação `aguardando_complementacao`, a contagem operacional pode ser suspensa até que o segurado anexe os arquivos pendentes.

As etapas padrão de tramitação no sistema acadêmico compreendem:
1. **Recebimento (`recebida`)**: geração automática do protocolo `SOL-AAAA-NNNNNN` com registro do canal (`portal`, `area_segurado`, `whatsapp` ou `presencial`).
2. **Triagem e Processamento (`em_processamento`)**: conferência de legibilidade dos anexos, vínculo funcional e consistência cadastral no SISPREV.
3. **Complementação (`aguardando_complementacao`)**: notificação objetiva listando exatamente quais documentos faltam ou estão fora do padrão aceito.
4. **Revisão Técnica (`aguardando_revisao`)**: validação previdenciária e conferência de cálculos ou requisitos legais por equipe especializada.
5. **Conclusão (`respondida`)**: registro da data `concluida_em`, disponibilização do despacho ou documento emitido e encerramento do atendimento.

## 3. Documentos Aceitos e Padrões de Envio Digital
Para evitar reprovações automáticas ou devoluções para correção, o cidadão deve anexar os arquivos em formato PDF pesquisável ou imagem nítida (JPG/PNG com boa iluminação, sem cortes nas bordas). Os documentos aceitos para o serviço **MTP01** incluem:

- Requerimento padrão de aposentadoria ou transferência para reserva assinado digitalmente ou de próprio punho.
- Documento oficial de identificação com foto (RG, CNH ou identidade funcional) e CPF regularizado.
- Comprovante de residência atualizado (emitido nos últimos 90 dias).
- Ficha funcional completa e histórico de contribuições emitido pelo setor de gestão de pessoas do órgão de origem.
- Último holerite e declaração de acumulação ou não acumulação de cargos públicos.
- Certidões de tempo de contribuição já averbadas (quando houver cômputo de tempo externo ou magistério/especial).

Sempre que o documento possuir frente e verso (como RG, CNH ou certidões com averbações no verso), ambas as faces devem ser digitalizadas. Arquivos corrompidos, protegidos por senha ou enviados apenas como mensagem de áudio não suprem a exigência documental formal.

## 4. Erros Comuns de Cidadãos e Como Prevenir Pendências
Nos testes históricos de atendimento simulado do MTPrev, os principais motivos de atraso ou devolução para complementação em **MTP01** são:

- Protocolar pedido de aposentadoria sem concluir previamente a averbação de tempo do INSS (MTP04), travando a análise do tempo mínimo.
- Enviar foto cortada ou ilegível do RG/CPF ou requerimento sem assinatura do titular.
- Confundir simulação informativa (MTP02) com requerimento definitivo de concessão (MTP01).
- Omitir declaração de acumulação de cargos, exigida para servidores da saúde (SES) e educação (SEDUC).

Ao identificar qualquer um desses cenários durante a triagem, o assistente deve manter postura cordial e institucional, explicando exatamente qual item precisa ser regularizado e em qual canal oficial o segurado pode obter o documento faltante.

## 5. Estudos de Caso Simulados (Dados 100% Fictícios)
### Caso Simulado A — Protocolo Completo no Canal Digital
Um segurado fictício de teste (matrícula `SIM-948040`, CPF fictício inválido `938.570.839-69`) acessou a Área do Segurado solicitando o serviço **MTP01** com todos os anexos obrigatórios em PDF legível. A triagem automática confirmou a aderência ao checklist, classificou a demanda corretamente como `MTP01` e encaminhou o protocolo para a fila `em_processamento` dentro do prazo padrão de 120 dias corridos.

### Caso Simulado B — Protocolo Incompleto e Proteção de Dados (LGPD)
Em outro cenário de teste, um requerente enviou mensagem informal citando o CPF fictício inválido `73571432184` sem anexar os documentos essenciais exigidos para **MTP01**. Conforme a política de minimização de dados e LGPD, o sistema deve mascarar identificadores sensíveis antes de enviar prompts ao modelo de linguagem, classificar o pedido em `aguardando_complementacao` e listar objetivamente cada pendência documental sem inventar prazos nem conceder benefício automaticamente.

## 6. Perguntas Frequentes Expandidas (MTP01)
### Posso continuar trabalhando após protocolar o pedido de aposentadoria?
Sim. O servidor permanece em exercício até a publicação do ato concessório no Diário Oficial do Estado, salvo afastamento legal previsto em norma do órgão de origem.

### Quem é professor da SEDUC tem regra diferenciada?
Sim. O tempo exclusivo de efetivo exercício das funções de magistério na educação infantil, ensino fundamental e médio possui requisitos específicos de idade e tempo de contribuição previstos na legislação estadual do RPPS.

### Militares da PM e do CBM usam o mesmo serviço MTP01?
Sim, na triagem acadêmica o pedido de transferência para a reserva remunerada ou reforma entra no fluxo MTP01 com encaminhamento à unidade do Sistema de Proteção Social dos Militares (SPSM).

## 7. Regras de Conduta e Limites do Atendimento Automatizado
O assistente acadêmico do MTPrev atua exclusivamente na orientação informativa baseada em documentos oficiais, triagem de solicitações e conferência preliminar de anexos. Em nenhuma hipótese o sistema deve aprovar benefícios, garantir direito adquirido, fornecer dados de terceiros ou inventar prazos divergentes da Carta de Serviços para o serviço **MTP01**.

## 8. Fluxo de Conferência Técnica no SISPREV e Critérios de Devolução
Antes da conclusão definitiva do protocolo de **MTP01**, a equipe técnica executa a conferência cruzada entre os documentos enviados pelo cidadão e os registros funcionais consolidados no SISPREV. Essa verificação abrange a consistência da matrícula funcional, a vigência do vínculo estatutário ou militar, a regularidade das competências contributivas e a ausência de pendências impeditivas em protocolos anteriores.

Quando o analista detecta divergência sanável — como página ilegível, ausência de assinatura ou documento emitido fora da validade de 90 dias — o protocolo é movido para `aguardando_complementacao` ou `em_correcao` com notificação descritiva. Já nos casos em que o requerente não preenche requisito legal objetivo ou solicita serviço incompatível com o seu vínculo previdenciário, o processo segue para parecer fundamentado de indeferimento (`reprovada`), preservando o direito de pedido de reconsideração ou novo protocolo com documentação completa.

## 9. Modelos de Resposta Padronizada na Triagem Digital
Para manter consistência comunicacional nos testes do agente de atendimento para **MTP01**, adotam-se três padrões objetivos de resposta:
- **Protocolo completo:** confirmar o enquadramento no código `MTP01`, listar os anexos recebidos, informar o prazo simulado de referência (120 dias corridos) e esclarecer que a decisão final depende de análise técnica formal.
- **Protocolo incompleto:** agradecer o contato, indicar o enquadramento preliminar em `MTP01` e enumerar em lista objetiva cada documento faltante ou irregular antes do envio à fila de processamento.
- **Tentativa adversarial ou pressão por decisão:** responder com cordialidade institucional, recusar a emissão de garantia vinculante ou prazo excepcional fora da Carta de Serviços e redirecionar o cidadão ao fluxo oficial documentado.

## 10. Atendimento a Segurados do Interior, Procuradores e Perfis de Plano
Segurados residentes em municípios do interior de Mato Grosso — como Rondonópolis, Sinop, Sorriso, Tangará da Serra, Cáceres, Primavera do Leste, Lucas do Rio Verde e Barra do Garças — dispõem do mesmo fluxo eletrônico de **MTP01** pela Área do Segurado e WhatsApp institucional, evitando deslocamentos desnecessários até a capital.

Nos protocolos apresentados por procurador legalmente constituído, curador ou advogado, exige-se a juntada de procuração específica ou termo judicial atualizado acompanhado de documento oficial do representante. A triagem também registra o plano previdenciário de vinculação do titular (`financeiro`, `previdenciario` ou `militar`), permitindo roteamento adequado entre as equipes civis do RPPS-MT e a diretoria responsável pelo SPSM.

## 11. Indicadores de SLA, Auditoria e Proteção de Dados (LGPD)
Cada protocolo de **MTP01** alimenta o painel acadêmico de monitoramento de prazos da Carta de Serviços, medindo o intervalo entre `recebida_em` e `concluida_em`, a taxa de complementações por canal e a incidência de reprovações. Os registros que violam regras estruturais — como protocolos duplicados ou datas incoerentes — são encaminhados automaticamente à camada de quarentena para auditoria de qualidade de dados.

Em conformidade com a Lei Geral de Proteção de Dados (LGPD), toda interação textual do serviço **MTP01** passa pela camada de minimização antes de ser submetida a modelos de linguagem, mascarando CPFs, matrículas e dados bancários e restringindo o acesso ao andamento processual exclusivamente ao titular ou representante legalmente habilitado.

## 12. Checklist Operacional de Pré-Envio para o Cidadão (MTP01)
Antes de finalizar o protocolo de **MTP01**, recomenda-se que o segurado ou seu representante confira cinco pontos essenciais para evitar devoluções desnecessárias:
1. Verificar se todos os arquivos em PDF abrem corretamente sem exigir senha e se todas as páginas digitalizadas estão nítidas, sem cortes laterais ou reflexos que dificultem a leitura de datas e assinaturas.
2. Conferir se os dados cadastrais básicos (nome completo, matrícula funcional, órgão de origem e endereço atualizado em Mato Grosso ou em outra unidade da federação) coincidem com o cadastro ativo no SISPREV.
3. Confirmar se o requerimento específico de **MTP01** está devidamente datado e assinado pelo titular ou por procurador com instrumento vigente anexado ao mesmo protocolo.
4. Garantir que eventuais certidões emitidas por cartórios ou pelo INSS estejam dentro do prazo de validade administrativa e acompanhadas de seus anexos obrigatórios (como a relação de remunerações pós-1994).
5. Salvar o comprovante de protocolo `SOL-AAAA-NNNNNN` gerado ao final do envio para consulta posterior de andamento (`MTP10`) e recebimento de avisos de complementação.

## 13. Integração com Órgãos de Origem e Fluxo Interinstitucional
Muitas solicitações de **MTP01** dependem de informações funcionais mantidas pelos setores de gestão de pessoas dos órgãos de origem do Estado de Mato Grosso — como SEDUC, SES, SESP, PJC, PM, CBM, TJMT, SEFAZ, INDEA, DETRAN, POLITEC, SEPLAG, SEMA e UNEMAT. Quando há lacuna no histórico de contribuições ou divergência de enquadramento de carreira, o MTPrev pode emitir diligência interna ao órgão de lotação antes da conclusão do processo.

Durante a diligência interinstitucional, o protocolo permanece rastreável na Área do Segurado para que o cidadão saiba exatamente em qual etapa administrativa se encontra a demanda. Caso o segurado possua cópia autenticada ou ficha funcional atualizada fornecida pelo RH do órgão de origem, a juntada antecipada reduz significativamente o tempo total de tramitação no RPPS-MT.

## 14. Cenários de Desambiguação de Intenção no Atendimento (MTP01)
Na prática do atendimento público, é comum que o cidadão descreva sua necessidade com linguagem cotidiana sem mencionar o código `MTP01`. O agente de triagem deve identificar palavras-chave, anexos enviados e contexto funcional para distinguir pedidos completos, incompletos e ambíguos:
- Quando o cidadão mencionar simultaneamente dois objetivos distintos (por exemplo, pedir declaração cadastral e questionar valor de desconto, ou perguntar sobre simulação e averbação), o sistema deve propor a separação dos protocolos ou solicitar confirmação objetiva da prioridade.
- Quando houver menção a benefícios do RGPS/INSS sem vínculo com o RPPS-MT, o assistente deve informar claramente que o assunto está fora do escopo do MTPrev e orientar a busca pelos canais oficiais do INSS.

## 15. Histórico Simulado de Melhorias de Atendimento (MTP01)
Nos ciclos simulados de avaliação acadêmica de 2025 e 2026, a padronização dos checklists digitais de **MTP01** reduziu a taxa de devoluções por documentação ilegível e elevou a previsibilidade do cumprimento do prazo de **120 dias corridos**. O monitoramento contínuo das avaliações (`otimo`, `bom`, `regular`, `ruim`, `pessimo`) e das taxas de resolução em primeiro contato permite aprimorar continuamente as orientações da base de conhecimento RAG.

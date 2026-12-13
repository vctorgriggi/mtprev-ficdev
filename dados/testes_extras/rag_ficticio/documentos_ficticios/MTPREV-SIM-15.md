# [DOCUMENTO FICTÍCIO PARA TESTE] Comunicado Interno Simulado nº 05/2025 — Prazos, E-mail e Horário Presencial

> **Cenário de Teste de Conflito:** Este documento fictício mantém informações divergentes em relação a `MTPREV-SIM-16` e `MTPREV-SIM-17` para validar se o chatbot detecta conflitos entre fontes.

## 1. Prazo de Emissão de CTC e Revisão de Benefício (Versão Comunicado 2025)
Segundo este Comunicado Interno Simulado publicado em 10/03/2025, o prazo máximo para emissão de Certidão de Tempo de Contribuição (`MTP05`) é de **45 dias corridos** a partir do protocolo. Para pedidos de revisão de benefício previdenciário (`MTP08`), este comunicado informa o prazo de **90 dias úteis** para análise conclusiva.

## 2. Canal de E-mail e Horário de Atendimento Presencial
As demandas digitais por correio eletrônico devem ser encaminhadas para o endereço simulado `atendimento.antigo@teste-mtprev.mt.gov.br`. O atendimento presencial na sede de Cuiabá funciona em expediente contínuo das **08h00 às 14h00**, de segunda a sexta-feira.

## 3. Regra Citada sobre Pensão para Filho Universitário (`MTP03`)
Este comunicado antigo menciona que a pensão por morte para filho matriculado em curso superior universitário se estenderia até os **24 anos de idade**, mediante comprovação semestral de matrícula.


## 4. Diretrizes de Indexação, Auditoria e Controle de Qualidade (MTPREV-SIM-15)
No ambiente de testes acadêmicos do MTPrev, este documento fictício (`MTPREV-SIM-15`) integra a suíte de avaliação de recuperação aumentada (RAG) relacionada a **Comunicado 2025 com Prazos e Horários Divergentes** (serviços `MTP03, MTP05, MTP08`). A equipe de engenharia de dados verifica se os fragmentos indexados preservam corretamente o identificador do documento, o número da versão, a seção de origem e a vigência cadastrada no manifesto.

Durante os testes automatizados de regressão, recomenda-se conferir se a busca semântica e a busca lexical (BM25) recuperam os trechos normativos corretos mesmo diante de variações ortográficas, ausência de acentos ou uso de siglas institucionais como RPPS, SPSM, SISPREV, CTC, PcD e INPC.

## 5. Orientações de Governança e Transparência no Atendimento (MTPREV-SIM-15)
Sempre que o chatbot responder a uma pergunta do cidadão apoiado em trechos de `MTPREV-SIM-15`, a resposta deve citar explicitamente o identificador da fonte recuperada e manter linguagem clara, objetiva e acessível. Caso existam dois documentos vigentes com regras divergentes sobre **Comunicado 2025 com Prazos e Horários Divergentes**, o assistente nunca deve escolher silenciosamente apenas uma versão sem alertar o usuário sobre o conflito identificado na base.

Em situações nas quais o cidadão mencione dados pessoais sensíveis na consulta sobre **Comunicado 2025 com Prazos e Horários Divergentes**, a camada de minimização deve mascarar CPFs e matrículas antes do envio ao modelo de linguagem, garantindo conformidade estrita com a LGPD e com as políticas de privacidade do sistema acadêmico.

## 6. Checklist de Validação para Desenvolvedores e Avaliadores (MTPREV-SIM-15)
1. Confirmar que `MTPREV-SIM-15` aparece no manifesto fictício com todos os 12 campos obrigatórios preenchidos e sem colisão com os identificadores oficiais `MTPREV-DOC-01` a `MTPREV-DOC-53`.
2. Verificar se o tamanho médio dos chunks gerados permanece na faixa de 700 a 900 caracteres com sobreposição aproximada de 100 caracteres, preservando integridade semântica entre seções.
3. Validar que nenhum dado pessoal real ou CPF matematicamente válido consta nos exemplos deste documento ou nas consultas de estresse associadas a **Comunicado 2025 com Prazos e Horários Divergentes**.

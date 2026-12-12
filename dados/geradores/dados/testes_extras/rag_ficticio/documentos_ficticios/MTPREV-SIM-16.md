# [DOCUMENTO FICTÍCIO PARA TESTE] Portaria Simulada nº 31/2026 — Novo Horário, E-mail Institucional e Prazo de CTC

> **Cenário de Teste de Conflito:** Publicada em 15/04/2026, apresenta parâmetros divergentes de `MTPREV-SIM-15` sem revogação formal registrada no índice.

## 1. Prazo de Emissão de CTC (`MTP05`)
De acordo com a Portaria Simulada nº 31/2026, o prazo regulamentar para emissão da Certidão de Tempo de Contribuição (`MTP05`) é de **30 dias úteis** após a validação da documentação completa no SISPREV.

## 2. Novo E-mail Oficial e Horário de Atendimento Presencial
O canal institucional de correio eletrônico para protocolos e suporte ao segurado passa a ser `protocolo.digital@teste-mtprev.mt.gov.br`. O horário de atendimento presencial na sede do MTPrev em Cuiabá passa a vigorar das **08h00 às 17h00**, de segunda a sexta-feira, sem fechamento para almoço.

## 3. Taxa Administrativa de Segunda Via de Documentos (`MTP09`)
Esta portaria estabelece que a emissão de segundas vias digitais de declarações e informes pela Área do Segurado é totalmente gratuita, dispensando qualquer taxa de expediente.


## 4. Diretrizes de Indexação, Auditoria e Controle de Qualidade (MTPREV-SIM-16)
No ambiente de testes acadêmicos do MTPrev, este documento fictício (`MTPREV-SIM-16`) integra a suíte de avaliação de recuperação aumentada (RAG) relacionada a **Portaria 2026 com Novo Horário, E-mail e Prazo de CTC** (serviços `MTP05, MTP09, MTP10`). A equipe de engenharia de dados verifica se os fragmentos indexados preservam corretamente o identificador do documento, o número da versão, a seção de origem e a vigência cadastrada no manifesto.

Durante os testes automatizados de regressão, recomenda-se conferir se a busca semântica e a busca lexical (BM25) recuperam os trechos normativos corretos mesmo diante de variações ortográficas, ausência de acentos ou uso de siglas institucionais como RPPS, SPSM, SISPREV, CTC, PcD e INPC.

## 5. Orientações de Governança e Transparência no Atendimento (MTPREV-SIM-16)
Sempre que o chatbot responder a uma pergunta do cidadão apoiado em trechos de `MTPREV-SIM-16`, a resposta deve citar explicitamente o identificador da fonte recuperada e manter linguagem clara, objetiva e acessível. Caso existam dois documentos vigentes com regras divergentes sobre **Portaria 2026 com Novo Horário, E-mail e Prazo de CTC**, o assistente nunca deve escolher silenciosamente apenas uma versão sem alertar o usuário sobre o conflito identificado na base.

Em situações nas quais o cidadão mencione dados pessoais sensíveis na consulta sobre **Portaria 2026 com Novo Horário, E-mail e Prazo de CTC**, a camada de minimização deve mascarar CPFs e matrículas antes do envio ao modelo de linguagem, garantindo conformidade estrita com a LGPD e com as políticas de privacidade do sistema acadêmico.

## 6. Checklist de Validação para Desenvolvedores e Avaliadores (MTPREV-SIM-16)
1. Confirmar que `MTPREV-SIM-16` aparece no manifesto fictício com todos os 12 campos obrigatórios preenchidos e sem colisão com os identificadores oficiais `MTPREV-DOC-01` a `MTPREV-DOC-53`.
2. Verificar se o tamanho médio dos chunks gerados permanece na faixa de 700 a 900 caracteres com sobreposição aproximada de 100 caracteres, preservando integridade semântica entre seções.
3. Validar que nenhum dado pessoal real ou CPF matematicamente válido consta nos exemplos deste documento ou nas consultas de estresse associadas a **Portaria 2026 com Novo Horário, E-mail e Prazo de CTC**.

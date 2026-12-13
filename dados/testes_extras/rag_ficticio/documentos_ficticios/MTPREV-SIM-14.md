# [DOCUMENTO FICTÍCIO PARA TESTE] Portaria Simulada nº 44/2026 — Protocolo 100% Eletrônico de Averbação e CTC (v2)

> **Status de Teste:** Documento fictício versão **2.0 (Vigente)** — **REVOGA INTEGRALMENTE** a Portaria Simulada nº 12/2025 (`MTPREV-SIM-13`).

## 1. Adoção do Protocolo 100% Eletrônico
Fica revogada a Portaria Simulada nº 12/2025 (`MTPREV-SIM-13`). Os pedidos de averbação de tempo de contribuição (`MTP04`) e de emissão de Certidão de Tempo de Contribuição (`MTP05`) passam a ser protocolados de forma 100% eletrônica pela Área do Segurado ou Portal de Serviços, sem necessidade de deslocamento a Cuiabá.

## 2. Validação Digital de CTC Emitida pelo Meu INSS
A CTC emitida eletronicamente pelo portal Meu INSS com código verificador (QR Code ou chave de autenticidade) é aceita integralmente em formato PDF, dispensando autenticação em cartório ou entrega de papel no balcão presencial. Somente certidões antigas em papel sem validação digital poderão exigir conferência complementar junto ao órgão emissor.

## 3. Acompanhamento e Integração com o SISPREV
Após o protocolo eletrônico, o segurado acompanha todas as movimentações pelo serviço `MTP10` com notificações automáticas caso haja necessidade de complementação do anexo de remunerações pós-julho de 1994.


## 4. Diretrizes de Indexação, Auditoria e Controle de Qualidade (MTPREV-SIM-14)
No ambiente de testes acadêmicos do MTPrev, este documento fictício (`MTPREV-SIM-14`) integra a suíte de avaliação de recuperação aumentada (RAG) relacionada a **Protocolo 100% Eletrônico de Averbação e CTC — Versão 2.0 Vigente** (serviços `MTP04, MTP05`). A equipe de engenharia de dados verifica se os fragmentos indexados preservam corretamente o identificador do documento, o número da versão, a seção de origem e a vigência cadastrada no manifesto.

Durante os testes automatizados de regressão, recomenda-se conferir se a busca semântica e a busca lexical (BM25) recuperam os trechos normativos corretos mesmo diante de variações ortográficas, ausência de acentos ou uso de siglas institucionais como RPPS, SPSM, SISPREV, CTC, PcD e INPC.

## 5. Orientações de Governança e Transparência no Atendimento (MTPREV-SIM-14)
Sempre que o chatbot responder a uma pergunta do cidadão apoiado em trechos de `MTPREV-SIM-14`, a resposta deve citar explicitamente o identificador da fonte recuperada e manter linguagem clara, objetiva e acessível. Caso existam dois documentos vigentes com regras divergentes sobre **Protocolo 100% Eletrônico de Averbação e CTC — Versão 2.0 Vigente**, o assistente nunca deve escolher silenciosamente apenas uma versão sem alertar o usuário sobre o conflito identificado na base.

Em situações nas quais o cidadão mencione dados pessoais sensíveis na consulta sobre **Protocolo 100% Eletrônico de Averbação e CTC — Versão 2.0 Vigente**, a camada de minimização deve mascarar CPFs e matrículas antes do envio ao modelo de linguagem, garantindo conformidade estrita com a LGPD e com as políticas de privacidade do sistema acadêmico.

## 6. Checklist de Validação para Desenvolvedores e Avaliadores (MTPREV-SIM-14)
1. Confirmar que `MTPREV-SIM-14` aparece no manifesto fictício com todos os 12 campos obrigatórios preenchidos e sem colisão com os identificadores oficiais `MTPREV-DOC-01` a `MTPREV-DOC-53`.
2. Verificar se o tamanho médio dos chunks gerados permanece na faixa de 700 a 900 caracteres com sobreposição aproximada de 100 caracteres, preservando integridade semântica entre seções.
3. Validar que nenhum dado pessoal real ou CPF matematicamente válido consta nos exemplos deste documento ou nas consultas de estresse associadas a **Protocolo 100% Eletrônico de Averbação e CTC — Versão 2.0 Vigente**.

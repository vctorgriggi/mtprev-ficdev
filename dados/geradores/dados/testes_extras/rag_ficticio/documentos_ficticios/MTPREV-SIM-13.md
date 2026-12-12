# [DOCUMENTO FICTÍCIO PARA TESTE] Portaria Simulada nº 12/2025 — Protocolo Físico de Averbação e CTC (v1)

> **Status de Teste:** Documento fictício versão **1.0** (revogado expressamente por `MTPREV-SIM-14` v2.0).

## 1. Exigência Anterior de Protocolo em Papel (v1)
A Portaria Simulada nº 12/2025 determinava que os pedidos de averbação de tempo de contribuição (`MTP04`) e emissão de CTC (`MTP05`) exigiam a entrega da via original em papel no balcão presencial de Cuiabá, mediante agendamento prévio. Cópias digitais emitidas pelo Meu INSS não eram aceitas sem conferência física em cartório.

## 2. Limitações Operacionais Superadas
Esse fluxo físico gerava filas presenciais e demora para servidores lotados no interior do estado (como Sinop, Rondonópolis, Cáceres e Alta Floresta), motivando a revisão normativa consolidada na Portaria Simulada nº 44/2026 (`MTPREV-SIM-14`).


## 4. Diretrizes de Indexação, Auditoria e Controle de Qualidade (MTPREV-SIM-13)
No ambiente de testes acadêmicos do MTPrev, este documento fictício (`MTPREV-SIM-13`) integra a suíte de avaliação de recuperação aumentada (RAG) relacionada a **Protocolo Físico de Averbação e CTC — Versão 1.0 Revogada** (serviços `MTP04, MTP05`). A equipe de engenharia de dados verifica se os fragmentos indexados preservam corretamente o identificador do documento, o número da versão, a seção de origem e a vigência cadastrada no manifesto.

Durante os testes automatizados de regressão, recomenda-se conferir se a busca semântica e a busca lexical (BM25) recuperam os trechos normativos corretos mesmo diante de variações ortográficas, ausência de acentos ou uso de siglas institucionais como RPPS, SPSM, SISPREV, CTC, PcD e INPC.

## 5. Orientações de Governança e Transparência no Atendimento (MTPREV-SIM-13)
Sempre que o chatbot responder a uma pergunta do cidadão apoiado em trechos de `MTPREV-SIM-13`, a resposta deve citar explicitamente o identificador da fonte recuperada e manter linguagem clara, objetiva e acessível. Caso existam dois documentos vigentes com regras divergentes sobre **Protocolo Físico de Averbação e CTC — Versão 1.0 Revogada**, o assistente nunca deve escolher silenciosamente apenas uma versão sem alertar o usuário sobre o conflito identificado na base.

Em situações nas quais o cidadão mencione dados pessoais sensíveis na consulta sobre **Protocolo Físico de Averbação e CTC — Versão 1.0 Revogada**, a camada de minimização deve mascarar CPFs e matrículas antes do envio ao modelo de linguagem, garantindo conformidade estrita com a LGPD e com as políticas de privacidade do sistema acadêmico.

## 6. Checklist de Validação para Desenvolvedores e Avaliadores (MTPREV-SIM-13)
1. Confirmar que `MTPREV-SIM-13` aparece no manifesto fictício com todos os 12 campos obrigatórios preenchidos e sem colisão com os identificadores oficiais `MTPREV-DOC-01` a `MTPREV-DOC-53`.
2. Verificar se o tamanho médio dos chunks gerados permanece na faixa de 700 a 900 caracteres com sobreposição aproximada de 100 caracteres, preservando integridade semântica entre seções.
3. Validar que nenhum dado pessoal real ou CPF matematicamente válido consta nos exemplos deste documento ou nas consultas de estresse associadas a **Protocolo Físico de Averbação e CTC — Versão 1.0 Revogada**.

# [DOCUMENTO FICTÍCIO PARA TESTE] Nota Técnica Simulada nº 08/2026 — Fluxo Atualizado de Prova de Vida Digital (v2)

> **Status de Teste:** Documento fictício versão **2.0 (Vigente)** — **REVOGA INTEGRALMENTE** a Nota Técnica Simulada nº 01/2025 (`MTPREV-SIM-11`).

## 1. Revogação Expressa e Nova Regra Vigente (Versão 2.0)
Fica integralmente revogada a Nota Técnica Simulada nº 01/2025 (`MTPREV-SIM-11`). A partir de março de 2026, todos os aposentados e pensionistas do RPPS-MT — independentemente da idade, inclusive maiores de 70 anos — podem realizar a prova de vida anual (`MTP06`) por meio de reconhecimento facial biométrico no aplicativo oficial integrado ao Gov.br, sem necessidade de deslocamento presencial obrigatório.

## 2. Atendimento Assistido e Envio Eletrônico para Residentes Fora de MT
Beneficiários residentes fora do Estado de Mato Grosso passam a enviar o formulário de prova de vida com firma reconhecida por autenticidade diretamente em formato digital pela Área do Segurado, eliminando a obrigatoriedade de remessa postal física. Para segurados acamados ou com mobilidade reduzida severa, o fluxo vigente prevê validação por representante legal com laudo médico recente ou atendimento assistido agendado.

## 3. Prazo de Baixa Atualizado e Caso Simulado (v2)
Com a validação biométrica digital da versão 2.0, o processamento da prova de vida ocorre em até **5 dias úteis**. No teste de validação, o beneficiário fictício (CPF fictício inválido `297.211.079-26`) concluiu a validação biométrica pelo celular e teve a situação regularizada automaticamente no SISPREV sem envio de correspondência física.


## 4. Diretrizes de Indexação, Auditoria e Controle de Qualidade (MTPREV-SIM-12)
No ambiente de testes acadêmicos do MTPrev, este documento fictício (`MTPREV-SIM-12`) integra a suíte de avaliação de recuperação aumentada (RAG) relacionada a **Prova de Vida Digital Biométrica — Versão 2.0 Vigente** (serviços `MTP06`). A equipe de engenharia de dados verifica se os fragmentos indexados preservam corretamente o identificador do documento, o número da versão, a seção de origem e a vigência cadastrada no manifesto.

Durante os testes automatizados de regressão, recomenda-se conferir se a busca semântica e a busca lexical (BM25) recuperam os trechos normativos corretos mesmo diante de variações ortográficas, ausência de acentos ou uso de siglas institucionais como RPPS, SPSM, SISPREV, CTC, PcD e INPC.

## 5. Orientações de Governança e Transparência no Atendimento (MTPREV-SIM-12)
Sempre que o chatbot responder a uma pergunta do cidadão apoiado em trechos de `MTPREV-SIM-12`, a resposta deve citar explicitamente o identificador da fonte recuperada e manter linguagem clara, objetiva e acessível. Caso existam dois documentos vigentes com regras divergentes sobre **Prova de Vida Digital Biométrica — Versão 2.0 Vigente**, o assistente nunca deve escolher silenciosamente apenas uma versão sem alertar o usuário sobre o conflito identificado na base.

Em situações nas quais o cidadão mencione dados pessoais sensíveis na consulta sobre **Prova de Vida Digital Biométrica — Versão 2.0 Vigente**, a camada de minimização deve mascarar CPFs e matrículas antes do envio ao modelo de linguagem, garantindo conformidade estrita com a LGPD e com as políticas de privacidade do sistema acadêmico.

## 6. Checklist de Validação para Desenvolvedores e Avaliadores (MTPREV-SIM-12)
1. Confirmar que `MTPREV-SIM-12` aparece no manifesto fictício com todos os 12 campos obrigatórios preenchidos e sem colisão com os identificadores oficiais `MTPREV-DOC-01` a `MTPREV-DOC-53`.
2. Verificar se o tamanho médio dos chunks gerados permanece na faixa de 700 a 900 caracteres com sobreposição aproximada de 100 caracteres, preservando integridade semântica entre seções.
3. Validar que nenhum dado pessoal real ou CPF matematicamente válido consta nos exemplos deste documento ou nas consultas de estresse associadas a **Prova de Vida Digital Biométrica — Versão 2.0 Vigente**.

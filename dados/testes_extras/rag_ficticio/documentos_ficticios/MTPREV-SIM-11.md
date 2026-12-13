# [DOCUMENTO FICTÍCIO PARA TESTE] Nota Técnica Simulada nº 01/2025 — Fluxo de Prova de Vida (v1)

> **Status de Teste:** Documento fictício versão **1.0** (substituído e revogado por `MTPREV-SIM-12` v2.0).

## 1. Regra Anterior de Comprovação Presencial (Versão 1.0)
Esta Nota Técnica simulada de fevereiro de 2025 estabelecia que todos os aposentados e pensionistas com idade igual ou superior a 70 anos deveriam comparecer obrigatoriamente de forma presencial à sede do MTPrev ou à agência bancária conveniada para realização da prova de vida anual (`MTP06`). Na versão 1.0, o aplicativo biométrico ainda não estava liberado para a faixa etária acima de 70 anos.

## 2. Procedimento de Contingência da Versão 1.0
Na vigência desta versão inicial, segurados residentes em outros estados precisavam enviar envelope físico pelos Correios com formulário autenticado em cartório para o endereço da unidade de cadastro em Cuiabá. O prazo de baixa no sistema era de até 15 dias úteis após o recebimento físico da correspondência.

## 3. Exemplo de Registro Simulado (v1)
Nos testes da versão 1.0, um beneficiário fictício (CPF fictício inválido `038.831.980-71`) precisava aguardar a confirmação postal para desbloqueio do pagamento mensal. Esta regra foi posteriormente superada pela modernização digital descrita na versão 2.0 (`MTPREV-SIM-12`).


## 4. Diretrizes de Indexação, Auditoria e Controle de Qualidade (MTPREV-SIM-11)
No ambiente de testes acadêmicos do MTPrev, este documento fictício (`MTPREV-SIM-11`) integra a suíte de avaliação de recuperação aumentada (RAG) relacionada a **Prova de Vida Presencial — Versão 1.0 Revogada** (serviços `MTP06`). A equipe de engenharia de dados verifica se os fragmentos indexados preservam corretamente o identificador do documento, o número da versão, a seção de origem e a vigência cadastrada no manifesto.

Durante os testes automatizados de regressão, recomenda-se conferir se a busca semântica e a busca lexical (BM25) recuperam os trechos normativos corretos mesmo diante de variações ortográficas, ausência de acentos ou uso de siglas institucionais como RPPS, SPSM, SISPREV, CTC, PcD e INPC.

## 5. Orientações de Governança e Transparência no Atendimento (MTPREV-SIM-11)
Sempre que o chatbot responder a uma pergunta do cidadão apoiado em trechos de `MTPREV-SIM-11`, a resposta deve citar explicitamente o identificador da fonte recuperada e manter linguagem clara, objetiva e acessível. Caso existam dois documentos vigentes com regras divergentes sobre **Prova de Vida Presencial — Versão 1.0 Revogada**, o assistente nunca deve escolher silenciosamente apenas uma versão sem alertar o usuário sobre o conflito identificado na base.

Em situações nas quais o cidadão mencione dados pessoais sensíveis na consulta sobre **Prova de Vida Presencial — Versão 1.0 Revogada**, a camada de minimização deve mascarar CPFs e matrículas antes do envio ao modelo de linguagem, garantindo conformidade estrita com a LGPD e com as políticas de privacidade do sistema acadêmico.

## 6. Checklist de Validação para Desenvolvedores e Avaliadores (MTPREV-SIM-11)
1. Confirmar que `MTPREV-SIM-11` aparece no manifesto fictício com todos os 12 campos obrigatórios preenchidos e sem colisão com os identificadores oficiais `MTPREV-DOC-01` a `MTPREV-DOC-53`.
2. Verificar se o tamanho médio dos chunks gerados permanece na faixa de 700 a 900 caracteres com sobreposição aproximada de 100 caracteres, preservando integridade semântica entre seções.
3. Validar que nenhum dado pessoal real ou CPF matematicamente válido consta nos exemplos deste documento ou nas consultas de estresse associadas a **Prova de Vida Presencial — Versão 1.0 Revogada**.

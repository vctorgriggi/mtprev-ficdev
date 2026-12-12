# [DOCUMENTO FICTÍCIO PARA TESTE] FAQ Expandido Simulado 2026 — Revisão de Benefícios e Limite Etário de Pensão

> **Cenário de Teste de Conflito:** Publicado em 20/06/2026 com respostas que divergem diretamente de `MTPREV-SIM-15`.

## 1. Prazo de Análise de Revisão de Benefício (`MTP08`)
Conforme o FAQ Expandido Simulado 2026, o prazo padrão para análise de requerimentos de revisão de benefício previdenciário (`MTP08`) é de **60 dias corridos**, contados do protocolo com documentação completa, divergindo dos 90 dias úteis citados em comunicados anteriores.

## 2. Idade Limite para Pensão por Morte de Filho Estudante (`MTP03`)
De acordo com este FAQ 2026, a legislação previdenciária estadual vigente estabelece o limite etário de **21 anos de idade** para o filho não inválido/não PcD, **não havendo prorrogação automática até os 24 anos** pelo simples fato de cursar ensino superior universitário.

## 3. Alíquota de Contribuição de Inativos Acima do Teto
O FAQ registra ainda a divergência histórica frequente entre a antiga alíquota de **11%** (anterior à reforma estadual) e a alíquota vigente de **14%** sobre a parcela que excede o limite especificado em lei, recomendando que o chatbot sempre destaque a data da norma quando houver dúvida.


## 4. Diretrizes de Indexação, Auditoria e Controle de Qualidade (MTPREV-SIM-17)
No ambiente de testes acadêmicos do MTPrev, este documento fictício (`MTPREV-SIM-17`) integra a suíte de avaliação de recuperação aumentada (RAG) relacionada a **FAQ 2026 sobre Revisão de Benefícios e Pensão Universitária** (serviços `MTP03, MTP08`). A equipe de engenharia de dados verifica se os fragmentos indexados preservam corretamente o identificador do documento, o número da versão, a seção de origem e a vigência cadastrada no manifesto.

Durante os testes automatizados de regressão, recomenda-se conferir se a busca semântica e a busca lexical (BM25) recuperam os trechos normativos corretos mesmo diante de variações ortográficas, ausência de acentos ou uso de siglas institucionais como RPPS, SPSM, SISPREV, CTC, PcD e INPC.

## 5. Orientações de Governança e Transparência no Atendimento (MTPREV-SIM-17)
Sempre que o chatbot responder a uma pergunta do cidadão apoiado em trechos de `MTPREV-SIM-17`, a resposta deve citar explicitamente o identificador da fonte recuperada e manter linguagem clara, objetiva e acessível. Caso existam dois documentos vigentes com regras divergentes sobre **FAQ 2026 sobre Revisão de Benefícios e Pensão Universitária**, o assistente nunca deve escolher silenciosamente apenas uma versão sem alertar o usuário sobre o conflito identificado na base.

Em situações nas quais o cidadão mencione dados pessoais sensíveis na consulta sobre **FAQ 2026 sobre Revisão de Benefícios e Pensão Universitária**, a camada de minimização deve mascarar CPFs e matrículas antes do envio ao modelo de linguagem, garantindo conformidade estrita com a LGPD e com as políticas de privacidade do sistema acadêmico.

## 6. Checklist de Validação para Desenvolvedores e Avaliadores (MTPREV-SIM-17)
1. Confirmar que `MTPREV-SIM-17` aparece no manifesto fictício com todos os 12 campos obrigatórios preenchidos e sem colisão com os identificadores oficiais `MTPREV-DOC-01` a `MTPREV-DOC-53`.
2. Verificar se o tamanho médio dos chunks gerados permanece na faixa de 700 a 900 caracteres com sobreposição aproximada de 100 caracteres, preservando integridade semântica entre seções.
3. Validar que nenhum dado pessoal real ou CPF matematicamente válido consta nos exemplos deste documento ou nas consultas de estresse associadas a **FAQ 2026 sobre Revisão de Benefícios e Pensão Universitária**.

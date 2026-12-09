# Divisão do trabalho

Equipe de 4 pessoas, um monorepo (`mtprev/`) e quatro trilhas. Cada trilha é dona de um conjunto de pastas, e assim duas pessoas raramente editam o mesmo arquivo. O que o produto faz está em [plano-do-produto.md](plano-do-produto.md).

## Por que monorepo

- Um `docker compose up` sobe tudo, e o Final exige solução reproduzível com README único.
- Os contratos (esquemas Pydantic → OpenAPI → tipos TypeScript do front) mudam junto com quem os usa, num só PR.
- A entrega é um pacote só: código, dados, gabaritos e documentação.

## Estrutura e donos

```
mtprev/
├── compose.yaml, .env.example, README.md      # A
├── backend/
│   ├── src/plataforma/
│   │   ├── api/  nucleo/  agente/  llm/       # A
│   │   ├── aplicacao/  contratos/  persistencia/  # A
│   │   ├── armazenamento/  acervo/            # A
│   │   ├── camadas/                           # A (bronze, silver, gold)
│   │   ├── ingestao/                          # B
│   │   ├── indicadores/  relatorios/          # C
│   │   └── canais/  auditoria/                # C
│   └── tests/                                 # cada um no seu módulo
├── frontend/                                  # A
├── dominio/mtprev/
│   ├── esquemas/  regras/  prompts/           # A
│   ├── servicos/                              # D (catálogo e checklists)
│   └── acervo/                                # A (manifesto e documentos)
├── dados/
│   ├── geradores/                             # B
│   └── avaliacao/                             # D (casos e gabaritos)
└── docs/                                      # D (consolida); cada trilha escreve a sua parte
```

Tudo entra na `develop` por PR pequeno, com revisão de uma pessoa de outra trilha; a `main` recebe a `develop` a cada entrega fechada ([fluxo](../../AGENTS.md)). O arquivo `CODEOWNERS` aplica a tabela acima.

## Trilhas

Cada item abaixo é uma issue com o rótulo da trilha; o progresso é o que está fechado.

### A — Núcleo, agente e interfaces
- Infra: compose, configuração, segredos.
- API: autenticação e perfis, solicitações, máquina de estados, revisão, entrega.
- Dicionário de resposta versionado (RF10).
- Agente Agno: ferramentas com contrato e teste, barreira no código, geração fundamentada com fontes (RF05, RF06, RF11).
- Pipeline do acervo: os 40 documentos catalogados, OCR dos que precisam, remoção de dados pessoais, chunks, embeddings, índice, reindexação sem duplicar, exclusão (RF05).
- Comparação de duas configurações de chunking.
- Camadas de dados: schemas `bronze`, `silver` e `gold`, carga idempotente, refino com quarentena e o conjunto de exemplo (`atendimentos`).
- Next.js inteiro:
  - portal público, simulador, chatbot e área do segurado;
  - painel: filas, ficha da solicitação, revisão e decisão;
  - telas do relatório gerencial.
- Dashboard em Streamlit, exigência da disciplina (RF07).
- Documentos: arquitetura e quadro PEAS.

### B — Entrada de dados
- Worker e fila.
- Extração multiformato com origem (página, linha): texto, áudio (STT), PDF textual, PDF digitalizado (OCR), DOCX, JSON, XLSX, CSV (RF02, RF03).
- Geradores sintéticos: massa 1:1, 24 meses de histórico, casos com arquivos reais.
- Carga dos conjuntos gerados na `bronze` e o refino até a `silver` (`python -m plataforma.camadas`).

### C — Gestão, canais e auditoria
- Indicadores: views SQL no schema `gold`, só sobre a `silver`, e endpoints com os dados das 5 tabelas e dos 5 gráficos, com filtros de período, categoria e situação, denominadores explícitos e tratamento de duplicidade e ausência (RF07).
- Relatório gerencial: minuta gerada só a partir dos indicadores calculados, fila de revisão, aprovação e reprovação (RF08, RF09).
- Auditoria: registro por execução, limites, retentativas e retomada sem duplicar (RF12).
- Canal WhatsApp: Evolution API ligada à API do agente.

### D — Domínio, avaliação e entrega
- Ficha do contexto de aplicação (Final §3).
- Catálogo de serviços e checklists de documentos, conferidos contra o acervo.
- Conjunto de avaliação com gabarito, escrito antes de rodar o modelo: casos por serviço (completo, incompleto, ambíguo, adversarial) e perguntas de RAG (respondíveis, sem resposta, com conflito).
- Matriz de testes com evidências.
- Roteiro da demonstração.
- Relatório técnico: limitações, custos, riscos e registro do uso de IA.

## Marcos

| Marco | O que existe ao fim | Depende de |
|---|---|---|
| 1. Contratos | Esquemas Pydantic, OpenAPI, compose subindo Postgres, Redis e o volume de arquivos; front e worker rodando contra dados de exemplo | A |
| 2. Fluxo textual ponta a ponta | Solicitação de texto → agente → minuta → revisão → resposta entregue no portal | A, B (extração de texto), C (auditoria) |
| 3. Multiformato, RAG e gestão | Anexos em todos os formatos, acervo indexado com fontes, dashboard e relatório | B, A, C |
| 4. Avaliação e demonstração | Conjunto de avaliação rodado, métricas, WhatsApp, documentação final | D, todos |

O catálogo de serviços inicial sai da pesquisa já feita ([pesquisa](../pesquisa/mtprev-servicos-e-acervo.md)) no marco 1, para não travar o agente. A trilha D revisa esse catálogo e é dona dele daí em diante.

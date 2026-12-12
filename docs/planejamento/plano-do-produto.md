# Plano do produto — Atendimento inteligente MTPrev

Os requisitos estão em [requisitos/](../requisitos/projeto-final-requisitos.md); os fatos sobre o MTPrev, com fontes, estão em [pesquisa/](../pesquisa/). Este documento só diz **o que** vamos construir e **com quais dados**. A divisão do trabalho está em [divisao-de-tarefas.md](divisao-de-tarefas.md).

## 1. Superfícies

| Superfície | Quem usa | Para quê |
|---|---|---|
| **Portal público** (Next.js) | Cidadão sem login | Catálogo de serviços, página de cada serviço gerada do acervo (documentos exigidos, prazo, canal, fonte), simulador de aposentadoria, chatbot de orientação, consulta de andamento por protocolo com verificação de identidade |
| **Área do segurado** (mesmo Next, com login) | Segurado, com o CPF do cadastro | Nova solicitação (texto, áudio e anexos), minhas solicitações com linha do tempo, complementar pendência, ler e ouvir a resposta aprovada (TTS), avaliar o atendimento |
| **Painel privado** (Next, `/painel`) | Servidores do MTPrev, por perfil (seção 2) | Fila de solicitações, ficha com extração e origem, verificações, fontes do RAG, dicionário de resposta, minuta editável, decisão; dashboard; relatório gerencial; acervo; auditoria |
| **WhatsApp** (Evolution API → FastAPI) | Cidadão | O mesmo agente do site: orientação pelo RAG, andamento por protocolo com verificação, aviso de resposta aprovada, envio de áudio e de documento para uma solicitação existente. Só na demonstração |

O login do segurado imita o MT Login/gov.br com contas fictícias; não integra com nenhum serviço real.

Dependente e representante não têm cadastro próprio para entrar (quem pede pensão por morte, por exemplo): pedem pelo portal e acompanham com protocolo e código. O CPF que informam aparece no painel como não verificado, ao lado do cadastro que bate com ele. Andamento não vira pedido: a consulta por protocolo e a área respondem na hora.

Os canais reais do MTPrev servem de modelo. Ele atende por presencial, telefone e digital (chat/WhatsApp e e-mail). O canal digital foi 46,9% dos atendimentos de 2025 ([números §5.1](../pesquisa/numeros-para-dados-sinteticos.md)). Desde 01/12/2026, o Portal do Segurado (SISPREV) concentra os pedidos online ([serviços](../pesquisa/mtprev-servicos-e-acervo.md)).

## 2. Perfis do painel

Os nomes seguem as unidades reais do Decreto 2.231/2026. O perfil é o que o código autoriza; o nome da unidade é só rótulo.

| Perfil | Unidade de referência | Pode |
|---|---|---|
| `atendente` | Coordenadoria de Atendimento Previdenciário | Triar, pedir complementação, responder dúvidas; não aprova resposta |
| `analista_beneficios` | Coordenadorias de Concessão, CTC e Compensação, Cadastro | Analisar a solicitação, editar a minuta, **aprovar ou reprovar a resposta individual** (RF10) |
| `analista_gestao` | NGER (gestão estratégica) | Gerar a minuta do relatório e **aprovar ou reprovar o relatório gerencial** (RF09) |
| `gestor` | Superintendências e Diretoria de Benefícios | Dashboard e relatórios aprovados; não aprova resposta individual |
| `curador_acervo` | Unidade de Normas | No painel: ver o estado de cada documento no índice, suspender e devolver à busca, enviar o arquivo que a origem bloqueia, coletar e reindexar. Cadastrar, versionar e excluir (os 12 campos) é PR no manifesto do acervo, revisado como código |
| `auditor` | UNISECI (controle interno) | Somente leitura: trilha por protocolo, execuções do agente, custos |
| `admin` | — | Usuários e perfis |

A aprovação de relatório não aprova solicitação individual (RF09). São perfis e tabelas diferentes, e o código impõe isso.

## 3. Fluxos

**Solicitação individual** (estados do Final §9):

```
recebida → em_processamento → aguardando_revisao → aprovada → respondida
              │      ▲                 │
              ▼      │                 ├─→ reprovada / em_correcao ─┐
  aguardando_complementacao ←──────────┘                           │
              │                                                     │
              └──── complementação ──→ em_processamento ←──────────┘
  qualquer etapa automática ──falha──→ erro_processamento ──retomada──→ em_processamento
```

O agente propõe e o código transiciona. Só um humano com perfil `analista_beneficios` move para `aprovada`; só `aprovada` libera a entrega. Editar depois da aprovação gera nova versão e volta para `aguardando_revisao` (RF10).

**Relatório gerencial:** filtros → indicadores calculados por SQL → minuta (o modelo só comenta os números que recebe) → fila do `analista_gestao` → aprovado ou reprovado → disponível ao `gestor`.

**Acervo:** ficha com os 12 campos no manifesto, revisada por PR → coleta (ou envio do arquivo pelo painel, quando a origem bloqueia) → extração (OCR se preciso) → chunks → embeddings → índice com documento, versão, hash e página. Reindexar o mesmo texto não duplica; sair do manifesto tira os trechos, e a suspensão pelo curador tira o documento da busca sem apagar o índice.

## 4. Agente (Agno)

Um agente coordena e as ferramentas fazem o trabalho. Cada ferramenta tem contrato Pydantic de entrada e saída, docstring e teste sem modelo (RF11, Agentes 1 Etapa 2).

| Ferramenta | O que faz | Determinística? |
|---|---|---|
| `validar_arquivo` | Formato, tamanho, integridade | Sim |
| `extrair_conteudo` | Texto, tabelas e campos com origem (página, linha); OCR; transcrição de áudio | Parcial (OCR/STT) |
| `classificar_solicitacao` | Serviço MTP01–MTP10 ou `outros`/`revisao`, com campos extraídos e ausentes | Modelo, validado por esquema |
| `consultar_segurado` | Dados funcionais minimizados: sem CPF nem contato para o modelo | Sim |
| `consultar_solicitacao` | Estado e histórico por protocolo | Sim |
| `verificar_documentacao` | Checklist do serviço contra os anexos recebidos | Sim (regras em `dominio/`) |
| `simular_aposentadoria` | Regras de concessão parametrizadas | Sim (YAML da pesquisa) |
| `buscar_acervo` | Recuperação top-k com metadados e vigência | Sim |
| `responder_com_fontes` | Geração fundamentada, com abstenção e status de conflito | Modelo |
| `montar_dicionario_resposta` | Dicionário de resposta versionado (Final §9) | Sim |
| `gerar_minuta` | Texto da resposta a partir do dicionário | Modelo |
| `encaminhar_revisao` | Coloca na fila do perfil certo, com motivo | Sim |
| `calcular_indicadores` / `gerar_minuta_relatorio` | Dashboard e relatório | Sim / Modelo |

Barreira no código, como na Agentes 1 Etapa 3: todo dado que entra na minuta precisa constar da solicitação, dos anexos, das ferramentas ou dos trechos recuperados. Prazo, valor, idade e percentual, em algarismos ou por extenso, precisam constar com o mesmo número e a mesma unidade ("dias corridos" não vira "dias úteis") num trecho citado. Se não constar, a minuta não chega ao revisor e o caso vai para a análise manual.

No chatbot a barreira é mais estrita: o que o cidadão escreveu não é fonte, e a resposta não comunica decisão sobre o caso de quem pergunta, não se apresenta como pessoa e não fala das próprias instruções. Barrada, a resposta vira texto fixo. Pergunta ambígua recebe uma pergunta de volta, sem dado nenhum, e não duas seguidas. Pergunta sobre um pedido abre, na conversa, a consulta por protocolo e código: o modelo nunca vê o pedido. Quem diz que quer pedir recebe, na conversa, o formulário do pedido com o serviço que o modelo apontou e as próprias palavras: a pessoa confere e envia, e o modelo não registra nada nem vê o CPF. `python -m plataforma.agente.avaliacao` mede, contra o modelo, perguntas legítimas, ambíguas e de ataque.

## 5. Dados

### 5.1 Acervo do RAG: real

Há 53 documentos oficiais no manifesto (`dominio/mtprev/acervo/manifesto.yaml`), catalogados com os 12 campos da pesquisa ([acervo](../pesquisa/mtprev-servicos-e-acervo.md#acervo-candidato)): Carta de Serviços (34 serviços), FAQ (85 perguntas), LC 560/2014, EC 92/2020, cartilha de regras (fev/2026), instruções normativas, portarias, manuais e formulários. Antes de indexar:

- passar OCR na Portaria 1068/2026 e no calendário de salários;
- tirar o anexo nominal da Portaria 473/2026;
- não usar o Edital 01/2024 (lista beneficiários reais).

**Conflitos reais viram casos de teste.** O enunciado pede que fontes contraditórias e ausência de evidência sejam encaminhadas à revisão, e o acervo real já tem casos dos dois tipos:

- páginas com o fluxo antigo, do Portal do Servidor, convivendo com a notícia do SISPREV;
- a cartilha divergindo da norma em 4 pontos ([regras](../pesquisa/regras-previdenciarias-mt.md#lacunas));
- horários de atendimento divergentes entre quatro fontes oficiais;
- o calendário da prova de vida, que não existe (abstenção correta).

### 5.2 Base operacional: sintética

Criada por nós com gerador de semente fixa, com parâmetros lidos nas fontes. A massa de segurados é 1:1 com a real; as proporções vêm da pesquisa.

| Conjunto | Volume proposto | Calibrado por |
|---|---|---|
| Segurados (cadastro funcional) | **88.371** (1:1 com a massa real): 50.281 ativos, 30.012 aposentados/inativos, 8.078 pensionistas | DRAA 2025: plano, sexo, faixa etária, Poder/órgão, carreira, remuneração e benefício |
| Vida funcional | Vínculos, tempos e averbações de cada ativo | Distribuições do DRAA; tempo de contribuição sem fonte (lacuna, por isso parametrizado) |
| Dependentes | Para aposentados e pensionistas | Pensionistas por idade (o tipo de dependente é lacuna) |
| Solicitações com histórico de estados | ~24 meses (jan/2025–dez/2026), na escala de ~4,3 mil processos/ano mais CTC (~1,6 mil/ano) e averbações (~1,1 mil/ano) | Concessões por tipo, revisões, CTC e averbações por trimestre |
| Atendimentos (metadados) | ~100 mil, por canal e assunto | 60.177 em 2025, divididos por canal e por assunto |
| Avaliações de atendimento com texto | Alguns milhares, uma parte com texto gerado por modelo | Satisfação publicada por canal |
| Casos ricos com arquivos reais | ~300 solicitações com anexos de verdade: PDF textual, PDF digitalizado com ruído, DOCX, XLSX, CSV, JSON, áudio | Checklists de documentos de cada serviço |
| Conjunto de avaliação com gabarito | ~60 casos: cada serviço × completo, incompleto, ambíguo e adversarial; perguntas de RAG respondíveis, sem resposta e com conflito | Gabarito escrito antes de rodar o modelo (IA Gen 2 §6) |

Regras do gerador:

- nomes, endereços e telefones vêm do Faker `pt_BR`;
- os CPFs têm dígito verificador **inválido de propósito**, como na Agentes 1, para não coincidir com pessoa real;
- municípios e órgãos são os reais de MT;
- textos livres (relatos, reclamações, áudios) são gerados por modelo a partir de fichas estruturadas, e a ficha é o gabarito.

## 6. Arquitetura

Como ficou no código: [arquitetura](../arquitetura.md).

Monólito modular, não microsserviços. O RF11 exige que estados, permissões e liberação sejam controlados pela aplicação, e isso cabe numa transação de banco.

| Container | Papel |
|---|---|
| `web` | Next.js: portal, área do segurado e painel |
| `api` | FastAPI: autenticação e perfis, solicitações, estados, revisão, entrega, auditoria, agente |
| `worker` | Fila (Redis): extração, OCR (Tesseract local, por privacidade), transcrição, indexação, geração de minutas |
| `postgres` | PostgreSQL + pgvector: base operacional, acervo vetorial, camadas de dados, auditoria |
| `redis` | Fila e cache |
| volume `arquivos` | Originais preservados (RF02), endereçados por sha256, atrás da interface `armazenamento` (trocável por S3). A imagem `minio/minio` não está mais publicada no Docker Hub |
| `evolution` | Evolution API v2.3.8, só na demonstração ([canal](../pesquisa/canal-whatsapp.md)) |

### Camadas de dados

Os dados que alimentam dashboard e relatório passam por três schemas do mesmo Postgres
(`python -m plataforma.camadas`):

| Camada | O que guarda | Quem escreve |
|---|---|---|
| `bronze` | Cada linha do arquivo como chegou, só acréscimo (um gatilho recusa alteração e exclusão); o lote é idempotente pelo sha do conteúdo | Carga da trilha B |
| `silver` | O registro validado pelo contrato Pydantic do conjunto, ligado à linha bronze de origem; duplicado pela chave e inválido vão para `silver.rejeitados` com o motivo; ausência fica nula | Refino, com o contrato da trilha A |
| `gold` | Views dos indicadores do RF07, com o denominador em coluna própria | Migrações da trilha C |

Dashboard e relatório leem só a `gold`. A base operacional (pedidos, estados, revisão) fica fora
das camadas: o RF11 exige que a mudança de situação seja transação da aplicação.

### Ferramentas do curso: o que entra

| Ferramenta | Entra? | Motivo |
|---|---|---|
| PostgreSQL + pgvector | Sim | Base operacional e índice vetorial no mesmo lugar (Dados 1) |
| Agno | Sim | Agente com ferramentas, saída estruturada e filtro de dados pessoais (Agentes 1) |
| Pydantic / JSON Schema | Sim | Dicionário de resposta e contratos das ferramentas |
| API OpenAI (LLM, embeddings, STT, TTS) | Sim | Chave do usuário; `gpt-6-luna` no agente (escolha medida com `python -m plataforma.agente.comparar`); `text-embedding-3-large` reduzido a 1536 dimensões, com trechos de 1200 caracteres e 200 de sobreposição (escolha medida com `python -m plataforma.acervo.avaliar`) |
| Streamlit | Sim | Exigência da disciplina para o dashboard (RF07), sobre as mesmas views `gold`, só leitura: lê `/indicadores` da API com o token do painel, e o perfil é decidido pela API. A revisão da minuta (RF09) fica no painel |
| Superset | Não | O dashboard é em Streamlit, exigência da disciplina |
| n8n | Não | A Evolution liga direto no FastAPI; o nó da comunidade não tem trigger no n8n 2.x |
| MongoDB, Hop, Beam, OpenMetadata | Não | JSONB no Postgres cobre o semiestruturado; as camadas de dados são schemas do Postgres e um comando Python, sem orquestrador |

## 7. Cobertura dos requisitos

| RF | Onde |
|---|---|
| RF01 | Área do segurado, protocolo, consulta com verificação, WhatsApp |
| RF02–RF03 | `worker` + `validar_arquivo`/`extrair_conteudo` + casos ricos |
| RF04 | Postgres + volume de arquivos por sha256; acervo separado da base operacional |
| RF05 | Pipeline do acervo + `buscar_acervo`/`responder_com_fontes` |
| RF06 | Chatbot no portal e no WhatsApp |
| RF07 | Dashboard em Streamlit: 5 tabelas, 5 gráficos, filtros de período, categoria e situação, sobre as views `gold` |
| RF08–RF09 | Relatório gerencial com fila do `analista_gestao` |
| RF10 | Dicionário de resposta versionado + aprovação do `analista_beneficios` |
| RF11 | Agente Agno + ferramentas com contrato e teste; [PEAS](../agente.md) |
| RF12 | Tabela de auditoria por execução; limites de chamadas, tempo e retentativas; retomada idempotente |

## 8. Regras com fonte ambígua

A data de corte (ingresso no serviço público ou filiação ao RPPS-MT) e as 4 divergências entre a cartilha e a norma ([regras §Lacunas](../pesquisa/regras-previdenciarias-mt.md#lacunas)) não são resolvidas pelo código. Nesses casos o simulador mostra as duas leituras, marca "conflito de fontes" e encaminha à revisão humana.

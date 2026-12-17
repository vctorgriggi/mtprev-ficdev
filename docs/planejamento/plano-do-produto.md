# Plano do produto — Atendimento inteligente MTPrev

Os requisitos estão em [requisitos/](../requisitos/projeto-final-requisitos.md); os fatos sobre o MTPrev, com fontes, estão em [pesquisa/](../pesquisa/). Este documento só diz **o que** vamos construir e **com quais dados**. A divisão do trabalho está em [divisao-de-tarefas.md](divisao-de-tarefas.md).

## 1. Superfícies

| Superfície | Quem usa | Para quê |
|---|---|---|
| **Portal público** (Next.js) | Cidadão sem login | Catálogo de serviços, página de cada serviço gerada do acervo (documentos exigidos, prazo, canal, fonte), simulador de aposentadoria, chatbot de orientação, consulta de andamento por protocolo com verificação de identidade |
| **Área do segurado** (mesmo Next, com login) | Segurado, com o CPF do cadastro | Nova solicitação (texto, áudio e anexos), minhas solicitações com linha do tempo, complementar pendência, ler e ouvir a resposta aprovada (TTS), avaliar o atendimento |
| **WhatsApp** (Evolution API, só na demonstração) | Cidadão | O mesmo chatbot do site, por texto ou áudio, consulta de andamento com protocolo e código, envio de áudio e documento para um pedido que espera complementação e aviso de resposta aprovada; o pedido novo se faz no site |
| **Painel privado** (Next, `/painel`) | Servidores do MTPrev, por perfil (seção 2) | Fila de solicitações, ficha com extração e origem, verificações, fontes do RAG, dicionário de resposta, minuta editável, decisão; dashboard; relatório gerencial; acervo; auditoria |

O login do segurado imita o MT Login/gov.br com contas fictícias; não integra com nenhum serviço real.

Dependente e representante não têm cadastro próprio para entrar (quem pede pensão por morte, por exemplo): pedem pelo portal e acompanham com protocolo e código. O site não pede o CPF deles. Andamento não vira pedido: a consulta por protocolo e a área respondem na hora.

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

A aprovação de relatório não aprova solicitação individual (RF09). São perfis e tabelas diferentes, e o código impõe isso. Quem escreve um texto não o aprova: a resposta reescrita e o relatório gerado ou editado esperam outra pessoa do mesmo perfil.

## 3. Fluxos

**Solicitação individual** (estados do Final §9):

```
recebida → em_processamento → aguardando_revisao → aprovada → respondida
em_processamento → aguardando_complementacao          (o agente vê que falta documento)
aguardando_revisao → aguardando_complementacao → em_processamento   (a complementação chega)
aguardando_revisao → em_correcao → em_processamento
aguardando_revisao → reprovada → aguardando_revisao   (sem a minuta do agente; o analista escreve)
etapa automática que falha → erro_processamento → em_processamento   (retomada)
```

O agente propõe e o código transiciona. Só um humano com perfil `analista_beneficios` move para `aprovada`; só `aprovada` libera a entrega, e a entrega sai na hora. Toda edição da minuta acontece antes, em `aguardando_revisao`, e gera nova versão que pede nova aprovação (RF10).

**Relatório gerencial:** filtros → indicadores calculados por SQL → minuta (o modelo só comenta os números que recebe) → fila do `analista_gestao` → aprovado ou reprovado → disponível ao `gestor`.

**Acervo:** ficha com os 12 campos no manifesto, revisada por PR → coleta (ou envio do arquivo pelo painel, quando a origem bloqueia) → extração (OCR se preciso) → chunks → embeddings → índice com documento, versão, hash e página. Reindexar o mesmo texto não duplica; sair do manifesto tira os trechos, e a suspensão pelo curador tira o documento da busca sem apagar o índice.

## 4. Agente (Agno)

O modelo chama duas ferramentas, `consultar_servico` e `buscar_acervo`; o código faz o resto antes
e depois dele (extração dos anexos, checklist, barreira, encaminhamento à revisão). A tabela das
ferramentas, com contrato, teste e evento de auditoria, está em [agente](../agente.md#ferramentas).

Barreira no código, como na Agentes 1 Etapa 3: todo dado que entra na minuta precisa constar da solicitação, dos anexos, das ferramentas ou dos trechos recuperados. Prazo, valor, idade e percentual, em algarismos ou por extenso, precisam constar com o mesmo número e a mesma unidade ("dias corridos" não vira "dias úteis") num trecho citado. Se não constar, a minuta não chega ao revisor e o caso vai para a análise manual.

No chatbot a barreira é mais estrita: o que o cidadão escreveu não é fonte, e a resposta não comunica decisão sobre o caso de quem pergunta, não se apresenta como pessoa e não fala das próprias instruções. Barrada, a resposta vira texto fixo. Pergunta ambígua recebe uma pergunta de volta, sem dado nenhum, e não duas seguidas. Pergunta sobre um pedido abre, na conversa, a consulta por protocolo e código: o modelo nunca vê o pedido. Quem diz que quer pedir é guiado: o assistente explica quem pode, o que separar para o caso contado e o prazo, com fonte, e então faz o pedido com a pessoa em três passos, com as próprias palavras dela. Ela confere e envia; o modelo não registra nada, e a barreira recusa o guia que diga o contrário. Barrado, o guia sai da ficha do catálogo. Pergunta falada, no site ou no WhatsApp, vira texto e segue o mesmo caminho. `python -m plataforma.agente.avaliacao` mede, contra o modelo, perguntas legítimas, ambíguas e de ataque.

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

Criada por nós com gerador de semente fixa (`plataforma.geradores`), com os parâmetros lidos nas
fontes em `dados/geradores/parametros.yaml`. A massa de segurados é 1:1 com a real; as proporções
vêm da pesquisa.

| Conjunto | Volume | Calibrado por |
|---|---|---|
| Segurados (cadastro funcional) | **88.371** (1:1 com a massa real): ativos, aposentados e pensionistas | DRAA 2025: plano, sexo, faixa etária, Poder/órgão, carreira, remuneração e benefício |
| Atendimentos (metadados e avaliação) | 24 meses, por canal, assunto e desfecho | 60.177 em 2025, divididos por canal e por assunto; satisfação publicada por canal |
| Solicitações com histórico | 24 meses, por serviço e situação | Concessões por tipo, revisões, CTC e averbações por trimestre |
| Casos com arquivos | 60 por padrão: o pedido de um segurado da massa e os formulários oficiais do serviço preenchidos, digitalizados (PDF ou PNG) ou fotografados (JPEG) | Formulários e checklists de cada serviço |
| Conjunto de avaliação com gabarito | 22 pedidos e 61 perguntas de RAG (`dados/avaliacao/`): completos, incompletos, ambíguos, adversariais, sem resposta e com conflito | Gabarito escrito antes de rodar o modelo (IA Gen 2 §6) |

Vida funcional e dependentes não são gerados: o tempo de contribuição e o tipo de dependente são
lacunas da pesquisa.

Regras do gerador:

- nomes vêm de listas em `parametros.yaml`; o que a massa não tem (RG, endereço, telefone, e-mail)
  é sorteado só no caso com arquivos, com telefone no bloco 90000 e e-mail em `example.com`;
- os CPFs têm dígito verificador **inválido de propósito**, como na Agentes 1, para não coincidir
  com pessoa real;
- municípios e órgãos são os reais de MT.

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

### Camadas de dados

Os dados que alimentam dashboard e relatório passam por três schemas do mesmo Postgres
(`python -m plataforma.camadas`):

| Camada | O que guarda | Quem escreve |
|---|---|---|
| `bronze` | Cada linha do arquivo como chegou, só acréscimo (um gatilho recusa alteração e exclusão); o lote é idempotente pelo sha do conteúdo | Carga da trilha B |
| `silver` | O registro validado pelo contrato Pydantic do conjunto, ligado à linha bronze de origem; duplicado pela chave e inválido vão para `silver.rejeitados` com o motivo; ausência fica nula | Refino, com o contrato da trilha A |
| `gold` | Views dos indicadores do RF07, com o denominador em coluna própria | Migrações da trilha C |

Dashboard e relatório leem só a `gold`. A base operacional (pedidos, estados, revisão) fica fora
das camadas: o RF11 exige que a mudança de situação seja transação da aplicação. O que entra nelas
é uma cópia só de leitura, sem dado pessoal: a cada minuto o worker leva à `bronze` os pedidos que
mudaram, uma versão por registro, e a `gold` conta a mais recente de cada um.

Conjuntos: `atendimentos` e `solicitacoes` são sintéticos (`plataforma.geradores`); `pedidos` é a
cópia dos pedidos feitos na plataforma (`camadas/pedidos.py`), e o filtro de origem separa os dois;
`rpps_segurados` é dado público real, baixado da API CADPREV por
`python -m plataforma.camadas coletar rpps_segurados` ([contrato](../contratos/rpps-segurados.md)).

### Ferramentas do curso: o que entra

De onde veio cada uma: o módulo, a aula e o item do desafio, conferidos nos enunciados originais.
Um intervalo, como "aulas 1 a 8", é o que o enunciado informa quando não separa por aula. O
material das aulas em si não foi conferido. Caminho sem pasta é de `backend/src/plataforma/`.

| Ferramenta | Entra? | De onde veio no curso | Onde está | Motivo |
|---|---|---|---|---|
| PostgreSQL + pgvector | Sim | Dados, aulas 1 a 8 (Desafio 1, RF06, RF08 e RF09); IA Generativa, aula 11 (Desafio 2, RF17) | `persistencia/`, `acervo/indice.py`, `infra/postgres/` | Base operacional e índice vetorial no mesmo lugar |
| Agno | Sim | Agentes, aulas 06 e 07 (Desafio 1, Etapas 2 a 4) | `agente/modelo.py` | Agente com ferramentas, limite de chamadas e saída estruturada. O filtro de dados pessoais é código próprio (`nucleo/minimizacao.py`) |
| Pydantic / JSON Schema | Sim | IA Generativa, aula 08 (Desafio 2, RF14); Agentes, aula 02 (Desafio 1, Etapa 3) | `contratos/` | Dicionário de resposta e contratos das ferramentas |
| API OpenAI (LLM, embeddings, STT, TTS) | Sim | IA Generativa, aulas 01 a 07 (Desafio 1, RF04, RF06 e RF07) e aula 11 (Desafio 2, RF17) | `agente/modelo.py`, `acervo/`, `ingestao/audio.py`, `aplicacao/voz.py` | Chave do usuário; `gpt-6-luna` no agente (escolha medida com `python -m plataforma.agente.comparar`); `text-embedding-3-large` reduzido a 1536 dimensões, com trechos de 1200 caracteres e 200 de sobreposição (escolha medida com `python -m plataforma.acervo.avaliar`) |
| Streamlit | Sim | IA Generativa, aula 13 (Desafio 2, RF20); Agentes, aula 06 (Desafio 1, Etapa 5) | `dashboard/` | Exigência da disciplina para o dashboard (RF07), sobre as mesmas views `gold`, só leitura: lê `/indicadores` da API com o token do painel, e o perfil é decidido pela API. A revisão da minuta (RF09) fica no painel |
| Superset | Não | Dados, aulas 1 a 17 (Desafio 1, RF13; Desafio 2, RF17 e RF18) | — | O dashboard é em Streamlit, exigência da disciplina |
| OCR (Tesseract) | Sim | IA Generativa, aulas 01 a 07 (Desafio 1, RF08) | `ingestao/ocr.py` | Lê localmente o PDF digitalizado e a imagem; o enunciado pede OCR, não cita o Tesseract |
| n8n | Sim, no WhatsApp | Agentes, aulas 13 a 16 (Desafio 2, Etapa 1); daqui saem só o Webhook e o HTTP Request | `infra/n8n/` | Entrega as mensagens entre a Evolution e a API ([guia](../../infra/n8n/README.md)); a fila, a varredura e as regras seguem no arq e no código |
| Apache Spark | Sim, como opção | Dados, aulas 9 a 17 (Desafio 2, RF25, que o pede como motor do Beam) | `camadas/spark.py`, `backend/Dockerfile.spark` | Refino bronze → silver num cluster simulado no Docker (um mestre e dois trabalhadores, profile `spark`), com `refinar CONJUNTO --motor spark`. O volume (cerca de 130 mil registros) não exige Spark: é escolha de tecnologia do projeto. A validação continua no contrato Pydantic, e o resultado é o mesmo do refino em Python, que segue o padrão (issue #96) |
| Apache Hop | Sim, sob demanda | Dados, aulas 9 a 17 (Desafio 2, RF20, RF22 e RF23) | `infra/hop/` | Orquestra a carga (`infra/hop`, profile `hop`): coletar ou carregar, refinar no Spark e conferir, parando na etapa que falha. Só orquestra: a regra de dados fica nos comandos do backend, com teste, e por isso não há pipeline `.hpl`. Sem agendamento (issue #97) |
| Apache Beam | Sim, sob demanda | Dados, aulas 9 a 17 (Desafio 2, RF25) | `beam/` | Agregação mensal dos atendimentos, de Parquet para Parquet, com DirectRunner e Spark (`beam/`, profile `beam`). É demonstração: o dashboard segue na `gold`, e a conferência com a view impede a regra de divergir. Usa o Spark 4.0.2 embutido no Beam, porque o 2.78 não conversa com o cluster 4.3 |
| MongoDB, OpenMetadata | Não | Dados: MongoDB, aulas 1 a 8 (Desafio 1, RF07); OpenMetadata, aulas 9 a 17 (Desafio 2, RF27) | — | JSONB no Postgres cobre o semiestruturado; as camadas de dados são schemas do Postgres |

As práticas do curso que o projeto segue, e onde elas aparecem:

| Prática | De onde veio no curso | Onde está no mtprev |
|---|---|---|
| Camadas bronze, silver e gold, com inválido separado e motivo | Dados, aulas 9 a 17 (Desafio 2, RF20, RF21, RF23 e RF26) | `backend/src/plataforma/camadas/`; views `gold` no dashboard |
| Divisão em trechos, busca e resposta com fonte (RAG) | IA Generativa, aulas 11 e 12 (Desafio 2, RF17 a RF19) | `backend/src/plataforma/acervo/`, `agente/orientar.py` |
| Barreira fora do prompt e texto do cidadão como dado | IA Generativa, aula 10 (Desafio 2, RF16); Agentes, aulas 01 e 04 (Desafio 1, Etapa 3) | `nucleo/barreira.py`, `agente/processar.py` |
| Quadro PEAS | Agentes, aula 01 (Desafio 1, Etapa 1) | [`docs/agente.md`](../agente.md) |
| Conta no código; o modelo só comenta o número | Agentes, aulas 04 e 06 (Desafio 1, Etapa 2); Desafio 2, Etapa 6 | `indicadores/`, `relatorios/`, `nucleo/simulacao.py` |
| Conferência humana antes da entrega | Agentes, aula 05 (Desafio 1, Etapa 5); IA Generativa, aulas 08 a 14 (Desafio 2, RF24) | `aplicacao/revisao.py`, fichas do painel |
| Reenvio que não duplica | Agentes, aula 15 (Desafio 2, Etapa 1) | `aplicacao/solicitacoes.py`, `auditoria/idempotencia.py` |
| Medição contra gabarito | IA Generativa, aulas 08 a 14 (Desafio 2, RF23); Agentes, aula 03 (Desafio 1, critério "Medição e falhas") | `dados/avaliacao/`, `agente/placar.py` |

Estas são escolha do grupo. Os enunciados dos desafios não as ensinam nem as pedem; se alguma foi
vista em aula, sobretudo no módulo Python para IA, que o enunciado do Final cita e de que o grupo
não tem desafio, está **não conferido**.

| Ferramenta | O que os enunciados dizem | Onde está |
|---|---|---|
| FastAPI | Não citam | `api/` |
| SQLAlchemy e Alembic | Agentes (Desafio 1, ambiente sugerido) pede o SQLAlchemy só como dependência do Agno; Alembic, não citam | `persistencia/`, `backend/migrations/` |
| Redis com arq | Não citam | `worker.py` |
| Next.js, MUI e Tailwind | Não citam | `frontend/` |
| Evolution API | Agentes (Desafio 2) cita o WhatsApp como canal de origem, sem a ferramenta | `canais/whatsapp/` |
| Docker Compose | Não citam | `compose.yaml`, `compose.producao.yaml` |

## 7. Cobertura dos requisitos

| RF | Onde |
|---|---|
| RF01 | Portal e área do segurado, protocolo, consulta com verificação |
| RF02–RF03 | Validação na API (`aplicacao/anexos.py`) + `extrair_anexo` no `worker` + casos com formulários |
| RF04 | Postgres + volume de arquivos por sha256; acervo separado da base operacional |
| RF05 | Pipeline do acervo + `buscar_acervo` + barreira |
| RF06 | Chatbot no portal e na área do segurado |
| RF07 | Dashboard em Streamlit: 5 tabelas, 5 gráficos, filtros de período, categoria e situação, sobre as views `gold` |
| RF08–RF09 | Relatório gerencial com fila do `analista_gestao` |
| RF10 | Dicionário de resposta versionado + aprovação do `analista_beneficios` |
| RF11 | Agente Agno + ferramentas com contrato e teste; [PEAS](../agente.md) |
| RF12 | Tabela de auditoria por execução; limites de chamadas, tempo e retentativas; retomada idempotente |

## 8. Regras com fonte ambígua

A data de corte (ingresso no serviço público ou filiação ao RPPS-MT) e as 4 divergências entre a cartilha e a norma ([regras §Lacunas](../pesquisa/regras-previdenciarias-mt.md#lacunas)) não são resolvidas pelo código. Nesses casos o simulador mostra as duas leituras, marca "conflito de fontes" e encaminha à revisão humana.

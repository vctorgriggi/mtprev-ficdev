# Projeto Final: Práticas de Desenvolvimento com IA

_Transcrição de `originais/FIC_DEV - Final - Desafio.pdf`. FIC_DEV — Programador de Sistemas com IA._

## Requisitos gerais da plataforma inteligente de atendimento e processamento de solicitações governamentais

- **Carga horária:** 60 Horas
- **Modalidade:** equipe de 04 (quatro) estudantes
- **Conteúdos avaliados:** Todos os módulos
- **Versão:** 1.0 — 2026

> **Produto esperado**
>
> Mínimo produto viável e reproduzível, com interface de atendimento, processamento de arquivos, armazenamento persistente, geração aumentada por recuperação (RAG), painel de indicadores, elaboração de relatórios, revisão humana e disponibilização de respostas aprovadas. A aplicação deverá demonstrar um fluxo completo, desde o registro da solicitação até a entrega da resposta ao solicitante.

> **ATENÇÃO:** O domínio de aplicação, as regras de negócio e o acervo institucional serão definidos para cada situação-problema, sem modificar os requisitos gerais especificados a seguir neste documento.

## 1. Contextualização

As Secretarias de Governo recebem solicitações de cidadãos e de outros interessados relacionadas aos serviços sob sua responsabilidade. Essas demandas podem envolver documentos, consultas a bases de dados, conferência de requisitos e elaboração de respostas. A diversidade de formatos e procedimentos torna necessário organizar o processamento das informações e assegurar a rastreabilidade das decisões.

O projeto final consiste no desenvolvimento de uma aplicação Web que integre os conhecimentos adquiridos nos módulos de Python para IA, Fundamentos de Dados para IA, Inteligência Artificial Generativa e Agentes Inteligentes. Os componentes desenvolvidos nos desafios anteriores poderão ser reaproveitados ou adaptados sempre que pertinentes.

O funcionamento geral da aplicação pode ser expresso por meio de um fluxo conceitual que determina as etapas e respectivas operações, conforme mostra a tabela a seguir.

| Etapa | Operação |
|---|---|
| Cidadão | Solicitação e documentos |
| Recepção e validação | Protocolo e arquivos de entrada |
| Processamento | Extração, classificação e persistência |
| Recuperação e análise | RAG e regras de negócio |
| Atendimento individual | Dicionário de resposta → minuta individual → revisão humana → resposta aprovada ao cidadão |
| Gestão | Dashboard → minuta gerencial → revisão humana → relatório aprovado ao gestor |
| Reprovação ou pendência | Correção e retorno ao processamento |
| Agente inteligente | Coordenação, ferramentas e auditoria |

## 2. Objetivos

### 2.1. Objetivo geral

Desenvolver uma aplicação Web baseada em Inteligência Artificial que permita aprimorar o atendimento ao cidadão, mediante o processamento de solicitações, a recuperação de informações institucionais, a elaboração de respostas fundamentadas e a produção de indicadores gerenciais, mantendo a supervisão humana sobre os resultados produzidos.

### 2.2. Objetivos específicos

- Facilitar o acesso do cidadão às informações e aos serviços públicos.
- Identificar e classificar as solicitações recebidas.
- Processar informações provenientes de diferentes formatos de arquivos.
- Construir uma base de conhecimento utilizando documentos institucionais.
- Utilizar técnicas de geração aumentada por recuperação (RAG).
- Disponibilizar uma interface conversacional para atendimento ao cidadão.
- Produzir indicadores relacionados às solicitações recebidas.
- Elaborar minutas de relatórios gerenciais e respostas individuais.
- Implementar mecanismos de conferência e aprovação humana.
- Desenvolver um agente inteligente capaz de coordenar as atividades da aplicação.
- Assegurar a rastreabilidade das informações e dos resultados produzidos.

## 3. Definição do contexto de aplicação

Antes da implementação, cada equipe deverá caracterizar o problema atribuído, preenchendo a ficha abaixo. Os elementos específicos do domínio deverão permanecer separados dos componentes comuns, preferencialmente em configurações, esquemas, documentos e funções de negócio próprios.

| Elemento | Definição a ser elaborada pela equipe |
|---|---|
| Secretaria / órgão | Identificação do órgão e setor responsável. |
| Situação-problema | Descrição do processo atual, dificuldades e finalidade da aplicação. |
| Serviços atendidos | Tipos de solicitações aceitos e limites de competência. |
| Dados e documentos | Campos obrigatórios, formatos, acervo e fontes autorizadas. |
| Regras de negócio | Critérios de análise, pendências, cálculos e encaminhamentos. |
| Responsável humano | Perfil autorizado a revisar e decidir. |
| Indicadores específicos | Medidas relevantes para o domínio e respectivas fórmulas. |
| Resposta esperada | Conteúdo, formato e canal de disponibilização ao solicitante. |

### Exemplos ilustrativos de aplicação

| Contexto | Possíveis solicitações |
|---|---|
| Saúde | Pedido de agendamento de consulta e acompanhamento do pedido. |
| Educação | Solicitação de declaração ou informação sobre matrícula. |
| Justiça | Orientação sobre serviços e encaminhamento de requerimentos. |
| Fazenda | Solicitação de certidão fiscal ou esclarecimento tributário. |
| Órgão fundiário competente | Solicitação de informações ou certidão relativa a imóvel. |

Os exemplos não estabelecem competências legais nem procedimentos oficiais. Cada equipe deverá delimitar o serviço efetivamente representado no protótipo.

## 4. Requisitos funcionais — entrada e conhecimento

### RF01 — Recepção de solicitações

Disponibilizar interface Web para registro de solicitações em linguagem natural, identificação dos dados necessários e inclusão de anexos. Gerar protocolo único, registrar data, categoria, situação e vínculo com o solicitante. Permitir complementação de informações e consulta ao andamento, com controle de acesso.

### RF02 — Entrada de dados em múltiplos formatos

Aceitar texto digitado, áudio, PDF textual ou digitalizado, JSON, DOCX, planilha eletrônica (XLSX) e CSV. Validar formato, tamanho e integridade dos arquivos, preservar os originais e informar erros de leitura sem interromper o serviço.

| Formato | Processamento esperado |
|---|---|
| Texto digitado | Interpretação, classificação e extração |
| Áudio | Transcrição e extração de informações |
| PDF textual | Extração de textos, campos e tabelas |
| PDF digitalizado | Reconhecimento óptico de caracteres (OCR) |
| DOCX | Extração de textos, tabelas e campos |
| JSON | Leitura e validação de dados estruturados |
| XLSX | Extração e processamento de dados tabulares |
| CSV | Leitura, validação e processamento de registros |

### RF03 — Extração, transformação e validação

Transcrever áudio; extrair texto e tabelas de documentos; aplicar OCR quando necessário; interpretar estruturas JSON, CSV e XLSX. Normalizar campos, identificar duplicidades, inconsistências e ausências, classificar solicitações e produzir registros estruturados validados por esquema. Preservar a referência ao arquivo, página, linha ou trecho de origem. Não inventar dados ausentes.

### RF04 — Persistência dos dados

Armazenar solicitações, dados extraídos, documentos, estados, decisões e histórico em base persistente adequada. Distinguir os registros operacionais do acervo de conhecimento. Garantir integridade, isolamento entre usuários e recuperação após reinício.

### RF05 — Construção e utilização do RAG

Construir uma base de conhecimento a partir de documentos institucionais autorizados. Extrair conteúdo, segmentar textos em trechos (chunks), gerar embeddings e indexá-los em armazenamento vetorial com metadados de origem e versão. Implementar recuperação de trechos relevantes e geração de respostas fundamentadas nesses trechos. RAG é o processo de recuperação e geração, não apenas o banco vetorial. Atualizar o índice sem duplicação e impedir o uso de fontes excluídas ou sem autorização. Na ausência de evidência ou em conflito não resolvido, encaminhar à revisão

## 5. Requisitos funcionais — análise e resposta

### RF06 — Chatbot de atendimento

Disponibilizar interface conversacional para receber perguntas, esclarecer requisitos, solicitar complementações e consultar o andamento. Utilizar o RAG para orientações fundamentadas e ferramentas autorizadas para consultar registros. Identificar-se como assistente virtual e não comunicar decisões administrativas ainda não aprovadas.

### RF07 — Dashboard de indicadores

Apresentar 05 (cinco) tabelas e 05 (cinco) gráficos resultantes do processamento dos registros, com filtros por período, categoria e situação. Incluir, no mínimo, quantidade de solicitações, distribuição por categoria e situação, pendências, aprovações, reprovações e tempo de processamento. Acrescentar indicadores específicos do domínio. Calcular valores por código ou consultas ao banco, explicitando denominadores e tratamento de duplicidades e dados ausentes.

### RF08 — Minuta do relatório

Gerar, a partir dos indicadores efetivamente calculados, um texto que descreva e sintetize os resultados do dashboard, identifique tendências observáveis, pendências e limitações. Registrar período, filtros, versão dos dados e indicadores utilizados. O modelo de linguagem não deverá inventar números nem inferir causalidade sem evidências. Permitir geração sob demanda.

### RF09 — Encaminhamento e revisão humana

Encaminhar a minuta do relatório à fila de trabalho do responsável, que deverá visualizar dados, gráficos e fontes, editar o texto, aprovar, reprovar ou solicitar correção. Registrar identidade do revisor, data, justificativa e versão revisada. A reprovação deverá impedir a publicação e permitir novo processamento. A aprovação do relatório gerencial não equivale à aprovação de uma solicitação individual.

### RF10 — Dicionário de resposta e entrega

Produzir, para cada solicitação, um dicionário de dados em Python ou estrutura equivalente serializável em JSON, contendo informações verificadas, resultado proposto, pendências, fontes e minuta de resposta. Validar o esquema e apresentar o conteúdo ao responsável. Somente após aprovação humana da versão individual, disponibilizar a resposta correspondente ao solicitante pelo canal definido. Alterações posteriores exigem nova aprovação.

## 6. Requisitos funcionais do agente inteligente

### RF11 — Coordenação das atividades por agente

Implementar um agente inteligente que coordene as atividades anteriores por meio de ferramentas e fluxos de execução. O agente deverá identificar a tarefa, selecionar ferramentas permitidas, interpretar seus resultados, acompanhar o estado do processo e encaminhar exceções ao responsável humano. A equipe deverá especificar o agente pelo quadro PEAS (medida de desempenho, ambiente, atuadores e sensores).

As ferramentas deverão possuir contratos de entrada e saída, documentação e testes independentes. O agente poderá acionar funções de extração, validação, recuperação RAG, consulta, cálculo de indicadores, geração de minutas e encaminhamento para revisão. Cálculos, permissões, transições de estado e liberação de respostas devem ser controlados pela aplicação, e não exclusivamente pelo modelo de linguagem.

### RF12 — Auditoria e tratamento de falhas

Registrar protocolo, etapas executadas, ferramentas acionadas, fontes, modelos, versões de prompts, tempos, erros e decisões humanas. Definir limites de chamadas, tempo de execução e novas tentativas. Em caso de falha, preservar o estado e permitir retomada segura, sem duplicar solicitações ou respostas.

## 6. Organização do acervo documental

Cada equipe deverá levantar documentos do órgão correspondente. Esses documentos constituirão a principal fonte de conhecimento institucional, permitindo construir o RAG, identificar regras de negócio e fundamentar respostas. As informações institucionais deverão ser reais, preferencialmente oficiais; os dados pessoais de simulação deverão ser fictícios.

| Campo | Descrição |
|---|---|
| Identificador | Código único do documento |
| Título | Denominação oficial |
| Órgão | Responsável pela publicação |
| Tipo | Lei, manual, portaria, formulário, cartilha etc. |
| Formato | PDF, DOCX, XLSX, CSV, JSON ou outro |
| URL | Endereço eletrônico de origem |
| Data de publicação | Data informada no documento |
| Data de acesso | Data de obtenção |
| Versão | Versão ou edição |
| Vigência | Período de validade, quando aplicável |
| Serviços relacionados | Consultas que poderão utilizar o documento |
| Finalidade | Como será utilizado na aplicação |

Verificar atualidade, vigência e pertinência. Documentos revogados poderão subsidiar análises históricas, mas não respostas sobre procedimentos atuais sem contextualização.

### Exemplos de documentos de interesse

| Código | Tipo de documento | Finalidade |
|---|---|---|
| DOC01 | Carta de Serviços ao Usuário | Identificar serviços oferecidos |
| DOC02 | Leis | Identificar direitos, deveres e requisitos legais |
| DOC03 | Decretos | Compreender a regulamentação |
| DOC04 | Portarias | Identificar procedimentos e regras administrativas |
| DOC05 | Instruções normativas | Identificar critérios de análise |
| DOC06 | Manuais de procedimentos | Compreender etapas dos serviços |
| DOC07 | Cartilhas de orientação | Informações acessíveis ao cidadão |
| DOC08 | Formulários de requerimento | Identificar campos e documentos obrigatórios |
| DOC09 | Perguntas frequentes (FAQ) | Identificar dúvidas recorrentes |
| DOC10 | Tabelas de valores | Subsidiar cálculos |
| DOC11 | Calendários e cronogramas | Identificar datas e prazos |
| DOC12 | Bases de dados abertas | Consultas estruturadas e análises |
| DOC13 | Relatórios de gestão | Indicadores institucionais |
| DOC14 | Relatórios estatísticos | Análises quantitativas |
| DOC15 | Relação de unidades de atendimento | Locais e canais de atendimento |
| DOC16 | Editais | Requisitos e critérios de seleção |

## 8. Fluxo geral de funcionamento

| Etapa | Resultado esperado |
|---|---|
| 1. Recepção e validação | Protocolo e arquivos validados. |
| 2. Extração e persistência | Dados estruturados e rastreáveis. |
| 3. Recuperação e análise | Evidências do acervo e verificações de negócio. |
| 4. Produção de resultados | Dicionário e minuta individual; indicadores agregados e minuta gerencial. |
| 5. Revisão humana | Decisão registrada para cada artefato. |
| 6. Correção ou liberação | Reprocessamento quando necessário; entrega somente da versão aprovada. |

A indexação do acervo é um fluxo de preparação e manutenção; o dashboard e o relatório gerencial operam sobre conjuntos de solicitações. Não é necessário gerar um relatório gerencial a cada atendimento. O agente coordena os fluxos conforme seus gatilhos e dependências.

## 9. Contrato de dados e controle de estados

O dicionário de resposta é uma representação estruturada de uma solicitação e de sua análise, distinta do dicionário de metadados que documenta os campos do sistema. A equipe deverá definir um esquema versionado, com tipos, obrigatoriedade, valores permitidos e regras de validação. O exemplo abaixo é genérico e deverá ser estendido conforme o domínio.

```json
{
  "protocolo": "EXEMPLO-0001",
  "categoria": "servico_exemplo",
  "dados_extraidos": {},
  "verificacoes": [],
  "fontes": [],
  "pendencias": [],
  "resultado_proposto": null,
  "minuta_resposta": null,
  "versao": 1,
  "situacao": "aguardando_revisao",
  "revisao": null
}
```

Os campos nulos representam informações ainda não disponíveis. A revisão deverá registrar decisão, responsável, data e versão aprovada. O dicionário interno poderá conter informações restritas; a resposta pública deverá conter apenas os campos autorizados.

### Estados mínimos da solicitação

Recebida → Em processamento → Aguardando revisão → Aprovada → Respondida. Quando houver dados insuficientes, utilizar Aguardando complementação; quando houver falha, utilizar Erro de processamento; quando a minuta for reprovada, utilizar Reprovada ou Em correção. A complementação ou correção deverá retornar ao processamento, mantendo o histórico.

## 10. Requisitos não funcionais

A aplicação deverá oferecer interface compreensível e acessível, organização modular, configuração reproduzível, proteção de credenciais, autenticação e autorização por perfil, validação de entradas e isolamento de sessões. Utilizar dados pessoais fictícios, minimizar informações enviadas a modelos externos e tratar documentos como conteúdo não confiável, inclusive diante de instruções maliciosas (prompt injection). A aprovação deverá ser imposta por controles de código e persistência, com registro auditável.

## 11. Entregáveis

Entregar código-fonte e configurações sem segredos; README com instalação e execução; dependências; ficha do contexto e regras de negócio; dados fictícios e gabaritos; esquemas de dados; acervo e instruções de indexação; documentação da arquitetura e do agente; matriz de testes e evidências; exemplos de dashboard, minutas, decisões e respostas; logs e relatório técnico com limitações, custos e riscos.

## Notas de transcrição

- A numeração das seções repete "6." (Requisitos funcionais do agente inteligente e Organização do acervo documental) e pula a seção 7; a transcrição mantém a numeração do original.
- RF05 termina em "encaminhar à revisão" sem ponto final, como no original.

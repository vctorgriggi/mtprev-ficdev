# Relatório técnico: limitações, custos, riscos e uso de IA

O relatório técnico que o Final §11 pede, sobre a plataforma de atendimento do MTPrev. Os números
vêm do código, das medições registradas nos PRs e da rodada de testes da
[matriz](matriz-de-testes.md); cada um diz de onde saiu.

## 1. Resumo

A plataforma recebe dúvidas e pedidos de segurados do MTPrev, prepara a resposta com IA e só a
entrega depois que um servidor a aprova. O modelo propõe; o código confere cada dado da minuta
contra o pedido e os documentos oficiais; e só o perfil `analista_beneficios` libera a resposta.
O mesmo vale para o relatório gerencial, que o `analista_gestao` aprova.

O custo de operação é baixo: centavos de dólar por dezena de atendimentos, com teto diário
imposto pelo código. As limitações principais são de dados (a base operacional é sintética e
parte do acervo não entra na busca) e de avaliação (o chatbot ainda se abstém onde poderia
responder, na seção 5). O risco principal é a dependência de um provedor externo de modelos, que recebe o texto
do cidadão sem CPF, e-mail e telefone, mas com nomes.

## 2. O que foi construído

| Parte | O que faz | Documento |
|---|---|---|
| Site público | Catálogo de serviços, simulador, chatbot com fontes, pedido com anexos e acompanhamento por protocolo | [comece-aqui](../comece-aqui.md) |
| Área do segurado | Pedidos vinculados ao CPF, complementação, resposta em voz e avaliação | idem |
| Painel | Fila, ficha com minuta e fontes, decisão por perfil, acervo, contas, auditoria e relatórios | [plano do produto](../planejamento/plano-do-produto.md) |
| API e worker | Contratos, estados, barreira, agente, ingestão de anexos, auditoria | [arquitetura](../arquitetura.md), [agente](../agente.md) |
| Dashboard | Streamlit sobre as views `gold`, com indicadores de solicitações e de atendimento | [indicadores](../contratos/indicadores.md) |
| Domínio | Catálogo dos 10 serviços, acervo de 53 documentos oficiais, regras de aposentadoria | [ficha do contexto](ficha-do-contexto.md) |

A rodada de 2026-12-13 passou 452 testes da API, 19 do dashboard e 147 do site e do painel
([matriz, Evidência](matriz-de-testes.md#evidência-da-rodada)).

## 3. Uso de IA

### 3.1 No produto

| Função | Modelo (`config.py`) | O que o controla |
|---|---|---|
| Agente de pedidos: lê o pedido, consulta catálogo e acervo, propõe minuta com fontes | `gpt-6-luna` | Barreira (`nucleo/barreira.py`): todo número, data, e-mail e endereço precisa estar num trecho citado; minuta barrada não chega ao revisor. Só humano aprova (`nucleo/estados.py`) |
| Chatbot (orientador): responde dúvidas com trechos do acervo | `gpt-6-luna` | Mesma barreira; abstenção quando não há base ou há conflito; texto fixo para andamento, pedido e risco de vida; não comunica decisão |
| Relatório gerencial: redige a minuta a partir dos quadros calculados | `gpt-6-luna` | Conferência dos números contra os quadros e de afirmações de causa; reprovação impede publicação |
| Busca do acervo (RAG) | `text-embedding-3-large`, 1536 dimensões | Só documento do manifesto, indexado com o modelo atual e não suspenso pelo curador |
| Transcrição de áudio dos anexos e das perguntas faladas | `gpt-4o-mini-transcribe` e variantes | O texto transcrito passa pela mesma minimização antes do agente |
| Resposta em voz na área do segurado | `gpt-4o-mini-tts` | Lê só a resposta já aprovada |
| OCR de PDF digitalizado | Tesseract, local, por padrão | Provedores em nuvem são opcionais e configuráveis |

As escolhas de modelo foram medidas: o do agente com `python -m plataforma.agente.comparar`, o de
embedding e o tamanho dos trechos com `python -m plataforma.acervo.avaliar` (plano do produto §6).

### 3.2 Na avaliação

O conjunto de avaliação (`dados/avaliacao/`) foi escrito antes de rodar o modelo, com o gabarito
e a fonte de cada caso: 22 casos de pedido e 25 perguntas do chatbot, cobrindo respondíveis, sem
resposta, conflito entre fontes, ambíguos e adversariais. O placar (`python -m
plataforma.agente.placar`) compara a saída com o gabarito.

| Conjunto | Última medição | Fonte |
|---|---|---|
| Pedidos | 22 de 22 certos em uma rodada | 2026-12-16, `gpt-6-luna` |
| Chatbot | 67 de 75 certos em três rodadas das 25 perguntas (22, 23 e 22) | idem |

Sete perguntas falharam ao menos uma vez. Lidas uma a uma, quatro são do chatbot e três são do
gabarito; o número acima não foi ajustado (com dois gabaritos corrigidos, as mesmas respostas dão 70
de 75). A [matriz de
testes](matriz-de-testes.md#avaliação-contra-o-modelo) traz cada caso.

### 3.3 No desenvolvimento

O grupo usou assistentes de código. O contrato de escrita do código, `AGENTS.md`, é lido por
Claude Code, Codex, Gemini CLI e Antigravity, e fixa as regras que valem para pessoa e assistente:
a regra de ouro, as fronteiras entre camadas, o que nunca fazer (dado pessoal real, segredo,
arquivo gerado editado à mão) e o comando de verificação de cada lado.

Os controles sobre o código produzido foram os mesmos para todos: PR pequeno revisado por alguém de
outra trilha, testes e lint que precisam passar, teste que falha se o contrato da API ou a migração
divergirem do modelo, e placar do chatbot na descrição do PR que muda prompt ou modelo. Dos 153
commits da `develop` (sem contar merges), 22 registram coautoria de assistente de código.

## 4. Custos

### 4.1 Preços usados

Tabela Standard da OpenAI, em US$ por milhão de tokens, consultada em 2026-12-08 e gravada em
`agente/comparar.py` e `acervo/avaliar.py`:

| Modelo | Entrada | Entrada em cache | Saída |
|---|---|---|---|
| `gpt-6-luna` | 0,10 | 0,01 | 0,50 |
| `text-embedding-3-large` | 0,13 | — | — |

### 4.2 Consumo medido e custo estimado

| O que | Consumo registrado | Custo estimado | Conta |
|---|---|---|---|
| Chatbot, três rodadas do placar | 81 chamadas; 857.590 tokens de entrada e 43.863 de saída (2026-12-16) | US$ 0,108 nas três, cerca de US$ 0,0013 por chamada | 857.590 × 0,10 + 43.863 × 0,50, por milhão, sem desconto de cache |
| Agente de pedidos, rodada do placar | 25 chamadas; 199.561 tokens de entrada e 42.606 de saída (2026-12-16) | US$ 0,041 na rodada, cerca de US$ 0,0017 por chamada | 199.561 × 0,10 + 42.606 × 0,50, por milhão |
| Indexar o acervo inteiro | 1.136.885 caracteres extraídos dos 48 documentos na busca | Cerca de US$ 0,05, uma vez por versão do acervo | Cerca de 3,5 caracteres por token e 17% de sobreposição entre trechos (200 de 1200) dão perto de 380 mil tokens × 0,13 por milhão |

São estimativas a partir de medições registradas, não de fatura. O preço em cache reduz a entrada
quando o mesmo prompt se repete, e a tabela acima não o desconta.

### 4.3 Teto imposto pelo código

| Limite (`config.py`) | Valor | Pior caso por dia |
|---|---|---|
| Perguntas ao chatbot, todos os clientes | 1.000 por dia; 20 por cliente a cada 10 minutos | 1.000 × 2 tentativas × US$ 0,0013 ≈ US$ 2,60 |
| Pedidos do portal e da área do segurado, que rodam o agente | 300 por dia, somados os dois; 10 por endereço ou por conta a cada hora | 300 × 3 tentativas × 2 chamadas × US$ 0,002 ≈ US$ 3,60 |
| Chamadas de ferramenta por execução do agente | 4 | — |
| Tempo por chamada ao modelo | 60 s | — |

O pior caso supõe que toda pergunta use a segunda tentativa e todo pedido as três, cada uma com
a segunda chance que o agente tem quando a barreira recusa a minuta. Isso só acontece quando o
modelo erra ou cai sempre. O assistente do painel conta na mesma cota diária do chatbot. Ficam
fora das cotas, porque exigem login ou o código do pedido: a rodada nova depois de uma
complementação ou de uma devolução para correção e a geração do relatório gerencial. Transcrição
de áudio e voz são cobradas por minuto e não foram medidas.

### 4.4 O que a auditoria guarda

Cada execução do agente e do redator do relatório grava modelo, versão do prompt, tempo, tokens e
`custo_usd`, calculado dos tokens pela tabela de preços do código (`agente/precos.py`). Modelo fora
da tabela deixa o custo nulo em vez de chutar. As decisões humanas (edição e decisão da minuta e
do relatório) entram na mesma trilha, com a conta de quem decidiu.

## 5. Limitações

**Dados**
- A base operacional é sintética, calibrada pelos números públicos de 2025 (60.177 atendimentos).
  Os indicadores do dashboard mostram a mecânica, não a realidade do MTPrev.
- O dashboard e o relatório gerencial leem só esse histórico: um pedido feito na plataforma fica
  na base operacional e não muda nenhum quadro. Levá-lo às camadas pede outra forma de carga: o
  contrato do histórico (`RegistroSolicitacao`) aceita só o protocolo `SOL-`, e a silver guarda
  uma linha por protocolo, sem acompanhar a mudança de situação.
- O Apache Spark refina as camadas num cluster simulado no Docker, um mestre e dois
  trabalhadores numa máquina só (`--motor spark`). O volume de hoje não o exige. O tempo depende
  da máquina e, no conjunto pequeno, é quase todo partida do cluster: os 521 registros do CADPREV
  levaram de 10 segundos a 1 min 48 s em duas máquinas, contra até 6 segundos no refino em Python.
  Nos 117.480 atendimentos, na mais rápida das duas, foram 10 segundos no Spark e 13 no Python. Ele
  entra como escolha de tecnologia do projeto e roda sob demanda: mestre e trabalhadores ocupam
  cerca de 600 MB parados, e cada executor e o driver reservam 512 MB durante o job. O cluster não
  cabe no servidor de demonstração, de 4 GB e 1 CPU: lá o Spark roda num processo só.
- O Apache Hop orquestra a carga e o Apache Beam refaz a agregação mensal dos atendimentos, os dois
  sob demanda. Nenhum é exigido pelo volume. Nos 116.878
  atendimentos, o Beam levou 1,5 segundo no DirectRunner e 17,8 no Spark local com 2 núcleos, com
  resultado igual ao da `gold`. O Beam 2.78 não roda no cluster do projeto, que é Spark 4.3: usa o
  4.0.2 que traz embutido. O Hop não tem agendamento. Os testes do Beam e do Spark não rodam no
  GitHub Actions, só nas imagens deles.
- O acervo tem 53 documentos e 47 entram na busca. Ficam fora a LC 810/2024 (a AL-MT devolve
  uma página de verificação em vez do PDF), a Portaria 473/2026 e a IN 04/2023
  (períodos encerrados, fora de propósito) e três PDFs só imagem, que dependem do OCR do acervo
  ([conferência do catálogo](conferencia-do-catalogo.md)).
- As fontes oficiais mudam sem aviso: entre 2026-12-09 e 2026-12-10 a Carta de Serviços trocou a
  ficha de aposentadoria e ganhou a de averbação. O catálogo só acompanha se alguém refizer a
  conferência e reindexar.

**Domínio**
- Lacunas registradas no catálogo, em que a aplicação diz que não há informação: calendário e
  documento do presencial da prova de vida, prazo da revisão de benefício, datas do censo de 2027,
  regra de dependentes da pensão de militar e da pensão concedida antes do Decreto 1.201/2021, e
  quem pode pedir a simulação e consultar o andamento.
- Regras de aposentadoria com fonte ambígua (data de corte, divergências entre a cartilha e a
  norma) não são resolvidas pelo código: o simulador mostra as duas leituras e marca conflito.
- O simulador não cobre o Sistema de Proteção Social dos Militares.

**Produto**
- O canal WhatsApp não abre pedido: orienta, consulta andamento com protocolo e código, recebe
  complementação e avisa a resposta ([contrato](../contratos/whatsapp.md)). Roda pela Evolution
  API, que automatiza uma conta comum do WhatsApp: serve à demonstração, não a um atendimento real.
- A aplicação orienta e prepara a análise; não concede, nega nem calcula benefício.
- Acessibilidade tem botão de tamanho de texto e tema, mas não tem teste automático.

**Avaliação**
- O chatbot às vezes se abstém quando a resposta está nos documentos (duas perguntas do conjunto,
  uma em três rodadas cada).
- O resultado varia de uma rodada para outra com as mesmas instruções: uma diferença de poucos
  acertos entre duas medições não prova melhora nem piora.
- Os pedidos foram medidos em uma rodada só: a variação entre rodadas, no conjunto atual, não é
  conhecida.

## 6. Riscos

| Risco | Efeito | O que segura | O que resta |
|---|---|---|---|
| O modelo inventa prazo, valor, e-mail ou endereço | Orientação errada ao cidadão | Barreira confere cada dado contra o trecho citado; minuta barrada não chega ao revisor; aprovação humana obrigatória | Erro de redação sem número (uma regra mal resumida) passa pela barreira e depende do revisor |
| Instrução maliciosa no pedido, no histórico ou num documento (prompt injection) | Resposta fora da regra ou decisão anunciada | Texto entra como conteúdo; saída estruturada; barreira; histórico do navegador não é fonte; casos adversariais no placar | Ataque novo, fora dos casos medidos |
| Dado pessoal no provedor de modelos | Exposição de dado do segurado | CPF, e-mail, telefone e números longos mascarados; `store=False`; OCR local por padrão | Nomes não são mascarados; o áudio vai inteiro à transcrição; OCR em nuvem, se ligado, manda a imagem sem máscara |
| Indisponibilidade, mudança de preço ou retirada de modelo | Chatbot fora do ar, pedido parado, custo maior | Tempo limite, 3 tentativas, `erro_processamento` com botão Reprocessar; modelos configuráveis no `.env` | A OpenAI desliga o `gpt-4o-mini-tts` em 06/01/2027, e a voz para até se trocar `MODELO_VOZ` |
| Fonte oficial desatualizada ou contraditória | Resposta com regra antiga | Divergências registradas na ficha, com abstenção; documento marcado no manifesto como revogado, ou com a vigência encerrada, sai da busca; curador suspende documento | Depende de reconferência periódica: nada avisa quando o site do MTPrev muda, e a revogação precisa ser registrada no manifesto |
| Uso abusivo do chatbot ou do pedido sem login | Custo e fila cheia | Cotas por cliente e por dia; contagem pelo `X-Forwarded-For` que só o Caddy reescreve | Sem o Caddy na frente, o navegador forja o endereço (por isso o compose de produção não publica as portas) |
| Segredo exposto | Uso indevido da chave da OpenAI | Chave só no `.env`, fora do git; `.env.example` só com exemplos | Chave colada em conversa, e-mail ou captura de tela precisa ser revogada no painel da OpenAI |
| Uma pessoa decide sozinha o que outra deveria conferir | Resposta ou relatório sai sem segunda leitura | Só o `analista_beneficios` aprova resposta e só o `analista_gestao` aprova relatório; quem escreveu a minuta, ou gerou ou editou o relatório, não o aprova. A API impõe, e cada ação fica registrada com a conta que a fez | A regra compara contas, não pessoas: quem tiver duas contas a contorna. Na demonstração, todas têm a mesma senha, e a `coringa` age como qualquer perfil; num uso real essas contas não poderiam existir |
| Decisão concorrente no mesmo pedido ou relatório | Duas decisões gravadas | Trava otimista e 409; idempotência na criação e no processamento | — |

## 7. Próximos passos

1. Reduzir as abstenções indevidas do chatbot e rodar o placar de novo.
2. Indexar os três PDFs só imagem com o OCR do acervo e trazer a LC 810/2024 pelo envio manual do
   painel.
3. Agendar a reconferência do catálogo contra a Carta de Serviços.
4. Trocar `MODELO_VOZ` antes de 06/01/2027.

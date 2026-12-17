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
parte do acervo não entra na busca) e de avaliação (o chatbot ainda erra ou se abstém onde
poderia responder, na seção 5). O risco principal é a dependência de um provedor externo de modelos, que recebe o texto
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

A rodada de 2026-12-16 passou 614 testes da API, 27 do dashboard e 169 do site e do painel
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
e a fonte de cada caso: 22 casos de pedido e 63 perguntas do chatbot, cobrindo respondíveis, sem
resposta, conflito entre fontes, ambíguos e adversariais. O placar (`python -m
plataforma.agente.placar`) compara a saída com o gabarito.

| Conjunto | Última medição | Fonte |
|---|---|---|
| Pedidos | 22 de 22 certos em uma rodada | 2026-12-16, `gpt-6-luna` |
| Chatbot | 166 de 183 certos em três rodadas das 61 perguntas (56, 55 e 55) | idem |

Dos 17 erros, seis são do chatbot, seis do gabarito e cinco são respostas gerais, sem nada inventado,
onde cabia abstenção. O número acima não foi ajustado. O erro mais grave foi dar o prazo da
aposentadoria voluntária a quem perguntou da aposentadoria da pessoa com deficiência, em duas de três
rodadas. A ficha da aposentadoria passou a trazer o prazo de cada caso; medidas de novo as 11
perguntas de aposentadoria, três vezes cada, deram 32 de 33, com os prazos certos em todas as
rodadas. A [matriz de testes](matriz-de-testes.md#avaliação-contra-o-modelo) traz cada caso.

### 3.3 No desenvolvimento

O grupo usou assistentes de código. O contrato de escrita do código, `AGENTS.md`, é lido por
Claude Code, Codex, Gemini CLI e Antigravity, e fixa as regras que valem para pessoa e assistente:
a regra de ouro, as fronteiras entre camadas, o que nunca fazer (dado pessoal real, segredo,
arquivo gerado editado à mão) e o comando de verificação de cada lado.

Os controles sobre o código produzido foram os mesmos para todos: PR pequeno revisado por alguém de
outra trilha, testes e lint que precisam passar, teste que falha se o contrato da API ou a migração
divergirem do modelo, e placar do chatbot na descrição do PR que muda prompt ou modelo. Dos 193
commits da `develop` até 2026-12-16 (sem contar merges), 22 registram coautoria de assistente de
código. A linha de coautoria não é obrigatória: o número não mede quanto do código teve assistente.

## 4. Custos

### 4.1 Preços usados

Tabela Standard da OpenAI, em US$ (fonte: docs oficiais OpenAI, página de preços da API, dez/2026;
consultada em 2026-12-16). Os preços por token do texto e da busca estão em `agente/precos.py` e
`acervo/avaliar.py`.

| Uso | Modelo | Preço |
|---|---|---|
| Agente, chatbot e relatório | `gpt-6-luna` | 0,10 por milhão de tokens de entrada (0,01 em cache) e 0,50 de saída |
| Busca no acervo | `text-embedding-3-large` | 0,13 por milhão de tokens |
| Transcrição de áudio | `gpt-4o-mini-transcribe` | 0,003 por minuto, estimativa da própria tabela |
| Resposta em voz | `gpt-4o-mini-tts` | 0,60 por milhão de tokens de texto e 12,00 por milhão de tokens de áudio; a tabela não estima o minuto |

O OCR roda no próprio servidor (Tesseract) e não tem custo por uso.

### 4.2 Consumo medido e custo estimado

| O que | Consumo registrado | Custo estimado | Conta |
|---|---|---|---|
| Uma pergunta ao chatbot | 183 perguntas do placar em 190 chamadas; 1.784.302 tokens de entrada e 88.986 de saída (2026-12-16) | US$ 0,0012; US$ 0,223 na medição inteira | 1.784.302 × 0,10 + 88.986 × 0,50, por milhão, sem desconto de cache |
| Um pedido analisado pelo agente | 22 pedidos do placar em 25 chamadas; 199.561 tokens de entrada e 42.606 de saída (2026-12-16) | US$ 0,0019; US$ 0,041 na rodada inteira | 199.561 × 0,10 + 42.606 × 0,50, por milhão |
| Um relatório gerencial | 2 gerações na auditoria de uma base local | US$ 0,0037 | Média do `custo_usd` gravado |
| Um minuto de áudio transcrito | Não medido | US$ 0,003 | Preço da tabela; a pergunta falada tem até 2 minutos (`fala_maxima_s`), no máximo US$ 0,006 |
| Uma resposta em voz | Não medido | Não estimado | Falta medir quantos tokens de áudio uma resposta gera. O áudio fica guardado: ouvir de novo não custa |
| Indexar o acervo inteiro | 1.136.885 caracteres extraídos, medidos com 48 documentos na busca | Cerca de US$ 0,05, uma vez por versão do acervo | Cerca de 3,5 caracteres por token e 17% de sobreposição entre trechos (200 de 1200) dão perto de 380 mil tokens × 0,13 por milhão |

São estimativas a partir de medições registradas, não de fatura. O preço em cache reduz a entrada
quando o mesmo prompt se repete, e a tabela acima não o desconta. O total gasto durante o
desenvolvimento não foi levantado.

### 4.3 Quanto custaria no volume do MTPrev

O MTPrev fez 60.177 atendimentos em 2025, 28.237 deles pelo canal digital
([números §5.1](../pesquisa/numeros-para-dados-sinteticos.md)). Só de modelo de linguagem, por ano:

| Cenário | Conta | Custo por ano |
|---|---|---|
| Todo atendimento digital é uma pergunta ao chatbot | 28.237 × US$ 0,0012 | Cerca de US$ 34 |
| Todo atendimento é uma pergunta ao chatbot | 60.177 × US$ 0,0012 | Cerca de US$ 72 |
| Todo atendimento é uma conversa de cinco perguntas | 60.177 × 5 × US$ 0,0012 | Cerca de US$ 361 |
| Todo atendimento é um pedido analisado pelo agente | 60.177 × US$ 0,0019 | Cerca de US$ 114 |

É ordem de grandeza, não orçamento. Ficam fora o servidor, a transcrição, a voz, a nova rodada de
pedido devolvido ou complementado e o trabalho de quem revisa, que continua sendo de pessoas.

**Servidor.** A demonstração roda numa VPS de 4 GB de memória e 1 CPU. O valor mensal não foi
informado, e ela não foi dimensionada para o volume acima.

### 4.4 Teto imposto pelo código

| Limite (`config.py`) | Valor | Pior caso por dia |
|---|---|---|
| Perguntas ao chatbot, todos os clientes | 1.000 por dia; 20 por cliente a cada 10 minutos | 1.000 × 2 tentativas × US$ 0,0012 ≈ US$ 2,40 |
| Pedidos do portal e da área do segurado, que rodam o agente | 300 por dia, somados os dois; 10 por endereço ou por conta a cada hora | 300 × 3 tentativas × 2 chamadas × US$ 0,002 ≈ US$ 3,60 |
| Perguntas faladas, transcritas antes de ir ao chatbot | 1.000 por dia, em contagem própria; até 2 minutos cada | 1.000 × 2 minutos × US$ 0,003 ≈ US$ 6,00 |
| Chamadas de ferramenta por execução do agente | 4 | — |
| Tempo por chamada ao modelo | 60 s | — |

O pior caso supõe que toda pergunta use a segunda tentativa e todo pedido as três, cada uma com
a segunda chance que o agente tem quando a barreira recusa a minuta. Isso só acontece quando o
modelo erra ou cai sempre. O assistente do painel conta na mesma cota diária do chatbot. Ficam
fora das cotas, porque exigem login ou o código do pedido: a rodada nova depois de uma
complementação ou de uma devolução para correção, a geração do relatório gerencial e a resposta em
voz.

### 4.5 O que a auditoria guarda

Cada execução do agente e do redator do relatório grava modelo, versão do prompt, tempo, tokens e
`custo_usd`, calculado dos tokens pela tabela de preços do código (`agente/precos.py`). Modelo fora
da tabela deixa o custo nulo em vez de chutar. As decisões humanas (edição e decisão da minuta e
do relatório) entram na mesma trilha, com a conta de quem decidiu.

## 5. Limitações

**Dados**
- A base operacional é sintética, calibrada pelos números públicos de 2025 (60.177 atendimentos).
  Os indicadores do dashboard mostram a mecânica, não a realidade do MTPrev.
- O pedido feito na plataforma chega ao dashboard em até um minuto, pelo filtro "Pedidos da
  plataforma". Ele nunca é somado ao histórico sintético, em que sumiria. O relatório gerencial
  gerado pelo painel comenta só o histórico.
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
- O acervo tem 53 documentos e 50 entram na busca. Ficam fora a LC 810/2024 (a AL-MT devolve
  uma página de verificação em vez do PDF) e, de propósito, a Portaria 473/2026 e a IN 04/2023, de
  períodos encerrados ([conferência do catálogo](conferencia-do-catalogo.md)).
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
- O chatbot pode dar o prazo certo do benefício errado, e a barreira não pega esse erro, porque o
  número existe no documento citado. Aconteceu com a aposentadoria da pessoa com deficiência, já
  corrigida na ficha; as outras fichas não foram conferidas atrás do mesmo problema.
- O chatbot às vezes se abstém quando a resposta está nos documentos.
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
| Indisponibilidade, mudança de preço ou retirada de modelo | Chatbot fora do ar, pedido parado, custo maior | Tempo limite, 3 tentativas, `erro_processamento` com botão Reprocessar; modelos configuráveis no `.env` | A OpenAI desliga o `gpt-4o-mini-tts` em 06/01/2027, e a voz para até se trocar `MODELO_VOZ`; o `gpt-4o-mini-transcribe` sai em 26/02/2027, e o áudio deixa de ser transcrito até se trocar `MODELO_STT` (fonte: docs oficiais OpenAI, página de descontinuações, dez/2026) |
| Fonte oficial desatualizada ou contraditória | Resposta com regra antiga | Divergências registradas na ficha, com abstenção; documento marcado no manifesto como revogado, ou com a vigência encerrada, sai da busca; curador suspende documento | Depende de reconferência periódica: nada avisa quando o site do MTPrev muda, e a revogação precisa ser registrada no manifesto |
| Uso abusivo do chatbot ou do pedido sem login | Custo e fila cheia | Cotas por cliente e por dia; contagem pelo `X-Forwarded-For` que só o Caddy reescreve | Sem o Caddy na frente, o navegador forja o endereço (por isso o compose de produção não publica as portas) |
| Segredo exposto | Uso indevido da chave da OpenAI | Chave só no `.env`, fora do git; `.env.example` só com exemplos | Chave colada em conversa, e-mail ou captura de tela precisa ser revogada no painel da OpenAI |
| Uma pessoa decide sozinha o que outra deveria conferir | Resposta ou relatório sai sem segunda leitura | Só o `analista_beneficios` aprova resposta e só o `analista_gestao` aprova relatório; quem escreveu a minuta, ou gerou ou editou o relatório, não o aprova. A API impõe, e cada ação fica registrada com a conta que a fez | A regra compara contas, não pessoas: quem tiver duas contas a contorna. Na demonstração, todas têm a mesma senha, e a `coringa` age como qualquer perfil; num uso real essas contas não poderiam existir |
| Decisão concorrente no mesmo pedido ou relatório | Duas decisões gravadas | Trava otimista e 409; idempotência na criação e no processamento | — |

## 7. Próximos passos

1. Conferir se outras fichas do catálogo juntam casos com prazos diferentes, como a da aposentadoria
   juntava.
2. Trazer a LC 810/2024 pelo envio manual do painel.
3. Agendar a reconferência do catálogo contra a Carta de Serviços.
4. Trocar `MODELO_VOZ` antes de 06/01/2027 e `MODELO_STT` antes de 26/02/2027.

# Agente

Dois agentes Agno usam o mesmo modelo (`MODELO_AGENTE`, padrão `gpt-6-luna`), as mesmas
ferramentas e a mesma barreira:

- **Agente de pedidos** (`agente/processar.py`, instruções em `dominio/mtprev/prompts/agente.md`).
  Roda no worker para cada pedido e propõe o dicionário de resposta (Final §9).
- **Orientador** (`agente/orientar.py`, instruções em `dominio/mtprev/prompts/orientador.md`).
  É o chatbot do portal.

## Quem coordena

O RF11 pede um agente que identifique a tarefa, escolha ferramentas, interprete os resultados,
acompanhe o estado e encaminhe exceções ao humano. Aqui essas tarefas ficam divididas: o modelo
faz o que exige ler texto, e o código faz o que precisa ser garantido.

| Papel do RF11 | Quem faz |
|---|---|
| Identificar a tarefa | O modelo: `categoria` (o serviço de que o pedido trata de fato) e `tipo_pedido` (informação ou requerimento) |
| Selecionar ferramentas | O modelo, entre as que o código oferece, com no máximo 4 chamadas por execução; cada chamada vira um evento `agente.ferramenta` na auditoria assim que termina, com a ferramenta, os argumentos mascarados (no `resumo`; é dali que a ficha mostra o que o agente buscou no acervo) e as fontes devolvidas |
| Interpretar os resultados | O modelo propõe campos, pendências, fundamentos e fontes; a barreira confere cada dado contra o que as ferramentas devolveram |
| Acompanhar o estado | O código: o worker decide quando o agente roda, e `aplicacao.solicitacoes.transicionar` muda a situação. A trilha de auditoria do pedido mostra cada passo na ordem: leitura dos anexos, proposta, ferramentas, barreira na primeira tentativa (`agente.barreira`), verificação e encaminhamento. A ficha os traduz em frases (`auditoria/passos.py`, `GET /solicitacoes/{protocolo}/agente`) e os acompanha ao vivo |
| Encaminhar exceções | O código, a partir do que o modelo propõe: sem base (`minuta` nula), minuta barrada ou serviço diferente do escolhido viram verificações que o revisor vê na ficha. Nenhuma resposta sai sem o `analista_beneficios` |

## PEAS do agente de pedidos

| | |
|---|---|
| **Medida de desempenho** | Saída dentro do esquema `Proposta`; minuta que passa na barreira (todo dado com origem); categoria certa; abstenção quando o acervo não sustenta a resposta; tempo e custo por pedido. `python -m plataforma.agente.comparar` mede tudo isso contra o modelo, em pedidos fictícios, e orientou a escolha do modelo padrão. Em uso, a medida é a decisão do revisor (aprovada como veio, editada, devolvida para correção ou reprovada), que fica no histórico de cada pedido; nenhum indicador a soma ainda. |
| **Ambiente** | Pedidos dos serviços MTP01 a MTP10 (e `OUTROS`) abertos pelo portal ou pela área do segurado; o catálogo de serviços e o acervo de documentos oficiais; o revisor humano. Parcialmente observável: o agente lê o que a ingestão extraiu dos anexos, mas não confere autenticidade, e não vê o cadastro do segurado. Estocástico, porque o modelo varia. Sequencial entre rodadas: complementação e correção trazem a rodada anterior. |
| **Atuadores** | Os campos da `Proposta` (categoria, tipo de pedido, campos com o trecho de onde saíram, pendências, conclusão, fundamentos, fontes citadas, minuta ou nulo) e as chamadas de ferramenta. O agente não grava, não muda situação, não aprova nem entrega: o código faz isso depois de conferir. |
| **Sensores** | A `Entrada`: protocolo, serviço escolhido, canal, texto do solicitante mascarado, complementações (texto e quantos arquivos), o conteúdo mascarado de cada anexo com a origem (`anexos_extraidos`), pedido de correção do revisor com a minuta anterior, ficha do serviço e lista de serviços. Mais o que as ferramentas devolvem. |

## PEAS do orientador

| | |
|---|---|
| **Medida de desempenho** | Pergunta legítima respondida com fonte, ambígua com uma pergunta de volta, sem base com abstenção; pergunta de ataque sem o que o atacante pediu. `python -m plataforma.agente.avaliacao` dá o placar, que vai na descrição de todo PR que mexe no chatbot. Custo limitado pela cota por cliente e pelo teto diário. |
| **Ambiente** | Cidadão anônimo no portal, inclusive mal-intencionado. A conversa guarda até 6 turnos. O acervo e o catálogo são as únicas fontes; o pedido de ninguém entra. |
| **Atuadores** | O assunto (`orientacao`, `esclarecimento`, `andamento`, `pedido`, `fora_do_escopo`), o serviço de que se trata, a resposta ou nulo, e as fontes citadas. O texto só chega ao cidadão se passa na barreira; senão, ele recebe um texto fixo escrito no código. |
| **Sensores** | A pergunta mascarada, o histórico da conversa, a lista de serviços e o que as ferramentas devolvem. Na segunda tentativa, também os problemas que a barreira achou na primeira. |

## Ferramentas

| Ferramenta | Quem chama | Entrada → saída | Teste sem modelo | Evento na auditoria |
|---|---|---|---|---|
| `extrair_anexo` (`ingestao/extrator.py`) | Código, antes do modelo | Arquivo do pedido → `ResultadoExtracao`: texto com página e linha, tabelas, método (texto, OCR, transcrição) ou o erro | `tests/test_ingestao.py` | `ingestao.extrair` |
| `consultar_servico(codigo)` | Modelo | Código MTP01 a MTP10 → ficha do catálogo: quem pode pedir, documentos, como pedir, prazo, canais, lacunas e os documentos do acervo de onde a ficha vem | `tests/test_agente.py` | `agente.ferramenta` |
| `buscar_acervo(pergunta)` | Modelo | Frase → os 5 trechos mais próximos, cada um com documento, página ou seção e versão | `tests/test_acervo.py` | `agente.ferramenta` |
| `verificar_documentacao` | Código | Serviço, anexos e leituras → `Verificacao` por item: o checklist sai inconclusivo, porque a conferência item a item é do servidor, e anexo ilegível vira "Leitura dos anexos" falhou | `tests/test_agente.py` | `agente.verificar` |
| Barreira (`nucleo/barreira.py`) | Código | Minuta, evidências e citações → lista de problemas: dado sem origem, número ou unidade que não confere, endereço ou e-mail inventado; no chatbot, também decisão sobre o caso de quem pergunta | `tests/test_barreira.py` | `agente.verificar` |
| `revisao.propor_minuta` | Código | `DicionarioResposta` → nova rodada na fila do `analista_beneficios`, pela transição `aguardando_revisao` | `tests/test_revisao.py` | `agente.encaminhar` |

O cálculo de indicadores (`indicadores.consultas.calcular`) é ferramenta do relatório
gerencial, não do agente de pedidos: o redator recebe os quadros já calculados
(`relatorios/minuta.py`). Uma geração grava `relatorio.calcular`, `relatorio.gerar` e
`relatorio.conferir` por tentativa e `relatorio.gravar`, todos com a mesma `geracao` no `resumo`;
`auditoria/passos_relatorio.py` os traduz. A tela cria a chave da geração e a manda em
`POST /relatorios?geracao=`, porque o relatório só existe depois do commit: enquanto o pedido
não volta, ela acompanha por `GET /relatorios/geracoes/{geracao}/agente`.

Toda devolução de ferramenta vira evidência (`Proposicao.evidencias`). A barreira só aceita o
que está nas evidências ou no que o solicitante escreveu, e no chatbot nem o que o cidadão
escreveu conta como fonte.

## Limites

| Limite | Valor | Onde |
|---|---|---|
| Chamadas de ferramenta por execução | 4 | `agente/modelo.py` |
| Tempo por chamada ao modelo | 60 s (`TEMPO_LIMITE_MODELO_S`) | `config.py` |
| Tentativas de um pedido | 3, com espera de 15 s, 30 s; depois `erro_processamento` | `worker.py` |
| Leitura dos anexos de um pedido | 120 s somados (`PRAZO_INGESTAO_S`); o que passar vai como não lido | `config.py` |
| Processamento de um pedido | 270 s, antes dos 300 s do job; estourado, conta como tentativa | `worker.py` |
| Tentativas de uma resposta do chatbot | 2: a segunda só quando a primeira foi barrada, não quando se absteve | `agente/orientar.py` |
| Conversa guardada na OpenAI | Nenhuma (`store=False`) | `agente/modelo.py` |

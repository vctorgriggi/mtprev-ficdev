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
| Selecionar ferramentas | O modelo, entre as que o código oferece, com no máximo 4 chamadas por execução |
| Interpretar os resultados | O modelo propõe campos, pendências, fundamentos e fontes; a barreira confere cada dado contra o que as ferramentas devolveram |
| Acompanhar o estado | O código: o worker decide quando o agente roda, e `aplicacao.solicitacoes.transicionar` muda a situação |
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

| Ferramenta | Quem chama | O que devolve | Teste sem modelo |
|---|---|---|---|
| `consultar_servico(codigo)` | Modelo | Ficha do catálogo: quem pode pedir, documentos, como pedir, prazo, canais, lacunas e os documentos do acervo de onde a ficha vem | `tests/test_agente.py` |
| `buscar_acervo(pergunta)` | Modelo | Os 5 trechos mais próximos, cada um com documento, página ou seção e versão | `tests/test_acervo.py` |
| `verificar_documentacao` | Código | O checklist do serviço contra os anexos e o resultado da leitura de cada um; a conferência item a item fica com o servidor, então o checklist sai inconclusivo, e anexo ilegível vira "Leitura dos anexos" falhou | `tests/test_agente.py` |
| Barreira | Código | Os problemas da minuta ou da resposta: dado sem origem, número ou unidade que não confere, endereço ou e-mail inventado; no chatbot, também decisão sobre o caso de quem pergunta | `tests/test_barreira.py` |

Toda devolução de ferramenta vira evidência (`Proposicao.evidencias`). A barreira só aceita o
que está nas evidências ou no que o solicitante escreveu, e no chatbot nem o que o cidadão
escreveu conta como fonte.

## Limites

| Limite | Valor | Onde |
|---|---|---|
| Chamadas de ferramenta por execução | 4 | `agente/modelo.py` |
| Tempo por chamada ao modelo | 60 s (`TEMPO_LIMITE_MODELO_S`) | `config.py` |
| Tentativas de um pedido | 3, com espera de 15 s, 30 s; depois `erro_processamento` | `worker.py` |
| Tentativas de uma resposta do chatbot | 2: a segunda só quando a primeira foi barrada, não quando se absteve | `agente/orientar.py` |
| Conversa guardada na OpenAI | Nenhuma (`store=False`) | `agente/modelo.py` |

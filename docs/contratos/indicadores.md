# Contrato: indicadores do dashboard (RF07)

Dono: trilha C. Código em `backend/src/plataforma/indicadores/`; views nas migrações `0014`
(atendimentos) e `0024` (solicitações, com a origem).

## Rotas

- `GET /indicadores` → lista de `{nome, titulo, descricao, usa_filtros, conjunto, forma}`.
  `conjunto` é `atendimentos` ou `solicitacoes`; `forma` é `destaque` (uma linha só, para
  cartões) ou `detalhe` (tabela e gráfico).
- `GET /indicadores/{nome}?de=AAAA-MM-DD&ate=AAAA-MM-DD&categoria=<assunto>&situacao=<s>&servico=<MTPnn>&situacao_solicitacao=<s>&origem=<o>`
  → um `Quadro`. `situacao` aceita `resolvido`, `nao_resolvido` ou `nao_informado`;
  `situacao_solicitacao`, uma `SituacaoSolicitacao`; `servico`, um `CodigoServico`; `origem`,
  `historico` (o padrão, sintético) ou `plataforma` (pedidos feitos no sistema), nunca os dois.
- Cada quadro usa o período e só os filtros do seu conjunto (`categoria` e `situacao` nos
  de atendimento; `servico`, `situacao_solicitacao` e `origem` nos de solicitação). O que não se aplica é
  ignorado e não volta em `filtros`, para a mesma chamada servir à tela inteira.
- Perfis: `gestor` e `analista_gestao`. Nome desconhecido: 404. `de` depois de `ate` ou categoria
  fora de `^[a-z0-9_]{1,60}$`: 422.

## Quadro

| Campo | Observação |
| --- | --- |
| `nome`, `titulo`, `descricao`, `conjunto`, `forma` | Como no catálogo |
| `colunas` | `{nome, titulo, tipo}`; tipo é `mes`, `texto`, `inteiro` ou `taxa` |
| `linhas` | Um objeto por linha, com as chaves de `colunas`. Mês é o primeiro dia (`2026-07-01`); taxa vai de 0 a 1, com 4 casas, e é nula sem denominador |
| `denominador` | A fórmula de cada taxa, em texto |
| `tratamento` | Como duplicados e ausentes entraram na conta |
| `filtros` | Os filtros aplicados (vazios em quadro que não usa filtros) |
| `versao_dados` | Ex.: `solicitacoes: 1 lote(s), último a1b2c3d4e5f6`; o relatório junta os conjuntos com `; `. Com `origem=plataforma`, o conjunto é `pedidos` |
| `calculado_em` | Data e hora com fuso |

## Os quadros

| Nome | Linhas | Taxas e denominadores |
| --- | --- | --- |
| `atendimentos_por_canal` | Mês × canal | `taxa_resolucao = resolvidos / com_resolucao_informada`; `taxa_satisfacao = satisfeitos / avaliados` |
| `atendimentos_por_assunto` | Assunto, do mais ao menos procurado | `participacao = atendimentos / total no filtro`; `taxa_resolucao` como acima |
| `satisfacao_mensal` | Mês | `taxa_satisfacao = satisfeitos (ótimo ou bom) / avaliados`; `sem_avaliacao` em coluna |
| `canal_digital` (do domínio) | Mês | `participacao_digital = digitais / atendimentos`; digitais = whatsapp + email |
| `qualidade_dos_dados` | Medida | Recebidos, aceitos, recusados (duplicado, campo ausente, inválido) e aguardando refino sobre os recebidos; sem desfecho e sem avaliação sobre os aceitos. Não usa filtros |
| `solicitacoes_por_situacao` | Serviço × situação de hoje | `participacao_no_servico = na situação / do serviço` |
| `solicitacoes_mensais` | Mês de entrada | `pendentes` = recebidas no mês ainda sem resposta; `taxa_reprovacao = reprovações / (aprovações + reprovações)` do revisor sobre a resposta proposta |
| `tempo_de_processamento` | Serviço | `mediana_dias` e `p90_dias` sobre as respondidas (em aberto contada à parte); `taxa_no_prazo = respondidas em até prazo_dias / respondidas`, nula sem prazo |
| `resumo_solicitacoes` (destaque) | Uma | As contas acima sobre o recorte inteiro; `taxa_no_prazo` só sobre serviços com prazo |
| `resumo_atendimentos` (destaque) | Uma, ou nenhuma sem atendimento | Resolução, satisfação e participação do digital sobre o recorte inteiro |

O prazo vem da Carta de Serviços (`dominio/mtprev/servicos/`): só o que ela escreve como
"N dias corridos" vira número (`indicadores/prazos.py`), hoje MTP01 (120) e MTP03 (30). O
resto fica nulo, nunca estimado: MTP04 diz "Até 30 dias." sem dizer se corridos, e MTP05 tem um
prazo por caso. Aprovação aqui é do revisor sobre a resposta a uma solicitação, não do relatório.

## Telas

O dashboard (`dashboard/`) mostra os de `forma = destaque` como cartões na Visão geral e cada
`detalhe` como gráfico, tabela e "Como se calcula", separados por `conjunto`. A tabela traz
sempre todas as linhas; o gráfico pode recortar (por situação, mostra só as não respondidas,
porque as respondidas passam de 85% em todo serviço) e diz isso na legenda.

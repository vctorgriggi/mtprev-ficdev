# Contrato: indicadores do dashboard (RF07)

Dono: trilha C. Código em `backend/src/plataforma/indicadores/`; views na migração `0014`.

## Rotas

- `GET /indicadores` → lista de `{nome, titulo, descricao, usa_filtros}`.
- `GET /indicadores/{nome}?de=AAAA-MM-DD&ate=AAAA-MM-DD&categoria=<assunto>&situacao=<s>` →
  um `Quadro`. `situacao` aceita `resolvido`, `nao_resolvido` ou `nao_informado`.
- Perfis: `gestor` e `analista_gestao`. Nome desconhecido: 404. `de` depois de `ate` ou categoria
  fora de `^[a-z0-9_]{1,60}$`: 422.
- Ainda não registradas no `app.py` (TODO parte A).

## Quadro

| Campo | Observação |
| --- | --- |
| `nome`, `titulo`, `descricao` | |
| `colunas` | `{nome, titulo, tipo}`; tipo é `mes`, `texto`, `inteiro` ou `taxa` |
| `linhas` | Um objeto por linha, com as chaves de `colunas`. Mês é o primeiro dia (`2026-07-01`); taxa vai de 0 a 1, com 4 casas, e é nula sem denominador |
| `denominador` | A fórmula de cada taxa, em texto |
| `tratamento` | Como duplicados e ausentes entraram na conta |
| `filtros` | Os filtros aplicados (vazios em quadro que não usa filtros) |
| `versao_dados` | Ex.: `atendimentos: 3 lote(s), último a1b2c3d4e5f6` |
| `calculado_em` | Data e hora com fuso |

## Os quadros

| Nome | Linhas | Taxas e denominadores |
| --- | --- | --- |
| `atendimentos_por_canal` | Mês × canal | `taxa_resolucao = resolvidos / com_resolucao_informada`; `taxa_satisfacao = satisfeitos / avaliados` |
| `atendimentos_por_assunto` | Assunto, do mais ao menos procurado | `participacao = atendimentos / total no filtro`; `taxa_resolucao` como acima |
| `satisfacao_mensal` | Mês | `taxa_satisfacao = satisfeitos (ótimo ou bom) / avaliados`; `sem_avaliacao` em coluna |
| `canal_digital` (do domínio) | Mês | `participacao_digital = digitais / atendimentos`; digitais = whatsapp + email |
| `qualidade_dos_dados` | Medida | Recebidos, aceitos, recusados (duplicado, campo ausente, inválido) e aguardando refino sobre os recebidos; sem desfecho e sem avaliação sobre os aceitos. Não usa filtros |

### Sugestão para as telas (#62): 5 tabelas e 5 gráficos

| Quadro | Tabela | Gráfico |
| --- | --- | --- |
| `atendimentos_por_canal` | ✔ | Linha: atendimentos por mês, uma série por canal |
| `atendimentos_por_assunto` | ✔ | Barras: os 10 primeiros |
| `satisfacao_mensal` | ✔ | Linha: `taxa_satisfacao`, com `avaliados` no tooltip |
| `canal_digital` | ✔ | Barras empilhadas: whatsapp e email; linha: `participacao_digital` |
| `qualidade_dos_dados` | ✔ | Barras: recusados por motivo |

## Quando as solicitações chegarem à silver (trilha B, #67 e #69)

Os quadros de pendências, aprovações, reprovações e tempo de processamento precisam de um
conjunto `solicitacoes` na `silver`, com pelo menos:

| Coluna | Tipo | Para quê |
| --- | --- | --- |
| `protocolo` | texto, chave do conjunto | Duplicidade |
| `servico` | `CodigoServico` | Filtro de categoria |
| `situacao` | `SituacaoSolicitacao` (a atual) | Filtro de situação; pendentes, aprovadas, reprovadas |
| `recebida_em` | data e hora | Período |
| `concluida_em` | data e hora, nula se em aberto | Tempo de processamento (mediana e p90; em aberto fica fora e é contado à parte) |

Com isso entram `solicitacoes_por_situacao` (serviço × situação) e `tempo_de_processamento`
(serviço × mês), com as mesmas regras de denominador e ausência.

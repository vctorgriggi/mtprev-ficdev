# Indicadores (RF07) — trilha C

Os números do dashboard, calculados só a partir das views da `gold`, que por sua vez leem só a
`silver`. O contrato de cada quadro (colunas, fórmulas, denominadores) está em
`docs/contratos/indicadores.md`.

| Arquivo | O que faz |
| --- | --- |
| `../../../migrations/versions/0014_indicadores_gold.py` | Views `gold.atendimentos_agregados`, `qualidade_dos_dados`, `versao_dos_dados` |
| `../../../migrations/versions/0018_solicitacoes_nas_camadas.py` | `silver.solicitacoes` e a primeira forma das duas views de solicitações |
| `../../../migrations/versions/0024_pedidos_da_plataforma.py` | `silver.pedidos` e as views `gold.solicitacoes_agregadas` e `solicitacoes_tempos`, com a coluna `origem` |
| `quadros.py` | Os quadros: SQL, colunas, denominador, tratamento, conjunto e forma de cada um |
| `prazos.py` | O prazo da Carta em dias, quando ela o escreve em dias corridos |
| `consultas.py` | `calcular(sessao, nome, filtros)` e `catalogo()` |
| `esquemas.py` | `Filtros` e `Quadro`, o formato que sai pela API |
| `rotas.py` | `GET /indicadores` e `GET /indicadores/{nome}`, perfis `gestor` e `analista_gestao` |

## Por que contagens, e não taxas, na view

A `gold.atendimentos_agregados` e a `gold.solicitacoes_agregadas` guardam contagens. O
quadro soma numerador e denominador com o filtro aplicado e só então divide. Assim, a taxa de
julho e agosto juntos é a conta certa, e não a média das duas taxas. A exceção é o tempo:
mediana e p90 não se somam, então `gold.solicitacoes_tempos` guarda uma linha por solicitação
respondida, com os dias.

## Regras que valem para todo quadro

- Duplicados e registros fora do contrato ficam em `silver.rejeitados` e não entram em nenhuma
  conta; o quadro `qualidade_dos_dados` mostra quantos são e por quê.
- Campo ausente (desfecho, avaliação) conta no volume e fica fora do denominador da taxa.
- Sem denominador, a taxa é nula, nunca zero.
- O período é em meses inteiros: `de=2026-08-15` inclui agosto inteiro.

## Quadro novo

1. Se precisar de dado que a view não tem, uma migração nova com a view na `gold` (nunca editar
   migração que já entrou).
2. Uma `DefinicaoQuadro` em `quadros.py`, com denominador, tratamento e `conjunto` escritos. Se
   ler outro conjunto, o `WHERE {onde}` usa os filtros dele (`consultas._onde`).
3. Um teste em `tests/test_indicadores.py` com a conta feita à mão.

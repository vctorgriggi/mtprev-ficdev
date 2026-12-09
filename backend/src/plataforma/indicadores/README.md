# Indicadores (RF07) — trilha C

Os números do dashboard, calculados só a partir das views da `gold`, que por sua vez leem só a
`silver`. O contrato de cada quadro (colunas, fórmulas, denominadores) está em
`docs/contratos/indicadores.md`.

| Arquivo | O que faz |
| --- | --- |
| `../../../migrations/versions/0013_indicadores_gold.py` | Views `gold.atendimentos_agregados`, `qualidade_dos_dados`, `versao_dos_dados` |
| `quadros.py` | Os cinco quadros: SQL, colunas, denominador e tratamento de cada um |
| `consultas.py` | `calcular(sessao, nome, filtros)` e `catalogo()` |
| `esquemas.py` | `Filtros` e `Quadro`, o formato que sai pela API |
| `rotas.py` | `GET /indicadores` e `GET /indicadores/{nome}`, perfis `gestor` e `analista_gestao` |

## Por que contagens, e não taxas, na view

A `gold.atendimentos_agregados` guarda contagens por mês, canal, meio, assunto e situação. O
quadro soma numerador e denominador com o filtro aplicado e só então divide. Assim, a taxa de
julho e agosto juntos é a conta certa, e não a média das duas taxas.

## Regras que valem para todo quadro

- Duplicados e registros fora do contrato ficam em `silver.rejeitados` e não entram em nenhuma
  conta; o quadro `qualidade_dos_dados` mostra quantos são e por quê.
- Campo ausente (desfecho, avaliação) conta no volume e fica fora do denominador da taxa.
- Sem denominador, a taxa é nula, nunca zero.
- O período é em meses inteiros: `de=2026-08-15` inclui agosto inteiro.

## Quadro novo

1. Se precisar de dado que a view não tem, uma migração nova com a view na `gold` (nunca editar
   migração que já entrou).
2. Uma `DefinicaoQuadro` em `quadros.py`, com denominador e tratamento escritos.
3. Um teste em `tests/test_indicadores.py` com a conta feita à mão.

## O que falta

- TODO(parte A): registrar o roteador no `app.py`, gerar `openapi.json` e rodar `pnpm contrato`;
  as telas (#62) leem `colunas` e `linhas` de cada quadro.
- TODO(parte B): quando o histórico das solicitações chegar à `silver` (#67, #69), entram os
  quadros de solicitações por serviço e situação e de tempo de processamento, como descrito no
  contrato.

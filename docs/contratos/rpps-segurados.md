# Conjunto `rpps_segurados`: dado público real (issue #95)

O único conjunto real das camadas. Os outros (`atendimentos`, `solicitacoes`) são sintéticos.

## Fonte

- **API CADPREV**, do Ministério da Previdência (Subsecretaria dos Regimes Próprios), tabela
  `DRAA_ESTATISTICA`, filtrada em `sg_uf=MT` e `no_ente=Governo do Estado do Mato Grosso`.
- É o DRAA, a avaliação atuarial que o Estado envia todo ano: quantos ativos, aposentados e
  pensionistas o RPPS tem, por plano, órgão, categoria e sexo. Exercícios de 2015 em diante.
- Pública e sem login. Documentação: <https://apicadprev.trabalho.gov.br/api-docs/> (atrás de uma
  verificação anti-robô; os dados não). Pede no máximo uma requisição por segundo.
- **Sem dado pessoal:** cada linha é um grupo com a contagem, nunca uma pessoa. As tabelas do
  CADPREV que trazem nome (governança, contratos, atuário) não são coletadas.

## Como rodar

```bash
docker compose exec api python -m plataforma.camadas coletar rpps_segurados   # baixa e põe na bronze
docker compose exec api python -m plataforma.camadas refinar rpps_segurados   # bronze → silver
docker compose exec api python -m plataforma.camadas situacao
```

A coleta não tem agendamento: roda à mão, pelo comando ou pelo workflow do Apache Hop
(`infra/hop`), que coleta, refina e confere.

## O caminho

| Etapa | Onde | O que faz |
|---|---|---|
| Coleta | `camadas/coleta.py` | Baixa todas as páginas (5.000 linhas cada) antes de carregar; falhou no meio, nada entra. Corrige o texto misto da API (latin-1 com trechos em UTF-8). Grava um JSONL em ordem fixa: a mesma resposta dá o mesmo sha256 e não vira lote novo |
| Bronze | `bronze.lotes` | A URL da consulta fica em `origem`, a data em `carregado_em`, o conteúdo em `sha256` |
| Silver | `contratos/rpps_segurados.py` | O contrato escolhe os campos que usa e traduz o grupo: civil pela população, militar pela categoria. Linha idêntica repetida e linha fora do contrato vão para `silver.rejeitados` com o motivo |
| Gold | `gold.rpps_segurados` (migração 0023) | Segurados por exercício, massa e grupo, com duas regras da origem (abaixo) |
| Quadro | `indicadores/quadros.py`, `rpps_segurados` | Ativos, aposentados e pensionistas por exercício e massa, com a data de envio do DRAA e a da coleta |
| Tela | dashboard, aba "Dado público real" | Gráfico e tabela; cada aba diz se o dado é real ou sintético |

## Regras que vêm da origem

1. **De cada exercício conta só o envio mais recente.** O Estado pode retificar o DRAA; o envio
   novo traz as linhas de novo, com outra data.
2. **Militares contam uma vez.** De 2025 em diante a API repete a mesma massa militar no plano
   previdenciário e no "mantidos pelo Tesouro"; a view fica com a do Tesouro.
3. **A API não tem chave.** Duas linhas podem ter o mesmo exercício, órgão e categoria e contagens
   diferentes: são grupos distintos. O `identificador` é o sha256 da linha sem `te_situacao`, o
   andamento administrativo do envio, que muda sem mudar a massa; só a linha idêntica no resto
   conta como repetida.
4. **Sexo vazio conta zero.** O grupo só de homens vem com a contagem feminina nula.
5. **Os planos mudaram em 2022.** Até 2021 havia um plano civil; desde então os civis se dividem em
   previdenciário e financeiro. O quadro soma os dois.
6. **Lacuna da origem:** o DRAA de 2016 não traz pensionistas militares; o quadro mostra zero, que
   é o que a API declara, não uma conta nossa.

O relatório gerencial não usa este quadro: descreve o atendimento, num período, e estes números são
anuais.

## Conferência

O exercício 2025 bate com o que a pesquisa leu no PDF do TCE-MT
([números para dados sintéticos](../pesquisa/numeros-para-dados-sinteticos.md), §1.1):
civis 41.883 ativos, 26.027 aposentados e 6.420 pensionistas; militares 8.398, 3.985 e 1.658.

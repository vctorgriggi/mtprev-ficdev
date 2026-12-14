# Exemplos

O que a plataforma produz, para quem lê o repositório sem subir o ambiente (Final §11). Cada
arquivo é a resposta da API para o mesmo objeto, no contrato de hoje; a base é a de demonstração,
com dados sintéticos.

| Arquivo | O que mostra | Contrato |
| --- | --- | --- |
| `pedido-respondido.json` | Pedido com anexos lido pela ingestão, dicionário de resposta (dados extraídos com a origem, verificações, fontes do acervo, minuta), aprovação da analista e entrega | `SolicitacaoDetalhe` |
| `pedido-devolvido-ao-solicitante.json` | Pedido em que a equipe pediu complementação: decisão com justificativa e pendências | `SolicitacaoDetalhe` |
| `relatorio-aprovado.json` | Relatório gerencial: texto, quadros que o sustentam, versões e a revisão humana | `Relatorio` |
| `dashboard.json` | Os quadros do dashboard (RF07) sem filtro: colunas, linhas, denominador e tratamento | `list[Quadro]` |
| `*.auditoria.jsonl` | A trilha de cada um (RF12), uma linha por etapa: ator, quem decidiu, modelo, tokens, custo, duração, status; entrada e saída como sha256 | `EventoAuditoria` |

A trilha do relatório mostra a barreira em ação: a primeira redação foi recusada por um número
sem origem nos indicadores, e a segunda passou.

Regerar, depois do `fila_demo` e do `relatorios_demo` (`docs/deploy.md`, passo 4):

```bash
docker compose run --rm -v ./dados/exemplos:/saida api python -m plataforma.exemplos /saida
```

`tests/test_exemplos.py` falha quando um contrato muda e os arquivos ficam para trás.

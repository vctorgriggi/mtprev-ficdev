# Relatório gerencial (RF08, RF09) — trilha C

A minuta descreve os quadros dos indicadores (`indicadores/`); o analista de gestão revisa, e só o
aprovado chega ao gestor. Contrato da API em `docs/contratos/relatorio.md`.

| Arquivo | O que faz |
| --- | --- |
| `estados.py` | Tabela de transições: quem vai para onde, e o que pede justificativa |
| `verificacao.py` | A barreira: número sem origem nos quadros e afirmação de causa |
| `minuta.py` | O redator (o modelo, sem ferramentas); `Redator` é trocável nos testes |
| `servico.py` | Gerar, editar, decidir, regerar, listar e ler |
| `esquemas.py` | O que sai pela API |
| `rotas.py` | `/relatorios` |
| `dominio/mtprev/prompts/relatorio.md` | As instruções do redator |

Tabelas `relatorios`, `relatorios_versoes` e `relatorios_revisoes` em `persistencia/modelos.py`,
migração `0016`.

## Situações

```
gerar ──► em_revisao ──► aprovado (visível ao gestor; final)
             │  ▲
             │  └── editar (nova versão humana)
             ├──► em_correcao ──► regerar com a observação, ou editar ──► em_revisao
             └──► reprovado   ──► regerar do zero                     ──► em_revisao
```

Reprovar e pedir correção exigem justificativa. Aprovar o relatório não aprova solicitação
nenhuma: são perfis e tabelas diferentes.

## A barreira dos números

- Todo número do texto precisa estar numa linha de um quadro, na versão dos dados ou nas datas dos
  filtros. Uma taxa de 0,6667 vale escrita como 66,7%, 67%, 66,67% ou 0,67.
- Minuta do modelo com número sem origem é recusada; ele tem uma segunda chance com a lista do que
  foi recusado. Recusada de novo, nada é gravado e a rota responde 502. As duas tentativas ficam
  na auditoria (`relatorio.gerar`), a recusada como erro.
- Texto editado por humano não é bloqueado: o que a barreira acharia vira alerta na versão.
- "devido a", "porque", "provocou" e afins viram alerta: os quadros mostram o quê, não o porquê.
- Limite conhecido: dia e mês das datas (1 a 12) também valem como números, então "7
  atendimentos" passaria se julho estiver no recorte. A revisão humana cobre o resto.

## Versões e revisões

Cada texto é uma versão nova (do modelo ou de quem editou), sem apagar a anterior, com os alertas
dela. Quem gerou ou escreveu o texto não o aprova (`servico.autores`). Cada decisão grava revisor, data, justificativa e o número da versão revisada. Na correção,
o modelo recebe a justificativa e os mesmos quadros; na reprovação, os quadros são recalculados
com os mesmos filtros, porque os dados podem ter mudado.

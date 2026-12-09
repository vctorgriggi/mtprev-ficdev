# Auditoria (RF12) — trilha C

Uma linha por execução de etapa: quem fez, quando, quanto durou, quanto custou e como terminou.
A auditoria **registra, não decide**: retentativas (3, no worker), tempo limite do modelo
(`tempo_limite_modelo_s`) e idempotência continuam com os donos delas.

| Arquivo | O que faz |
| --- | --- |
| `modelos.py` | Tabela `auditoria` e `StatusEvento` (`ok`, `erro`, `abortado`) |
| `registro.py` | `registrar_evento`, `auditar` (contexto) e `@auditado` (decorador) |
| `idempotencia.py` | `ja_executado(sessao, chave)` antes de repetir efeito externo |
| `consultas.py` | Trilha por protocolo ou relatório; eventos de um dia |
| `rotas.py` | `GET /auditoria?protocolo=` ou `?relatorio_id=`, perfis `auditor` e `gestor` |
| `__main__.py` | `python -m plataforma.auditoria exportar --dia AAAA-MM-DD [--saida x.jsonl]` |

## Como uma etapa se audita

```python
from plataforma.auditoria.registro import auditar

async with auditar(
    "agente.propor", ator=TipoAtor.AGENTE, protocolo=protocolo,
    tentativa=tentativa, timeout_s=configuracao().tempo_limite_modelo_s,
) as execucao:
    proposta = await proponente.propor(...)
    execucao.modelo = "..."
    execucao.tokens_entrada, execucao.tokens_saida = ...
    execucao.fontes = [trecho.id for trecho in proposta.fontes]
    execucao.entrada, execucao.saida = texto_enviado, proposta.model_dump()
```

- Deu certo: `ok`. Exceção: `erro`, e a exceção segue para quem chamou (o worker decide se
  retenta). Passou de `timeout_s` ou foi cancelada: `abortado`.
- Grava numa sessão própria: se a etapa desfaz a transação dela, o registro fica.
- Falha ao gravar a auditoria vai para o log e não derruba o atendimento.
- O texto de erro sai mascarado (`nucleo.minimizacao.mascarar`); entrada e saída viram sha256,
  nunca o conteúdo.

## Idempotência

Etapa com efeito fora do sistema passa uma chave, como `entrega:<protocolo>:<rodada>`. Só o
sucesso ocupa a chave, então a tentativa que falhou não impede a próxima. Antes de repetir:
`if await ja_executado(sessao, chave): return`.

## O que falta da trilha A

Hoje a tabela está fora do `Base`, por decisão de não mexer nos arquivos da trilha A neste marco.
Por isso ela não existe no banco de desenvolvimento, e a exportação e a rota só funcionam depois
destes passos (todos marcados com `TODO(parte A)` no código):

1. Mover `EventoAuditoriaModelo` para `persistencia/modelos.py` e gerar a migração.
2. `app.include_router(auditoria.rotas.roteador)` no `api/app.py`, com `exportar_openapi` e
   `pnpm contrato`.
3. Tirar o fixture `tabela_auditoria` de `tests/test_auditoria.py` e pôr `auditoria` no
   `TRUNCATE` do `conftest.py`.
4. Chamar `auditar` no worker e no agente (pontos em `docs/contratos/auditoria.md`).

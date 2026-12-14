# Auditoria (RF12) — trilha C

Uma linha por execução de etapa: quem fez, quando, quanto durou, quanto custou e como terminou.
A auditoria **registra, não decide**: retentativas (3, no worker), tempo limite do modelo
(`tempo_limite_modelo_s`) e idempotência continuam com os donos delas.

A tabela é `EventoAuditoriaModelo`, em `persistencia/modelos.py` (migração `0015`); o
`StatusEvento` (`ok`, `erro`, `abortado`) fica em `contratos/enums.py`.

| Arquivo | O que faz |
| --- | --- |
| `registro.py` | `registrar_evento`, `auditar` (contexto), `@auditado` (decorador) e `anotar_decisao` (decisão humana, na transação de quem decide) |
| `idempotencia.py` | `ja_executado(sessao, chave)` antes de repetir efeito externo |
| `consultas.py` | Trilha por protocolo ou relatório; eventos de um dia |
| `rotas.py` | `GET /auditoria?protocolo=` ou `?relatorio_id=`, só o perfil `auditor` |
| `__main__.py` | `python -m plataforma.auditoria exportar --dia AAAA-MM-DD [--saida x.jsonl]` |

## Como uma etapa se audita

```python
from plataforma.auditoria.registro import auditar

async with auditar(
    "agente.propor",
    ator=TipoAtor.AGENTE,
    protocolo=protocolo,
    tentativa=tentativa,
    timeout_s=configuracao().tempo_limite_modelo_s,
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
sucesso ocupa a chave, então a tentativa que falhou não impede a próxima. A entrega se guarda pela
situação (só `aprovada` entrega) e a chave fica de registro; `ja_executado(sessao, chave)` é para
o efeito externo que não tenha situação que o guarde.

## Onde se audita

A tabela de etapas e onde cada uma se chama está em `docs/contratos/auditoria.md`.

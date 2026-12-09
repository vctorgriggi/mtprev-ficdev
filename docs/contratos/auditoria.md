# Contrato: auditoria (RF12)

Dono: trilha C. Código em `backend/src/plataforma/auditoria/`.

## Evento

| Campo | Tipo | Observação |
| --- | --- | --- |
| `id` | inteiro | |
| `protocolo` | texto (20) ou nulo | Solicitação atendida pela etapa |
| `relatorio_id` | inteiro ou nulo | Relatório gerencial atendido pela etapa |
| `etapa` | texto (60) | `<quem>.<o quê>`, ex.: `agente.propor`, `worker.entregar` |
| `ferramenta` | texto (80) ou nulo | Ferramenta do agente, se houver |
| `ator` | `sistema`, `agente`, `humano`, `solicitante` | `TipoAtor` |
| `modelo`, `versao_prompt` | texto ou nulo | Para etapas que chamam LLM |
| `fontes` | lista de texto | Identificadores dos trechos do acervo; nunca o texto |
| `inicio`, `fim` | data e hora com fuso | |
| `duracao_ms` | inteiro | |
| `tentativa` | inteiro | `job_try` do arq |
| `status` | `ok`, `erro`, `abortado` | `abortado` = passou do limite ou foi cancelada |
| `erro` | texto ou nulo | Mascarado; até 2000 caracteres |
| `tokens_entrada`, `tokens_saida` | inteiro ou nulo | |
| `custo_usd` | decimal (10,6) ou nulo | |
| `hash_entrada`, `hash_saida` | sha256 ou nulo | Prova o conteúdo sem guardá-lo |

`chave_idempotencia` fica só no banco (única, gravada apenas em evento `ok`).

## Leitura

`GET /auditoria?protocolo=MTP-...` ou `?relatorio_id=N` → lista de eventos em ordem de início.
Perfis: `auditor` e `gestor`. Sem filtro: 422. Rota ainda não registrada no `app.py`
(TODO parte A).

Exportação: `python -m plataforma.auditoria exportar --dia AAAA-MM-DD`, uma linha JSON por
evento, mesmo formato da rota.

## Onde as outras trilhas chamam

| Etapa sugerida | Lugar | Chave de idempotência |
| --- | --- | --- |
| `worker.processar` | `worker.iniciar_processamento` | — |
| `agente.propor` | `agente.processar`, em volta da chamada ao modelo | — |
| `worker.entregar` | `worker.entregar_resposta` | `entrega:<protocolo>:<rodada>` |
| `relatorio.gerar` | trilha C, #71 | `relatorio:<id>` |
| `whatsapp.enviar` | trilha C, #73 | `whatsapp:<protocolo>:<rodada>` |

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
Perfil: só `auditor` (plano do produto, seção 2). Sem filtro: 422.

Exportação: `python -m plataforma.auditoria exportar --dia AAAA-MM-DD`, uma linha JSON por
evento, mesmo formato da rota.

## Onde se chama

| Etapa | Lugar | Chave de idempotência |
| --- | --- | --- |
| `agente.propor` (ligada) | `agente.processar`, em volta da chamada ao modelo | — |
| `worker.entregar` (ligada) | `worker.entregar_resposta` | `entrega:<protocolo>:<rodada>` |
| `relatorio.gerar` (ligada) | `relatorios.servico`, uma por tentativa de redação | — |
| `whatsapp.enviar` | trilha C, #73 | `whatsapp:<protocolo>:<rodada>` |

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
| `responsavel` | texto (80) ou nulo | Login de quem decidiu, nas etapas humanas |
| `modelo`, `versao_prompt` | texto ou nulo | Para etapas que chamam LLM |
| `fontes` | lista de texto | Identificadores dos trechos do acervo; nunca o texto |
| `inicio`, `fim` | data e hora com fuso | |
| `duracao_ms` | inteiro | |
| `tentativa` | inteiro | `job_try` do arq |
| `status` | `ok`, `erro`, `abortado` | `abortado` = passou do limite ou foi cancelada |
| `erro` | texto ou nulo | Mascarado; até 2000 caracteres |
| `tokens_entrada`, `tokens_saida` | inteiro ou nulo | |
| `custo_usd` | decimal (10,6) ou nulo | Dos tokens, pela tabela de `agente/precos.py`; nulo se o modelo não está nela |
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
| `ingestao.extrair` (ligada) | `agente.processar`, leitura dos anexos; `ferramenta` = `extrair_anexo` | — |
| `agente.propor` (ligada) | `agente.processar`, em volta da chamada ao modelo | — |
| `agente.ferramenta` (ligada) | `agente.processar`, uma por chamada que o modelo fez, nas duas rodadas; `ferramenta` = o nome, `hash_entrada` = os argumentos, `fontes` = o que ela devolveu | — |
| `agente.verificar` (ligada) | `agente.processar`, checklist e barreira sobre a proposta | — |
| `agente.encaminhar` (ligada) | `agente.processar`, entrega do dicionário à fila de revisão | — |
| `worker.entregar` (ligada) | `worker.entregar_resposta` | `entrega:<protocolo>:<rodada>` |
| `relatorio.gerar` (ligada) | `relatorios.servico`, uma por tentativa de redação | — |
| `revisao.editar` (ligada) | `aplicacao.revisao.editar_minuta`; `ferramenta` = a versão nova | — |
| `revisao.decidir` (ligada) | `aplicacao.revisao.revisar`; `ferramenta` = a decisão | — |
| `relatorio.editar` (ligada) | `relatorios.servico.editar`; `ferramenta` = a versão nova | — |
| `relatorio.decidir` (ligada) | `relatorios.servico.decidir`; `ferramenta` = a decisão | — |
| `whatsapp.complementar` (ligada) | `canais.whatsapp.atendimento`, a complementação enviada pelo PRONTO; ator `solicitante` | — |
| `whatsapp.avisar` (ligada) | `canais.whatsapp.tarefas.avisar_whatsapp`, o aviso de resposta enviado | `whatsapp.aviso:<protocolo>:<rodada>` |

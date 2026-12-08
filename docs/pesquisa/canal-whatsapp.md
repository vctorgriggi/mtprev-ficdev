# Canal WhatsApp para o protótipo: Evolution API

Acesso a todas as fontes: 2026-12-08. Foco: demonstração de um dia, dados fictícios, mesmo agente do site (FastAPI) respondendo no WhatsApp. A Cloud API da Meta e o Telegram aparecem só como uma linha de comparação.

Convenções: **[doc]** = documentação oficial da Evolution; **[código]** = código-fonte da tag `2.3.8` no GitHub oficial, lido nesta sessão; **inferência** = conclusão minha a partir das fontes, não escrita nelas.

Fontes-base:
- Documentação: `doc.evolution-api.com` redireciona para `https://docs.evolutionfoundation.com.br/` (os caminhos antigos `/v2/en/...` retornam 404). Índice: https://docs.evolutionfoundation.com.br/llms.txt
- Repositório: `github.com/EvolutionAPI/evolution-api` redireciona para https://github.com/evolution-foundation/evolution-api

## 1. Versão, imagem e docker-compose

| Item | Achado | Fonte |
|---|---|---|
| Versão estável atual | `2.3.8`, publicada em 2026-11-23 e marcada como não pré-release. Há `2.4.0-rc1` e `2.4.0-rc2` (pré-release). O `package.json` da tag 2.3.8 declara `baileys` `7.0.0-rc.9`. | https://github.com/evolution-foundation/evolution-api/releases/tag/2.3.8 ; https://github.com/evolution-foundation/evolution-api/blob/2.3.8/package.json |
| Imagem oficial | `evoapicloud/evolution-api`, com tags `v2.3.8` e `latest` (as duas de 2026-11-23). | https://hub.docker.com/r/evoapicloud/evolution-api/tags ; README em https://github.com/evolution-foundation/evolution-api |
| Divergência na doc | A página Docker da doc ainda usa `evoapicloud/evolution-api:v2.1.1` nos exemplos. Fixe `v2.3.8` no compose, não `latest`. | https://docs.evolutionfoundation.com.br/evolution-api/install/docker |
| Dependências | A página Docker diz que PostgreSQL e Redis são pré-requisitos. O banco pode ser PostgreSQL ou MySQL (Prisma). O Redis é cache. | https://docs.evolutionfoundation.com.br/evolution-api/install/docker ; https://docs.evolutionfoundation.com.br/evolution-api/requirements/database ; https://docs.evolutionfoundation.com.br/evolution-api/requirements/redis |
| Compose de referência (repositório) | Quatro serviços: `api` (`evoapicloud/evolution-api:latest`, porta `127.0.0.1:8080:8080`, volume `evolution_instances:/evolution/instances`, `env_file: .env`), `frontend` (`evoapicloud/evolution-manager:latest`, porta `3000:80`), `redis` (`redis:latest`, `--appendonly yes`) e `evolution-postgres` (`postgres:15`). Declara a rede `dokploy-network` como `external: true`. | https://github.com/evolution-foundation/evolution-api/blob/main/docker-compose.yaml |
| Compose mínimo (doc) | Só o serviço da API, com `.env` contendo apenas `AUTHENTICATION_API_KEY`. | https://docs.evolutionfoundation.com.br/evolution-api/install/docker |

Variáveis de ambiente que importam para a demo (valores de exemplo em https://github.com/evolution-foundation/evolution-api/blob/main/.env.example e descrições em https://docs.evolutionfoundation.com.br/evolution-api/configuration/env):

| Variável | O que faz | Observação |
|---|---|---|
| `AUTHENTICATION_API_KEY` | Chave global. O `.env.example` diz que ela vai no header para criar instância. O header se chama `apikey` (OpenAPI da doc). | Única variável do `.env` mínimo da doc. |
| `SERVER_URL` | Endereço do servidor, usado para montar links internos, como os de webhook. | |
| `DATABASE_PROVIDER`, `DATABASE_CONNECTION_URI`, `DATABASE_CONNECTION_CLIENT_NAME` | Provedor, URI e nome do cliente. O nome do cliente separa instalações que usam o mesmo banco. | A página de banco também lista `DATABASE_ENABLED=true`. |
| `DATABASE_SAVE_DATA_INSTANCE` | Salva os dados da instância. | Define onde fica a sessão do WhatsApp (seção 2). |
| `CACHE_REDIS_ENABLED`, `CACHE_REDIS_URI`, `CACHE_REDIS_PREFIX_KEY`, `CACHE_REDIS_SAVE_INSTANCES` | Cache Redis. `SAVE_INSTANCES=true` guarda a conexão no Redis em vez do banco. | |
| `DEL_INSTANCE` | Minutos até apagar uma instância não conectada. `false` nunca apaga. | Use `false`. |
| `AUTHENTICATION_EXPOSE_IN_FETCH_INSTANCES` | Expõe as instâncias no endpoint de listagem. Padrão `true` no `.env.example`. | Também controla se o token da instância vai no payload do webhook (seção 3). |
| `WEBHOOK_GLOBAL_*`, `WEBHOOK_EVENTS_*` | Webhook global e eventos ligados. | Alternativa ao webhook por instância. |
| `WEBHOOK_RETRY_MAX_ATTEMPTS=10`, `WEBHOOK_RETRY_NON_RETRYABLE_STATUS_CODES=400,401,403,404,422` | Retentativas com backoff exponencial. | Estão no `.env.example`. A página de variáveis não as lista. |
| `N8N_ENABLED` | Liga a integração nativa com n8n (seção 5). Padrão `false`. | |
| `CONFIG_SESSION_PHONE_CLIENT`, `CONFIG_SESSION_PHONE_NAME` | Nome exibido na conexão do celular e o navegador simulado. | |

Para o setup local (inferência a partir do compose):
- Remova a rede `dokploy-network` ou crie-a antes. Ela está declarada como externa.
- O `frontend` publica a porta `3000`, que colide com o Next.js se ele usar a mesma porta.

## 2. Instância, QR code e reinício do container

- **Criar:** `POST /instance/create` com header `apikey`. Só `instanceName` é obrigatório. Campos opcionais: `qrcode` (padrão `true`), `integration`, `token`, `number`, `webhook{enabled,url,events}`. O exemplo de resposta mostra `integration: WHATSAPP-BAILEYS` e `status: connecting`. Fonte: https://docs.evolutionfoundation.com.br/evolution-api/create-instance
- **Conectar:** `GET /instance/connect/{instanceName}` devolve `code`, `base64` (imagem PNG do QR em data URI), `pairingCode` e `count`. O QR é lido pelo WhatsApp do celular do número que será o bot. Fonte: https://docs.evolutionfoundation.com.br/evolution-api/connect-instance
- **Estado:** `GET /instance/connectionState/{instanceName}`. Fonte: https://docs.evolutionfoundation.com.br/evolution-api/get-connection-state
- **Validade do QR:** `QRCODE_LIMIT`, descrito como "por quanto tempo o QR code durará", exemplo `30`. Fonte: https://docs.evolutionfoundation.com.br/evolution-api/configuration/env
- **Reinício do container [código]:**
  - Com `DATABASE_SAVE_DATA_INSTANCE=true`, as credenciais da sessão vão para a tabela `Session` do Postgres. O código também usa uma pasta local em `INSTANCE_DIR`. Fontes: `defineAuthState` em https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/api/integrations/channel/whatsapp/whatsapp.baileys.service.ts ; https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/utils/use-multi-file-auth-state-prisma.ts
  - Na subida, `waMonitor.loadInstance()` recarrega do banco as instâncias do `DATABASE_CONNECTION_CLIENT_NAME`. Reconecta sozinho as que estavam `open` ou `connecting` e pula as `close`. Fonte: `loadInstancesFromDatabasePostgres` e `setInstance` em https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/api/services/monitor.service.ts
  - **Inferência:** com os volumes do Postgres e de `/evolution/instances` preservados, reiniciar o container não exige novo QR. `docker compose down -v`, ou um banco novo, exige.

## 3. Webhooks

**Configuração por instância.** A doc conceitual e o código divergem:

| Fonte | Endpoint | Corpo |
|---|---|---|
| Doc conceitual | `/webhook/instance` | `url`, `webhook_by_events`, `webhook_base64`, `events` |
| OpenAPI da doc | `POST /webhook/set/{instanceName}` | `enabled`, `url`, `events`, `headers`, `base64` |
| **Código 2.3.8 [código]** | `POST /webhook/set/{instanceName}` | `{"webhook": {"enabled": true, "url": "...", "headers": {...}, "byEvents": false, "base64": false, "events": ["MESSAGES_UPSERT"]}}`, com `enabled` e `url` obrigatórios |

Fontes, na ordem da tabela:
- https://docs.evolutionfoundation.com.br/evolution-api/configuration/webhooks
- https://docs.evolutionfoundation.com.br/evolution-api/set-webhook
- https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/api/integrations/event/webhook/webhook.schema.ts e `webhook.router.ts`

Siga o código. Também dá para passar o `webhook` já no `instance/create`.

**Eventos.** A doc lista os eventos e o caminho de cada um quando `byEvents` está ligado. Os que importam:
- `MESSAGES_UPSERT`: "notifica quando uma mensagem é recebida".
- `QRCODE_UPDATED`: envia o base64 do QR.
- `CONNECTION_UPDATE`: estado da conexão.
- `SEND_MESSAGE`: mensagem enviada.

Fonte: https://docs.evolutionfoundation.com.br/evolution-api/configuration/webhooks

**Envelope do POST [código].** Corpo: `{event, instance, data, destination, date_time, sender, server_url, apikey}`.
- O `apikey` é o token da instância quando `AUTHENTICATION_EXPOSE_IN_FETCH_INSTANCES=true`, senão `null`.
- A URL só precisa casar com `^(https?://)`. HTTP simples serve, sem HTTPS público.
- Não há assinatura HMAC. A autenticação possível vem dos `headers` configurados no webhook. Se um deles for `jwt_key`, o código gera um `Authorization: Bearer <JWT>`.

Fontes: https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/api/integrations/event/webhook/webhook.controller.ts ; https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/api/services/channel.service.ts (`sendDataWebhook`)

**Mensagem recebida (`data` do `MESSAGES_UPSERT`) [código, `prepareMessage`].** Campos: `key` (com `remoteJid`, `fromMe`, `id`), `pushName`, `status`, `message`, `contextInfo`, `messageType`, `messageTimestamp`, `instanceId` e `source`.

| Tipo | Como chega |
|---|---|
| Texto | `extendedTextMessage` é normalizado: `messageType: "conversation"`, texto em `message.conversation`. |
| Áudio | `message.audioMessage`. |
| Documento | `message.documentMessage`. `documentWithCaptionMessage` é normalizado para `documentMessage`. |
| Bytes de mídia | Com `base64: true` no webhook, vêm em `message.base64`. Sem isso, use `POST /chat/getBase64FromMediaMessage/{instance}` com `{message, convertToMp4?}`. |

Fontes: `prepareMessage` e o bloco `webhookBase64` em https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/api/integrations/channel/whatsapp/whatsapp.baileys.service.ts ; https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/api/routes/chat.router.ts ; https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/api/dto/chat.dto.ts

**Retentativa.** Até 10 tentativas com backoff. Os status 400, 401, 403, 404 e 422 não são retentados (`.env.example`). **Inferência:** o receptor deve responder rápido e deduplicar por `key.id`.

## 4. Envio

Todos usam o header `apikey`. Fontes: rotas em https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/api/routes/sendMessage.router.ts ; DTOs em https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/api/dto/sendMessage.dto.ts ; validação em https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/validate/message.schema.ts

| Endpoint | Corpo (código 2.3.8) | Doc oficial |
|---|---|---|
| `POST /message/sendText/{instance}` | `{"number": "55DDNNNNNNNNN", "text": "..."}`, obrigatórios `number` e `text`. Opcionais: `delay`, `quoted`, `linkPreview`, `mentioned`. | **Diverge:** a OpenAPI exige `textMessage.text` (https://docs.evolutionfoundation.com.br/evolution-api/send-text-message). Siga o código. |
| `POST /message/sendMedia/{instance}` | `{"number", "mediatype": "image\|video\|audio\|document", "media": "<url ou base64>", "mimetype?", "caption?", "fileName?"}`, obrigatórios `number` e `mediatype`. Também aceita arquivo multipart (`file`). | A doc mostra só multipart (https://docs.evolutionfoundation.com.br/evolution-api/send-media-message). |
| `POST /message/sendWhatsAppAudio/{instance}` | `{"number", "audio": "<url ou base64>"}`, obrigatório `number`. Também aceita arquivo multipart. Envia como áudio gravado (PTT): **inferência** pelo nome, não verificado. | **Não localizado** no índice da doc. Existe só no código. |

## 5. Integração com o n8n (2.x)

São três caminhos. Nenhum foi testado nesta sessão.

1. **Nós nativos (Webhook + HTTP Request).**
   - A Evolution posta `MESSAGES_UPSERT` na URL de produção de um nó Webhook. O n8n registra essa URL quando o workflow é publicado, e o nó aceita Basic, Header ou JWT auth.
   - O workflow chama o FastAPI e depois `sendText` via HTTP Request.
   - Não depende de pacote de terceiros.
   - Fonte: https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/
2. **Nó da comunidade `n8n-nodes-evolution-api`.**
   - A doc da Evolution o chama de "node comunitário oficial" e manda instalar em *Settings > Community Nodes*. Fonte: https://docs.evolutionfoundation.com.br/evolution-api/integrations/n8n-community-node
   - No npm, a última versão é `1.0.4`, de 2025-03-20, repositório `oriondesign2015/n8n-nodes-evolution-api`. Traz **um nó de ação e uma credencial, sem trigger**. Fonte: https://registry.npmjs.org/n8n-nodes-evolution-api
   - No n8n, só Owner ou Admin instala nós da comunidade, aceitando o aviso de "unverified code". Fonte: https://docs.n8n.io/integrations/community-nodes/installation/gui-install/
   - **Compatibilidade com n8n 2.x: não confirmada.** A página de breaking changes do 2.0 não menciona nós da comunidade. Fonte: https://docs.n8n.io/2-0-breaking-changes/ (servida em `docs.n8n.io/changelog/v20-breaking-changes`)
3. **Integração n8n nativa da Evolution (`N8N_ENABLED=true`, rotas `/n8n/create|settings/...`) [código].**
   - A Evolution faz POST em `webhookUrl` com `{chatInput, sessionId, remoteJid, pushName, keyId, fromMe, instanceName, serverUrl, apiKey}`.
   - Aceita Basic auth opcional.
   - Envia ao usuário o campo `output` (ou `answer`) da resposta.
   - Fonte: https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/api/integrations/chatbot/n8n/services/n8n.service.ts

**Para n8n 2.x, o caminho confirmado é o 1.** O 2 depende de um pacote sem compatibilidade confirmada e sem trigger, então a recepção continua sendo pelo nó Webhook.

## 6. FastAPI direto, sem n8n

São duas formas. Nas duas, nada do n8n entra no caminho.

- **Webhook genérico.** A Evolution posta `MESSAGES_UPSERT` numa rota do FastAPI, por exemplo `http://backend:8000/canais/whatsapp`, dentro da rede Docker. A rota:
  - filtra `key.fromMe == false`;
  - extrai `message.conversation`;
  - chama o mesmo agente do site, com `remoteJid` como id de sessão;
  - responde com `POST /message/sendText/{instance}`.

  O FastAPI passa a cuidar de deduplicação, mídia e erros. Fontes: seções 3 e 4.
- **Evolution Bot** (`POST /evolutionBot/create/{instance}`). Integração "universal". A Evolution chama `apiUrl`, e a API devolve `{"message": "..."}`, que a própria Evolution envia ao usuário.
  - Opções: `triggerType: all|keyword`, `keywordFinish`, `expire`, `debounceTime` e `delayMessage`. Fonte: https://docs.evolutionfoundation.com.br/evolution-api/integrations/evolution-bot
  - O POST leva `query` (texto), `user` (remoteJid), `conversation_id` e `inputs{sessionId, remoteJid, ..., apiKey}`. Com `apiKey` configurada, vai também `Authorization: Bearer <apiKey>`. Fonte: https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/api/integrations/chatbot/evolutionBot/services/evolutionBot.service.ts
  - Sem código de envio no FastAPI: só uma rota que devolve JSON.

**Exposição pública: inferência.** A Evolution conecta ao WhatsApp como cliente da API do WhatsApp Web (Baileys) e aceita webhook HTTP. Por isso não há etapa de túnel (ngrok, Cloudflare) nem HTTPS público: tudo fica na rede Docker local. A doc Docker standalone não traz nenhum passo de exposição. Fontes: https://github.com/WhiskeySockets/Baileys (README) ; seção 3.

## 7. Riscos práticos para a demo

| Risco | O que as fontes dizem | Fonte |
|---|---|---|
| Violação dos Termos | Proíbem acessar ou usar os Serviços "through automated or other means" de forma não autorizada, criar contas "through unauthorized or automated means" e fazer engenharia reversa. Em *Legal And Acceptable Use*, citam "bulk messaging, auto-messaging, auto-dialing". | https://www.whatsapp.com/legal/terms-of-service (seções *Acceptable Use Of Our Services* > *Harm To WhatsApp Or Our Users* e *Legal And Acceptable Use*; vigência 4 jan. 2021; WhatsApp LLC fora da Região Europeia) |
| Banimento | A FAQ diz que usar apps não oficiais, ou ligar a conta a eles, viola os Termos, e que a conta "pode ser banida temporária ou permanentemente", ou ser impedida de conectar dispositivos. Banimento temporário indica app não oficial ou coleta automatizada de dados. Insistir pode levar a banimento permanente. | https://faq.whatsapp.com/1217634902127718/?locale=pt_BR ; https://faq.whatsapp.com/1848531392146538 |
| Chip descartável | Nenhuma fonte oficial trata disso: **não localizado**. Os Termos dizem que, com a conta desativada, o usuário concorda em "not to create another account without our permission". **Inferência:** um chip só para a demo isola o risco do número pessoal, mas trocar de número depois de um banimento contraria essa cláusula. | https://www.whatsapp.com/legal/terms-of-service |
| Posição da biblioteca | O Baileys "is not affiliated, associated, authorized, endorsed by" o WhatsApp e desencoraja "bulk or automated messaging usage". | https://github.com/WhiskeySockets/Baileys (README, seção *Disclaimer*) |
| Recomendações anti-banimento da Evolution | **Não localizado.** O índice da doc não tem página sobre banimento, aquecimento de número ou limites. O README só diz que a conexão Baileys "may have limitations compared to official APIs". | https://docs.evolutionfoundation.com.br/llms.txt ; https://github.com/evolution-foundation/evolution-api |
| Limites de taxa | **Não localizado.** Nem a Evolution nem o WhatsApp publicam limite numérico para contas não oficiais. O único controle visto é o `delay` opcional nos envios. | DTO em https://github.com/evolution-foundation/evolution-api/blob/2.3.8/src/api/dto/sendMessage.dto.ts |
| Vazamento de token | Com `AUTHENTICATION_EXPOSE_IN_FETCH_INSTANCES=true` (padrão do `.env.example`), o token da instância vai no campo `apikey` de cada webhook. O Evolution Bot e a integração n8n também o enviam. Não logue o payload bruto. | seções 3 e 6 |
| Integridade do webhook | Não há assinatura HMAC, só os headers configurados. | seção 3 |

## Tabela comparativa

| Opção | Custo | Pré-requisitos | Tempo de setup estimado (inferência) | Risco | Fonte |
|---|---|---|---|---|---|
| **Evolution API → FastAPI direto** | Software Apache 2.0 com condições de marca; sem cobrança por mensagem na conexão Baileys. Custo: um chip de celular. | Docker com Postgres e Redis; um número de WhatsApp com celular para ler o QR; rota no FastAPI. | 2 a 4 h | Alto para o número (Termos e FAQ); baixo para os dados (local). Doc e código divergem nos payloads. | Seções 1 a 7 |
| **Evolution API → n8n (Webhook + HTTP Request) → FastAPI** | Igual à anterior. | Os mesmos, mais o workflow no n8n 2.x. | 3 a 5 h | Igual, com um salto a mais para depurar. O nó da comunidade não tem compatibilidade 2.x confirmada. | Seção 5 |
| Cloud API da Meta (uma linha) | Cobrança por mensagem entregue. 1.000 mensagens de serviço grátis por mês por número. Desde 1º out. 2026, as mensagens de serviço acima da faixa grátis são cobradas. Utility/authentication no Brasil: 0,68 ¢ por mensagem (citado na página). | Conta de desenvolvedor, app com o caso de uso WhatsApp, Business portfolio, token de system user; webhook HTTPS com certificado válido (autoassinado não é aceito). | Não estimado: escopo reduzido. | Baixo nos Termos. Limite de destinatários do número de teste: **não confirmado** em página aberta. | https://developers.facebook.com/docs/whatsapp/pricing ; https://developers.facebook.com/docs/whatsapp/cloud-api/get-started ; https://developers.facebook.com/docs/graph-api/webhooks/getting-started |
| Telegram (uma linha) | Não pesquisado (escopo reduzido). | Não pesquisado. | Não estimado. | Não pesquisado. | — |

## Arquitetura recomendada para o protótipo

**Recomendação: Evolution API v2.3.8 ligada direto ao FastAPI, sem passar pelo n8n.** Dentro disso, comece pelo **webhook genérico** `MESSAGES_UPSERT` → rota do FastAPI → `sendText`.

```
celular (WhatsApp) ⇄ Evolution API (Baileys) ── POST MESSAGES_UPSERT (http, rede Docker) ──▶ FastAPI /canais/whatsapp
                                  ▲                                                            │ mesmo agente do site
                                  └──────────── POST /message/sendText/{instance} ◀────────────┘
```

Por que direto ao FastAPI:
1. **O agente já mora no FastAPI.** No n8n, o fluxo só repassaria o texto ao FastAPI e a resposta à Evolution: um salto a mais, sem lógica nova. Os dois contratos que o FastAPI precisa cumprir são pequenos e estão confirmados no código: o envelope do webhook e o `sendText` (seções 3 e 4).
2. **O n8n 2.x não tem nó pronto confirmado.** O nó da comunidade é de 2025-03-20, não tem trigger e não tem compatibilidade 2.x confirmada. Pelo n8n, o caminho seguro seria Webhook + HTTP Request genéricos, ou seja, a mesma integração HTTP do FastAPI, só que desenhada em nós (seção 5).
3. **Tudo local.** O webhook aceita `http://` e roda dentro da rede Docker. Não há túnel, domínio nem certificado: menos coisas quebrando no dia da demo (seções 3 e 6).
4. **Atalho, se o tempo apertar.** O Evolution Bot dispensa o código de envio: a rota só devolve `{"message": ...}`. Em troca, a sessão, os gatilhos e a expiração ficam com a Evolution, e a mídia não foi verificada nesse fluxo (seção 6).

Se mostrar o n8n for parte do objetivo do curso, decida você: a fonte não diz. O caminho é Evolution → nó Webhook (produção, Header auth) → HTTP Request ao FastAPI → HTTP Request ao `sendText`, sem o nó da comunidade.

Cuidados derivados das fontes:
- **Compose:**
  - fixe a imagem em `evoapicloud/evolution-api:v2.3.8`;
  - mantenha `DEL_INSTANCE=false` e `DATABASE_SAVE_DATA_INSTANCE=true`;
  - preserve os volumes do Postgres e de `/evolution/instances` para não refazer o QR;
  - tire a rede externa `dokploy-network`;
  - remapeie ou remova o `frontend` na porta 3000.

  (Seções 1 e 2.)
- **Segurança:**
  - `AUTHENTICATION_EXPOSE_IN_FETCH_INSTANCES=false`, ou descarte o campo `apikey` antes de logar;
  - um header secreto em `webhook.headers`, conferido pelo FastAPI.

  (Seção 3.)
- **Robustez:**
  - responda 200 logo e processe em segundo plano;
  - deduplique por `key.id`;
  - ignore `fromMe`.

  (Retentativas da seção 3.)
- **Número:** use um número separado do pessoal, aceitando que pode ser banido. Limite a demo a poucos contatos que mandam mensagem primeiro, sem disparo em massa. Os Termos e o Baileys citam "bulk messaging" como prática vedada ou desencorajada (seção 7).

## Lacunas

- **Escopo cortado no meio da pesquisa:**
  - Cloud API: número de teste e limite de destinatários (só visto em snippet de busca, não em página aberta), templates e janela de 24h além do que está na página de preço;
  - túneis (ngrok, Cloudflare, túnel do n8n);
  - Telegram;
  - WhatsApp Business Messaging Policy, LGPD, opt-in, identificação do bot e passagem para humano.

  Nada disso foi pesquisado ou concluído.
- **Doc da Evolution × código 2.3.8:**
  - imagem `v2.1.1`;
  - corpo do `sendText` (`textMessage.text` × `text`);
  - endpoint e corpo do webhook;
  - `sendMedia` só multipart;
  - `sendWhatsAppAudio` ausente da doc.

  Este documento segue o código. Nada foi executado: valide com um `curl` contra o container antes da demo.
- **Formato de `remoteJid` e `number`:** a OpenAPI dá o exemplo `5511999999999`. O sufixo do JID (`@s.whatsapp.net` ou outro) e o tratamento do nono dígito brasileiro não foram verificados.
- **Transcrição de áudio:** a integração n8n nativa usa o serviço OpenAI da Evolution para transcrever. Não verifiquei se o Evolution Bot faz o mesmo, nem o que exige.
- **Banimento e limites:** nenhuma página oficial (Meta ou Evolution) dá limite numérico ou probabilidade de banimento para conexões via WhatsApp Web automatizado.
- **Licença:** o README fala em "Apache License 2.0, with additional brand-protection conditions" e em um requisito de "Usage Notification". Não li o `LICENSE` nem o `NOTICE` para saber se isso afeta um uso em curso.
- **Telemetria:** o índice da doc tem uma página "Telemetria de Licenciamento". Não a li.

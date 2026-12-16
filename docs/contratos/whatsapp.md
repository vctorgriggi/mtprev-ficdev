# Contrato: canal WhatsApp (issue #23)

Para quem mexe no worker, no compose ou na revisão. Guia de uso em
`backend/src/plataforma/canais/whatsapp/README.md`.

## Webhook

`POST /canais/whatsapp`, chamado só pela Evolution, dentro da rede do Docker. Fora do
`openapi.json`: o front não o usa.

| Situação | Resposta |
| --- | --- |
| Canal desligado (falta `EVOLUTION_URL`, `EVOLUTION_CHAVE` ou `WHATSAPP_SEGREDO`) | 404 |
| Header `x-mtprev-segredo` ausente ou errado | 401 (a Evolution não repete) |
| Corpo que não é JSON | 400 |
| Outro evento, mensagem do próprio número, grupo ou status | 200 `{"desfecho": "ignorada"}` |
| Mesmo `key.id` de novo (retentativa da Evolution) | 200 `{"desfecho": "repetida"}` |
| Mensagem para atender | 200 `{"desfecho": "na_fila"}`, job `atender_whatsapp` |

A Evolution é configurada pelo comando `conectar` com `events: [MESSAGES_UPSERT]`,
`base64: false` e o header secreto.

## Jobs do worker

| Job | Quando | Idempotência |
| --- | --- | --- |
| `atender_whatsapp(mensagem_id)` | Cada mensagem aceita pelo webhook, que a guarda no Redis: o arq escreve os argumentos do job no log, e a mensagem traz o número | id do job `whatsapp:{key.id}`; a mensagem é lida uma vez |
| `avisar_abertura_whatsapp(protocolo)` | Pedido do site com celular informado, se o canal está ligado e há cota | o número e o código saem do Redis no envio; sem eles, o job não manda nada |
| `avisar_whatsapp(protocolo, rodada)` | Depois de `entregar_resposta` ou do pedido de complementação | id do job `aviso:{protocolo}:{rodada}` e chave de auditoria `whatsapp.aviso:{protocolo}:{rodada}` |

O aviso roda num job próprio: o WhatsApp fora do ar não desfaz nem repete a entrega.

## Áudio

| Quando | O que acontece |
| --- | --- |
| Há pedido conferido esperando complementação | O áudio é um arquivo da resposta, guardado até o PRONTO |
| Em qualquer outro caso | É uma pergunta falada: vira texto, o canal repete o que entendeu e responde |
| Mais de 2 minutos, sem fala ou quebrado | Uma frase diz o motivo e pede outro |

O áudio da pergunta falada não é guardado pela API; vai inteiro à transcrição da OpenAI, sem máscara.

## Auditoria (RF12)

| Etapa | Ator | Quando |
| --- | --- | --- |
| `whatsapp.complementar` | solicitante | A complementação enviada pelo PRONTO |
| `whatsapp.abertura` | sistema | O link do pedido enviado ao celular informado |
| `whatsapp.avisar` | sistema | O aviso de resposta ou de complementação enviado |

As conversas de orientação não entram na auditoria, como no chatbot do site.

## O que o canal guarda (Redis, sempre com prazo)

| Chave | Conteúdo | Prazo |
| --- | --- | --- |
| `whatsapp:{hash}:historico` | Últimos 6 turnos da conversa | 30 min |
| `whatsapp:{hash}:protocolo` | Protocolo conferido com código | 30 min |
| `whatsapp:{hash}:anexos` | Arquivos esperando o PRONTO (já gravados por sha256) | 30 min |
| `whatsapp:aviso:{protocolo}` | O número a avisar | 30 dias |
| `whatsapp:{hash}:avisos` | Protocolos com aviso deste número, para o SAIR | 30 dias |
| `whatsapp:abertura:{protocolo}` | O celular informado no site e o código, até o envio | 1 h, ou até enviar |
| `whatsapp:{hash}:recusou` | Este número escreveu SAIR | 30 dias, ou até consultar um pedido |
| `whatsapp:visto:{key.id}` | Mensagem já recebida | 1 dia |
| `whatsapp:mensagem:{key.id}` | A mensagem até o worker atendê-la | 1 dia, ou até ser lida |

`{hash}` é o sha256 do número, cortado em 24 caracteres.

## Variáveis

| Variável | Padrão | Para quê |
| --- | --- | --- |
| `EVOLUTION_URL` | — | Endereço da Evolution na rede do Docker (`http://evolution:8080`) |
| `EVOLUTION_CHAVE` | — | Chave global da Evolution (header `apikey`) |
| `WHATSAPP_SEGREDO` | — | Header que a Evolution manda e a rota confere |
| `EVOLUTION_BANCO_SENHA` | — | Senha do banco próprio da Evolution, no compose |
| `EVOLUTION_INSTANCIA` | `mtprev` | Nome da instância |
| `WHATSAPP_URL_WEBHOOK` | `http://api:8000/canais/whatsapp` | Para onde a Evolution manda |
| `WHATSAPP_URL_ENVIO` | — | Webhook do n8n que envia o texto; vazio, vai direto à Evolution (`infra/n8n/README.md`) |
| `WHATSAPP_URL_SITE` | `http://localhost:3000` | Base dos links nas mensagens |
| `WHATSAPP_ABERTURAS_POR_NUMERO` | `10` por hora | Links de pedido para o mesmo celular |
| `WHATSAPP_ABERTURAS_POR_DIA` | `150` | Links de pedido no dia, somando todos |

## Produção

O `compose.producao.yaml` sobe `evolution` e `evolution-postgres` sem porta publicada e já define
`EVOLUTION_URL` e `WHATSAPP_URL_SITE` (`https://${DOMINIO}`); o `.env` do servidor leva
`EVOLUTION_CHAVE`, `WHATSAPP_SEGREDO` e `EVOLUTION_BANCO_SENHA`. O webhook não passa pelo Caddy:
a Evolution chama a API pela rede interna. Passo a passo em `docs/deploy.md`.

# n8n no canal WhatsApp

O n8n fica entre a Evolution e a API, nos dois sentidos, e só entrega. Conferir protocolo e código,
limitar, responder, atender o SAIR e aprovar continuam no nosso código, onde há testes.

```
celular ⇄ Evolution ──▶ n8n (mensagem recebida) ──▶ API ──▶ fila ──▶ worker
              ▲                                                        │
              └──────────── n8n (mensagem enviada) ◀───────────────────┘
```

Roda num projeto Docker próprio (`mtprev-n8n`), com volume próprio. A rede `mtprev-ponte` o liga à
API, ao worker e à Evolution; o banco e o Redis ficam fora do alcance dele. A tela só abre na
máquina onde ele roda.

## Ligar

1. No `.env`, preencha `WHATSAPP_SEGREDO` e `EVOLUTION_CHAVE` (longos e aleatórios) e descomente
   `WHATSAPP_URL_WEBHOOK` e `WHATSAPP_URL_ENVIO`.
2. Suba o compose principal, que cria a rede, e depois o n8n:

   ```bash
   docker compose --profile whatsapp up -d --wait
   docker compose -f compose.n8n.yaml up -d --wait
   docker compose -f compose.n8n.yaml exec n8n sh /mtprev/carregar.sh
   ```

3. Aponte a Evolution para o n8n: `docker compose exec api python -m plataforma.canais.whatsapp conectar`.
4. Para ver os fluxos, abra http://localhost:5678. Na primeira vez ele pede uma conta de
   administrador, que fica só neste n8n. Os fluxos funcionam antes disso.

## No servidor

O `infra/implantar.sh` sobe o n8n e recarrega os fluxos quando o `.env` de lá tem
`WHATSAPP_URL_ENVIO`. Para ligar, desligar ou apontar a Evolution, os passos são os mesmos, com
`-f compose.producao.yaml` no compose principal e sem o `--profile`.

A tela não passa pelo Caddy. Abra um túnel e use http://localhost:5679, porque a 5678 é do n8n
local:

```bash
ssh -N -L 5679:127.0.0.1:5678 root@mtprev.ficdev.tech
```

## Voltar à ligação direta

Comente as duas variáveis no `.env`, recrie com `docker compose up -d --no-deps api worker` e rode
`conectar` de novo: é ele que aponta a Evolution de volta para a API.

## O que saber

- **O repositório manda nos fluxos.** `carregar.sh` sobrescreve o que foi editado na tela. Para
  guardar uma mudança, exporte o fluxo (`n8n export:workflow --id=mtprevEntrada`) para `fluxos/`.
- **n8n fora do ar:** o que sai vai direto à Evolution, sozinho. O que chega depende de a Evolution
  repetir o webhook; se a queda durar, volte à ligação direta.
- **A execução guarda a mensagem, o número e o segredo do canal** (é um cabeçalho do que chega),
  por um dia. O segredo só vale dentro da rede do Docker; ao projetar a tela, não abra os
  cabeçalhos do primeiro nó.
- **Assistente de IA do n8n:** fica de fora; ele pede um contêiner privilegiado.

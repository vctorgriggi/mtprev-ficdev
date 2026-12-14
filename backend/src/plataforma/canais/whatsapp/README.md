# Canal WhatsApp (issue #23, trilha C)

O mesmo atendimento do site, pelo WhatsApp, com a Evolution API. Contrato em
[docs/contratos/whatsapp.md](../../../../../docs/contratos/whatsapp.md).

```
celular ⇄ Evolution API ── webhook (rede do Docker) ──▶ API POST /canais/whatsapp ──▶ fila
              ▲                                                                       │
              └──────────────── sendText ◀──────── worker: atender_whatsapp ◀─────────┘
```

O webhook só confere o segredo, descarta o que não é para atender e enfileira: o modelo leva
segundos, e a Evolution reenviaria a mensagem se a resposta demorasse. Quem responde é o worker.

## O que o canal faz

| A pessoa manda | O canal faz |
| --- | --- |
| Oi, bom dia, menu, ajuda (primeira mensagem) | Apresenta o que sabe fazer, sem chamar o modelo |
| Uma pergunta | O mesmo `agente.orientar.responder` do site: máscara, barreira, fontes como links |
| Protocolo e código (`MTP-2026-000123 ABCD-EF23`) | A mesma conferência do site, com a mesma trava de tentativas; mostra a etapa e passa a avisar |
| Áudio ou documento, depois de conferir o protocolo | Valida como no site e guarda; nada sai antes do PRONTO |
| PRONTO | Envia os arquivos pela mesma complementação do site; o pedido volta ao agente |
| SAIR | Apaga a conversa, o protocolo conferido e os avisos deste número |

Quando o analista aprova e o worker entrega a resposta (`worker.entregar_resposta`), quem consultou
o pedido pelo WhatsApp recebe o aviso: só o aviso, com o link do site. A resposta se lê lá, com
protocolo e código.

O canal não procura pedido pelo número de telefone, não registra pedido novo (manda para o site) e
não aceita imagem.

## Dados pessoais

- O número entra nas chaves do Redis e na cota só como hash. O valor guarda o número apenas no
  pedido de aviso, porque é para ele que a mensagem vai, e some em 30 dias ou no SAIR.
- O log guarda só o desfecho (`whatsapp: respondida`), nunca o número nem o texto.
- A pergunta vai ao modelo com a mesma máscara do site: CPF, e-mail e telefone viram marcadores.
- A conversa vale por 30 minutos (`WHATSAPP_MEMORIA_S`).

## Testar sem celular: o simulador

Monta o mesmo webhook que a Evolution mandaria, atende como o worker e imprime a resposta em vez
de enviar. A conversa fica no Redis como a de verdade; a pergunta ao chatbot chama a OpenAI.

```bash
docker compose exec api python -m plataforma.canais.whatsapp simular "Oi"
docker compose exec api python -m plataforma.canais.whatsapp simular "Quais documentos preciso para a pensão?"
docker compose exec api python -m plataforma.canais.whatsapp simular "MTP-2026-000001 CCZZ-H954"
docker compose exec api python -m plataforma.canais.whatsapp simular "" --arquivo /tmp/audio.ogg
docker compose exec api python -m plataforma.canais.whatsapp simular "PRONTO"
```

O simulador usa um número fictício e não precisa da Evolution nem das variáveis do canal.

## Ligar de verdade (demonstração)

Precisa de um número **separado do pessoal** e de um celular para ler o QR code. Automatizar uma
conta comum fere os Termos do WhatsApp, e o número pode ser banido
([pesquisa](../../../../../docs/pesquisa/canal-whatsapp.md) §7): poucas conversas, sempre a
pessoa mandando primeiro, nada de disparo em massa.

1. No `.env`, descomente e preencha `EVOLUTION_URL`, `EVOLUTION_CHAVE`, `WHATSAPP_SEGREDO` e
   `EVOLUTION_BANCO_SENHA` (valores longos e aleatórios).
2. `docker compose --profile whatsapp up -d` e `docker compose up -d api worker` (para lerem o
   `.env` novo).
3. `docker compose exec api python -m plataforma.canais.whatsapp conectar`: cria a instância,
   aponta o webhook para a API e grava o QR code em `/var/lib/mtprev/arquivos/whatsapp-qr.png`.
4. `docker compose cp api:/var/lib/mtprev/arquivos/whatsapp-qr.png .`, abra a imagem e leia com o
   WhatsApp do número do bot (Aparelhos conectados). O QR vale uns 30 segundos; se expirar, rode o
   passo 3 de novo.
5. `docker compose exec api python -m plataforma.canais.whatsapp estado` deve dizer `open`.

A sessão fica no banco da Evolution: reiniciar os contêineres não pede QR novo; apagar os volumes
(`down -v`) pede.

## Limitações conhecidas

- **Evolution de verdade só à mão.** Os formatos seguem o código da versão 2.3.8, que diverge da
  documentação; os testes e o simulador usam uma Evolution falsa, e o número real foi testado à
  mão. Trocar a versão da Evolution pede conferir de novo o `remoteJid` (`@s.whatsapp.net` ou
  `@lid`) e o download de mídia.
- **Mensagens em paralelo.** Duas mensagens seguidas do mesmo número podem ser atendidas ao mesmo
  tempo pelo worker; o histórico pode perder um turno.
- **O Redis do compose de desenvolvimento não tem volume:** reiniciá-lo apaga conversas e avisos
  pendentes.
- **Produção:** a Evolution sobe no `compose.producao.yaml`, sem porta publicada; ligar o número
  no servidor está em `docs/deploy.md`. Um número só pode estar ligado a uma Evolution: com a do
  servidor conectada, a local fica desligada, ou as duas respondem.
- **Links das mensagens:** apontam para o site, que no servidor pede a senha do Caddy antes.

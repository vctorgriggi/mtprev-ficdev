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

O n8n pode ficar no meio das duas pontas, ligado por variável: `infra/n8n/README.md`.

## O que o canal faz

| A pessoa manda | O canal faz |
| --- | --- |
| Oi, bom dia, menu, ajuda (primeira mensagem) | Apresenta o que sabe fazer, sem chamar o modelo |
| Uma pergunta | O mesmo `agente.orientar.responder` do site: máscara, barreira, fontes como links |
| Quer fazer um pedido | Explica quem pode, o que separar e o prazo, e manda o link do formulário já no serviço |
| Um áudio | Transcreve, repete o que entendeu e trata como mensagem escrita |
| Protocolo e código (`MTP-2026-000123 ABCD-EF23`) | A mesma conferência do site, com a mesma trava de tentativas; mostra a etapa e passa a avisar |
| Documento, ou áudio com um pedido conferido que espera complementação | Valida como no site e guarda; nada sai antes do PRONTO |
| PRONTO | Envia os arquivos pela mesma complementação do site; o pedido volta ao agente |
| SAIR | Apaga a conversa, o protocolo conferido e os avisos deste número |

Quem informa o celular no pedido do site recebe uma mensagem com o link dele: no pedido do portal,
o link abre direto (protocolo e código depois do `#`, que não chega ao servidor); no da Área do
segurado, pede o login. Desde aí, ou desde que consulte o pedido pelo WhatsApp, a pessoa é avisada
quando o MTPrev pede complementação e quando a resposta sai. Só o aviso, com o link do site: o
conteúdo se lê lá.

O número informado não é conferido. Por isso a mensagem diz que é um teste e como parar, quem
escreveu SAIR não recebe mais nada até consultar um pedido por conta própria, e há limite por
número e por dia (`WHATSAPP_ABERTURAS_*`).

O canal não procura pedido pelo número de telefone, não registra pedido novo (manda para o site) e
não aceita imagem.

## Dados pessoais

- O número entra nas chaves do Redis e na cota só como hash. O valor guarda o número apenas no
  pedido de aviso, porque é para ele que a mensagem vai, e some em 30 dias ou no SAIR. O número
  informado no site espera o envio por até uma hora, com o código, e some quando a mensagem sai.
- O log guarda só o desfecho (`whatsapp: respondida`), nunca o número nem o texto.
- A pergunta vai ao modelo com a mesma máscara do site: CPF, e-mail e telefone viram marcadores.
- O áudio de uma pergunta não é guardado, mas vai inteiro à transcrição da OpenAI: o que a pessoa
  falar, dado pessoal inclusive, só é mascarado depois, no texto.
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
([pesquisa](../../../../../docs/pesquisa/canal-whatsapp.md) §7): poucas conversas, nada de disparo
em massa. A única mensagem que sai sem a pessoa ter escrito antes é a do link, para o número que
ela informou no pedido; é a que mais arrisca a conta, e o limite do dia existe por isso.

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
- **A Evolution guarda o que passa por ela:** as mensagens e os números ficam no banco dela, fora
  dos prazos acima e do SAIR. Desligar `DATABASE_SAVE_DATA_*` tira dela a mensagem que o WhatsApp
  pede para reenviar; depois da demonstração, apague o volume `evolution_pgdata`.
- **Mensagens em paralelo.** Duas mensagens seguidas do mesmo número podem ser atendidas ao mesmo
  tempo pelo worker; o histórico pode perder um turno.
- **O Redis do compose de desenvolvimento não tem volume:** reiniciá-lo apaga conversas e avisos
  pendentes.
- **Produção:** a Evolution sobe no `compose.producao.yaml`, sem porta publicada; ligar o número
  no servidor está em `docs/deploy.md`. Um número só pode estar ligado a uma Evolution: com a do
  servidor conectada, a local fica desligada, ou as duas respondem.
- **Links das mensagens:** apontam para o site, que abre sem senha; a área do segurado pede login.

# Servidor de demonstração

O protótipo roda numa VPS Debian com `compose.producao.yaml`. Na frente de tudo fica o Caddy, que
cuida de duas coisas:

- emite o certificado HTTPS;
- põe no `X-Forwarded-For` o endereço real de quem acessa.

O site está aberto, sem senha na frente, para a feira: quem escaneia o QR code chega direto. O painel
e a área do segurado continuam com login próprio. O site imita o atendimento do MTPrev, então cada
página leva o aviso de protótipo e o `noindex`. Para fechar de novo com uma senha única, devolva o
bloco `basic_auth` comentado em `infra/caddy/Caddyfile` e implante.

Endereço: https://mtprev.ficdev.tech (registro A para o IP da VPS).

## O que difere do ambiente de desenvolvimento

- **Imagens:** o front roda o build de produção (`target: producao`, `output: 'standalone'`), e a
  API roda sem `--reload`. Nenhuma pasta de código é montada.
- **Portas:** só o Caddy publica porta (80 e 443). O Docker abre porta publicada por cima do ufw,
  então banco, Redis, API e worker ficam na rede interna.
- **Volumes:** os do servidor são outros (projeto `mtprev-producao`). Acervo, usuários e pedidos
  de lá não vêm do seu Mac.

## Primeira vez

1. **Docker, pelo repositório oficial**, como manda a documentação do Docker para Debian:

   ```bash
   apt update && apt install -y ca-certificates curl rsync
   install -m 0755 -d /etc/apt/keyrings
   curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
   chmod a+r /etc/apt/keyrings/docker.asc
   tee /etc/apt/sources.list.d/docker.sources <<EOF
   Types: deb
   URIs: https://download.docker.com/linux/debian
   Suites: $(. /etc/os-release && echo "$VERSION_CODENAME")
   Components: stable
   Architectures: $(dpkg --print-architecture)
   Signed-By: /etc/apt/keyrings/docker.asc
   EOF
   apt update && apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
   ```

   (fonte: docs oficiais Docker Engine, Debian 12 e 13, dez/2026)

2. **O código**, a partir do seu Mac: `infra/implantar.sh root@mtprev.ficdev.tech`. A primeira
   subida falha por falta do `.env`; é o passo seguinte.

3. **O `.env` em `/opt/mtprev`**:
   - comece pelo `.env.example`, com senhas novas para o banco e para a `SENHA_DEMO`;
   - preencha `DOMINIO`; `ACESSO_USUARIO` e `ACESSO_SENHA_HASH` (entre aspas simples) só valem
     com o `basic_auth` ligado no `Caddyfile`;
   - o hash sai de `docker compose -f compose.producao.yaml run --rm caddy caddy hash-password`,
     que pede a senha sem ecoá-la;
   - a `OPENAI_API_KEY` quem cola é o dono da chave.

   Antes de colar a chave, defina um teto de gasto no painel da OpenAI: o teto do servidor é por
   endereço e por dia, não por conta.

4. **Subir e carregar os dados:**

   ```bash
   cd /opt/mtprev && docker compose -f compose.producao.yaml up -d --build --wait
   docker compose -f compose.producao.yaml exec api python -m plataforma.usuarios_demo
   docker compose -f compose.producao.yaml exec api python -m plataforma.segurados_demo
   docker compose -f compose.producao.yaml exec api python -m plataforma.pedidos_demo
   docker compose -f compose.producao.yaml exec api python -m plataforma.acervo coletar
   docker compose -f compose.producao.yaml exec api python -m plataforma.acervo indexar
   docker compose -f compose.producao.yaml exec api python -m plataforma.fila_demo
   docker compose -f compose.producao.yaml exec api python -m plataforma.relatorios_demo
   docker compose -f compose.producao.yaml exec api python -m plataforma.camadas coletar rpps_segurados
   docker compose -f compose.producao.yaml exec api python -m plataforma.camadas refinar rpps_segurados
   ```

   A subida da API grava a massa sintética (`semear`): os segurados de que a fila precisa e os
   atendimentos e solicitações que o dashboard e os relatórios leem. A indexação gera embeddings
   pagos, e a fila (`fila_demo`) chama o agente em cada um dos 49 pedidos, por isso vem depois
   dela: sem acervo, o agente não tem fonte. Os relatórios (`relatorios_demo`) também são pagos,
   um por relatório. Os documentos que a origem bloqueia entram pelo painel do curador, em
   Acervo → Atualizar → Enviar arquivo baixado.

## Atualizar

Depois que a `develop` entrar na `main` (fluxo no `AGENTS.md`), rode no seu Mac:

```bash
infra/implantar.sh root@mtprev.ficdev.tech
```

O script copia o que está na `main` do GitHub (não a sua cópia local), apaga no servidor o que
saiu do repositório (menos o `.env`) e reconstrói. As migrações rodam quando a API sobe.

Mudou a curadoria do acervo (documento que entra ou sai da busca): reindexe com
`... exec api python -m plataforma.acervo indexar`. O conjunto público real (`rpps_segurados`) só
muda com uma coleta nova, pelos dois comandos de "Primeira vez".

## No dia a dia

- **Ver o que está acontecendo:**

  ```bash
  docker compose -f compose.producao.yaml logs -f --tail 100 api worker
  ```

- **Spark, Hop e Beam:** o `up` não os constrói nem os sobe. Cada comando roda a ferramenta e a
  desliga no fim:

  ```bash
  docker compose -f compose.producao.yaml --profile dados build spark && docker compose -f compose.producao.yaml --profile dados build hop beam
  docker compose -f compose.producao.yaml --profile dados run --rm hop
  docker compose -f compose.producao.yaml --profile dados run --rm beam python agregar.py --executor spark
  ```

  Rode um por vez: o Hop chega a 1,1 GB, e cada um tem teto de 1,3 GB. Aqui o Spark roda num
  processo só; o cluster simulado do `compose.yaml` não cabe na memória. As imagens ocupam uns
  8 GB: construa de novo só quando o código das camadas mudar.

- **Cópia do banco:**

  ```bash
  docker compose -f compose.producao.yaml exec postgres sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' | gzip > mtprev.sql.gz
  ```

- **Trocar a senha de acesso:** gere outro hash, troque no `.env` e recrie o Caddy:

  ```bash
  docker compose -f compose.producao.yaml up -d caddy
  ```

- **Mudou o `infra/caddy/Caddyfile`:** o Caddy não relê o arquivo sozinho:

  ```bash
  docker compose -f compose.producao.yaml restart caddy
  ```

- **WhatsApp:** a Evolution sobe com o resto e exige no `.env` `EVOLUTION_CHAVE`,
  `WHATSAPP_SEGREDO` e `EVOLUTION_BANCO_SENHA`, longos e aleatórios. Para ligar o número do bot:

  ```bash
  docker compose -f compose.producao.yaml exec api python -m plataforma.canais.whatsapp conectar
  docker compose -f compose.producao.yaml cp api:/var/lib/mtprev/arquivos/whatsapp-qr.png .
  ```

  Traga a imagem ao seu computador (`scp`) e leia com o WhatsApp do número do bot, em Aparelhos
  conectados; o QR vale uns 30 s. `... exec api python -m plataforma.canais.whatsapp estado` deve
  dizer `open`. Antes, desligue a Evolution local que usa o mesmo número, ou as duas respondem.

- **n8n:** fica entre a Evolution e a API, num projeto Docker à parte, ligado por duas variáveis do
  `.env`. Ligar, abrir a tela por túnel e voltar atrás: `infra/n8n/README.md`.

- **Sem `OPENAI_API_KEY`:** o site abre, o pedido para em "Em análise" e o chatbot fica fora do ar.

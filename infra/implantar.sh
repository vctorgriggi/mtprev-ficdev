#!/bin/sh
# Leva a main do GitHub ao servidor e sobe a produção. Uso: infra/implantar.sh root@mtprev.ficdev.tech
# O servidor não guarda credencial do GitHub: o código vai daqui, e o .env de lá fica intocado.
set -eu
destino="$1"

git fetch --quiet origin main
copia=$(mktemp -d)
trap 'rm -rf "$copia"' EXIT
git archive origin/main | tar -x -C "$copia"

rsync -az --delete --exclude=.env "$copia"/ "$destino":/opt/mtprev/
ssh "$destino" "cd /opt/mtprev && docker compose -f compose.producao.yaml up -d --build --wait --remove-orphans"
# O n8n é um projeto à parte, e só sobe onde o .env manda o envio por ele (infra/n8n/README.md).
ssh "$destino" 'cd /opt/mtprev && if grep -q "^WHATSAPP_URL_ENVIO=." .env; then
  docker compose -f compose.n8n.yaml up -d --wait &&
  docker compose -f compose.n8n.yaml exec -T n8n sh /mtprev/carregar.sh
fi'

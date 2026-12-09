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

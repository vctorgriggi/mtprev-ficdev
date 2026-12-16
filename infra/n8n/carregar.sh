#!/bin/sh
# Grava as credenciais e os fluxos do repositório no n8n e os publica. Roda dentro do contêiner:
#   docker compose -f compose.n8n.yaml exec n8n sh /mtprev/carregar.sh
# Sobrescreve o que foi editado na tela nestes dois fluxos.
set -eu

credenciais=$(mktemp)
trap 'rm -f "$credenciais"' EXIT
# Pelo Node, para uma aspa no segredo não quebrar o JSON.
node -e '
const credencial = (id, name, cabecalho, value) => ({
  id, name, type: "httpHeaderAuth", data: { name: cabecalho, value },
});
console.log(JSON.stringify([
  credencial("mtprevSegredo", "MTPrev: segredo do canal", "x-mtprev-segredo", process.env.WHATSAPP_SEGREDO),
  credencial("mtprevEvolution", "Evolution: chave", "apikey", process.env.EVOLUTION_CHAVE),
]));' > "$credenciais"

n8n import:credentials --input="$credenciais"
n8n import:workflow --separate --input=/mtprev/fluxos
n8n publish:workflow --id=mtprevEntrada
n8n publish:workflow --id=mtprevSaida

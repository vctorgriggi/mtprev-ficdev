# Atendimento inteligente MTPrev

Projeto final FIC_DEV: plataforma de atendimento ao cidadão do MTPrev com IA. Requisitos em
`docs/requisitos/`, produto e divisão em `docs/planejamento/`, fontes sobre o MTPrev em
`docs/pesquisa/`.

## Subir

Requer Docker (OrbStack no macOS).

```bash
cp .env.example .env   # troque POSTGRES_PASSWORD
docker compose up -d --wait
```

- Site público: http://localhost:3000 · painel interno: http://localhost:3000/painel
- API: http://localhost:8000 (documentação em `/docs`)
- Postgres no host: porta 55432 (troque com `POSTGRES_PORTA_HOST` no `.env`)

A API aplica as migrações ao subir. O worker consome a fila do Redis.

Comandos de verificação e regras do código: [`AGENTS.md`](AGENTS.md).

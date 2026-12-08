# Atendimento inteligente MTPrev

Projeto final FIC_DEV: plataforma de atendimento ao cidadão do MTPrev com IA. Requisitos em
`../desafios/04-final/`; produto e divisão em `../planejamento/`.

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

## Verificar

```bash
docker compose run --rm --no-deps api sh -c "ruff check . && mypy src tests && pytest -q"
```

```bash
docker compose exec web pnpm check   # tipos, lint, testes, formatação e build
```

Os testes do backend usam o banco `mtprev_teste`, criado pelo `infra/postgres/`, e o apagam a cada teste.

## Contratos

- Mudou rota ou esquema da API: `python -m plataforma.api.exportar_openapi` regera
  `backend/openapi.json`. Um teste falha se ele estiver desatualizado. Depois, `pnpm contrato` no
  `frontend/` regera os tipos; o typecheck acusa o que mudou.
- No front, o tipo cru da API só entra em `features/*/api.ts` e `mapper.ts`; o resto usa os tipos de
  domínio da feature. O ESLint impõe, e também que o site público não importe MUI.
- Mudou modelo do banco: `alembic revision --autogenerate`. Um teste falha se modelo e migração
  divergirem.
- Toda mudança de situação de solicitação passa por `aplicacao.solicitacoes.transicionar`, que
  valida contra `nucleo/estados.py`. Só humano com perfil `analista_beneficios` aprova.
- `nucleo/` é regra pura (estados, simulador, checklists): sem banco, rede, arquivo nem LLM.
  Quem lê ou grava fica em `aplicacao/`. `tests/test_fronteiras.py` falha se `nucleo/` importar
  algo fora da lista permitida.

## Limites atuais

- Sem autenticação até o marco 2: qualquer um lista solicitações e lê uma por protocolo, que é
  sequencial. Não exponha a API fora da máquina local.
- Dados pessoais são sempre fictícios; o contrato `Segurado` recusa CPF com dígito válido.

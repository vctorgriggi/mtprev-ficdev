# Atendimento inteligente MTPrev

Projeto final FIC_DEV: plataforma de atendimento ao cidadão do MTPrev com IA. Chegou agora? Leia
[`docs/comece-aqui.md`](docs/comece-aqui.md). Requisitos em
`docs/requisitos/`, produto e divisão em `docs/planejamento/`, fontes sobre o MTPrev em
`docs/pesquisa/`.

## Subir

Requer Docker (OrbStack no macOS).

```bash
cp .env.example .env   # troque POSTGRES_PASSWORD e SENHA_DEMO
docker compose up -d --wait
docker compose exec api python -m plataforma.usuarios_demo   # as contas do painel
docker compose exec api python -m plataforma.segurados_demo  # três segurados para a área
docker compose exec api python -m plataforma.pedidos_demo    # nove pedidos em situações estáveis, sem custo
docker compose exec api python -m plataforma.fila_demo       # 49 pedidos pelo agente de verdade (pago)
docker compose exec api python -m plataforma.relatorios_demo # 16 relatórios gerenciais (pago)
docker compose exec api python -m plataforma.camadas coletar rpps_segurados  # dado público real do dashboard
docker compose exec api python -m plataforma.camadas refinar rpps_segurados
```

- Site público: http://localhost:3000 · painel interno: http://localhost:3000/painel
- API: http://localhost:8000 (documentação em `/docs`)
- Dashboard de indicadores (Streamlit): http://localhost:8501/painel/dashboard, com a sessão do
  painel de `gestor` ou `analista_gestao`; em produção, `/painel/dashboard` no mesmo endereço
- Postgres no host: porta 55432 (troque com `POSTGRES_PORTA_HOST` no `.env`)

Sob demanda, fora da subida normal: `docker compose --profile hop run --rm hop` roda a carga pública
pelo Apache Hop, com o refino no Spark. Esse, o cluster do Spark e o Apache Beam estão no passo 9 de
[`docs/comece-aqui.md`](docs/comece-aqui.md).

A API aplica as migrações ao subir e grava os dados sintéticos de `dados/geradores/` (88.371
segurados fictícios e 24 meses de atendimentos); na primeira vez isso leva uns 20 s. O worker
consome a fila do Redis.

No painel, o usuário é o nome do perfil (`atendente`, `analista_beneficios`, `gestor`…) e a
senha é a `SENHA_DEMO` do `.env`. Para apresentar, `coringa` age como qualquer perfil e abre todas
as áreas (exceção da Regra de ouro, em `AGENTS.md`).
O `admin` cria as demais contas em "Contas do painel"; cada uma entra com uma senha temporária e
cria a própria no primeiro acesso.

Servidor de demonstração: [`docs/deploy.md`](docs/deploy.md). Comandos de verificação e regras do
código: [`AGENTS.md`](AGENTS.md). Arquitetura em
[`docs/arquitetura.md`](docs/arquitetura.md) e o agente, com o quadro PEAS, em
[`docs/agente.md`](docs/agente.md). Exemplos do que a plataforma produz (pedidos, minutas,
decisões, relatório, dashboard e trilha de auditoria), sem subir o ambiente:
[`dados/exemplos/`](dados/exemplos/).

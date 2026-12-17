# MTPrev — atendimento inteligente

Plataforma de atendimento ao segurado do MTPrev com IA: site público, painel interno, API,
worker e agente. Projeto final do FIC_DEV, feito por quatro pessoas em trilhas
(`docs/planejamento/divisao-de-tarefas.md`).

Contrato de como o código é escrito aqui, lido por Claude Code, Codex, Gemini CLI e Antigravity.
Convenção nova decidida pelo grupo entra em uma linha, com o porquê. Até 150 linhas.

## Como rodar

```bash
cp .env.example .env && docker compose up -d --wait   # sobe tudo; a API aplica as migrações
docker compose run --rm --no-deps api sh -c "ruff check . && mypy src tests && pytest -q"
docker compose exec web pnpm check                    # tipos, lint, testes, formatação e build
docker compose run --rm --no-deps dashboard sh -c "ruff check . && mypy . && pytest -q"
```

Mudança está pronta quando a verificação do lado tocado passa. Não rodou: diga que não rodou.
Todo PR para a `develop` e a `main` roda os três blocos no GitHub Actions, sem chave paga. O
vermelho avisa, mas não impede o merge: quem faz o merge confere. O placar do chatbot fica fora.
Servidor de demonstração: `compose.producao.yaml`, passo a passo em `docs/deploy.md`.

## Regra de ouro

**O código decide, o agente só propõe: toda mudança de situação de solicitação passa por
`aplicacao.solicitacoes.transicionar` (ou `registrar_transicao`, dentro de uma transação maior),
e só humano com perfil `analista_beneficios` aprova resposta.** O agente, o LLM e o worker sugerem; nenhum grava situação direto no modelo nem
entrega resposta sem revisão. `nucleo/estados.py` é a tabela de transições e os testes a cobram.
Exceção, para a apresentação: o perfil `coringa` passa em toda checagem de
perfil (`perfil_autoriza`), e o histórico o registra como `coringa`. Só `usuarios_demo` o cria;
o admin não o atribui.

## Estrutura

```
backend/src/plataforma/
  nucleo/          # regra pura; só importa o que tests/test_fronteiras.py permite
  aplicacao/       # quem lê e grava; único caminho para mudar situação
  contratos/       # Pydantic; origem do openapi.json e dos tipos do front
  camadas/         # bronze → silver → gold dos dados do dashboard; da base operacional entra só cópia de leitura dos pedidos, sem dado pessoal
frontend/
  app/(publico)/   # site, Tailwind; nunca importa MUI nem core/painel
  app/(painel)/    # painel interno, MUI
  core/            # infraestrutura do front; nunca importa features/
  features/*/      # só api.ts e mapper.ts veem o formato cru da API
dashboard/         # Streamlit do RF07; cliente da API como o front, nunca importa o backend
dominio/mtprev/    # domínio em arquivo (serviços, acervo, regras de aposentadoria); a API lê daqui, não do banco
docs/              # requisitos, planejamento e pesquisa
```

Dono de cada pasta: `.github/CODEOWNERS`.

## Nunca fazer

- Nunca usar dado pessoal real (CPF, nome, matrícula) em código, teste, seed, prompt ou
  exemplo — a base é de simulação; o contrato `Segurado` recusa CPF com dígito válido.
- Nunca pôr segredo em código, log, commit ou resposta — a chave da OpenAI vive só no `.env`,
  fora do git; o `.env.example` leva só valores de exemplo.
- Nunca editar à mão `backend/openapi.json` nem `frontend/core/api/esquema.d.ts` — são gerados;
  veja "Contratos" abaixo.
- Nunca editar o bloco entre marcadores do `frontend/AGENTS.md` — o `next dev` o reescreve.
- Nunca publicar porta do `web` ou da API sem o Caddy na frente — as cotas do chatbot e do pedido
  contam pelo `X-Forwarded-For`, que só o Caddy reescreve; sem ele, o navegador o forja.
- Nunca indexar extrato do Diário Oficial sem `recorte` em `dominio/mtprev/acervo/curadoria.yaml` —
  a página traz outros atos com nome, CPF e matrícula de pessoas reais.

## Convenções

- Fluxo: a branch de trabalho sai da `develop` e volta a ela por PR pequeno, revisado por alguém
  de outra trilha. A `main` só recebe a `develop`, por PR, quando o grupo fecha uma entrega; o
  servidor de demonstração sai dela (`docs/deploy.md`). É convenção: o GitHub não protege branch
  de repositório privado no plano gratuito.
- Progresso: cada item da divisão de tarefas é uma issue com o rótulo da trilha (`trilha-a` a
  `trilha-d`); o PR que entrega um item leva `Closes #N`, e o merge atualiza o quadro sozinho
  porque a `develop` é a branch padrão (o GitHub só fecha issue pelo merge na padrão).
  Trabalho novo que não cabe numa issue aberta ganha uma antes do PR.
- Contratos: mudou rota ou esquema da API, o mesmo PR roda
  `python -m plataforma.api.exportar_openapi` e `pnpm contrato` (no host ou no `web`, que monta
  só o `openapi.json`). Um teste falha se o `openapi.json` estiver
  desatualizado; o typecheck acusa o que mudou no front.
- Dados do dashboard e do relatório: entram pela `bronze` e são lidos só da `gold`
  (`python -m plataforma.camadas`); conjunto novo segue o roteiro de `camadas/__init__.py`.
- Mudou prompt, barreira ou modelo do chatbot: rode `python -m plataforma.agente.avaliacao` antes
  do PR (custa chamadas pagas; não roda com os testes) e ponha o placar na descrição.
- Banco: mudou modelo, `alembic revision --autogenerate`. Um teste falha se modelo e migração
  divergirem.
- Front e API: só servidores falam com a API — o do Next (`frontend/core/api/cliente.ts`) e o do
  dashboard Streamlit, com o token do cookie do painel; o navegador nunca vê o endereço dela.
- Dashboard (RF07): Streamlit em `/painel/dashboard`, só leitura, lê `/indicadores` da API com o
  token do painel (perfil decidido pela API, não por ele). A revisão do relatório (RF09) é do painel.
- Rota do painel: na API, `exigir_perfil(...)`; no front, `chamarApiDoPainel`, nunca `chamarApi`,
  que vai sem token. Exceção: `features/autenticacao/api.ts` põe o token à mão em `eu` e `sair`,
  porque o redirecionamento do 401 impediria apagar o cookie.
- Rota da área do segurado: no front, `chamarApiDoSegurado` para ler e `enviarComoSegurado` para
  formulário, que devolve a falha em vez de redirecionar e não apaga o que a pessoa escreveu.
  `features/segurado/api.ts` põe o token à mão em `sair`, pelo mesmo motivo do painel.
- Erros no front: leitura da API devolve `Resultado<T>` (`frontend/core/lib/resultado.ts`), nada é
  lançado; a tela escolhe a frase pelo tipo da falha e nunca mostra o texto do servidor.
- Sistemas visuais: Tailwind no site público (`core/publico`), MUI só no painel
  (`core/painel`). O ESLint impõe esta e as fronteiras da Estrutura.
- Testes: regra pura sem banco; API e worker contra Postgres real, no banco `mtprev_teste`.
- Idioma: código, nomes, mensagens e textos em português; comentário só para o porquê.
- Next 16 mudou APIs e convenções de arquivo: antes de escrever código do front, leia o guia
  em `frontend/node_modules/next/dist/docs/`.
- Siglas: "RF07", "Final §9" e afins são de `docs/requisitos/projeto-final-requisitos.md`.

## Gotchas

- Arquivo novo não aparece no site em dev → no bind mount o watcher precisa do
  `WATCHPACK_POLLING` que o `compose.yaml` define; não o remova. Se ainda der "Module not found"
  para arquivo que existe, `docker compose restart web`.
- `pnpm contrato` ou os testes do `pnpm check` falham com "no such file" em
  `/backend/openapi.json` depois do `exportar_openapi` ou de trocar de branch → o arquivo é
  montado sozinho e a escrita nova o substitui; `docker compose restart web`.
- `test_exemplos` falha depois de mudar um contrato que a API devolve → regere
  `dados/exemplos/` com `python -m plataforma.exemplos`, que pede a base de demonstração depois
  do `fila_demo` e do `relatorios_demo` (pagos; `dados/exemplos/README.md`).
- Server Component passando `component={Link}` a componente MUI quebra ("Functions cannot be
  passed to Client Components") → passe `href` direto ao componente MUI.
- `notFound()` em página com streaming responde 200 com `noindex` (Cache Components) → 404 de
  verdade só antes da renderização, como o `frontend/proxy.ts` faz em `/servicos/:codigo`.
- Os testes do backend apagam as tabelas de `mtprev_teste` a cada teste → nunca aponte
  `DATABASE_URL_TESTE` para o banco de desenvolvimento.
- Mudou código que o worker usa (contrato, agente, `aplicacao/`) → `docker compose restart worker`;
  o arq não recarrega, e um job com o código antigo falha com o dado novo.
- Acervo vazio num volume novo → os arquivos ficam no volume `arquivos`, fora do git:
  `python -m plataforma.acervo coletar` e `indexar`. O que a SEFAZ e a AL-MT bloqueiam se baixa
  no navegador e entra por `importar` ou pelo painel (Acervo → Atualizar → Enviar arquivo baixado).

## Em andamento

Nas issues abertas, por trilha: `gh issue list --label trilha-b`.

## Decisões em aberto

Nenhuma no momento.

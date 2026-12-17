# Atendimento inteligente MTPrev

Plataforma web em que o segurado do Mato Grosso Previdência tira dúvidas e faz pedidos, e a IA
prepara a resposta com base em documentos oficiais. **A IA propõe, o código confere e só um servidor
aprova o que chega ao cidadão.**

Projeto final do curso FIC_DEV, Programador de Sistemas com IA. É um protótipo acadêmico, sem
vínculo com o MTPrev, e os dados de pessoas são fictícios.

![Página inicial do site, com o assistente virtual](docs/imagens/site.jpg)

## O que ele faz

- **Cidadão:** conversa com o assistente por texto ou voz, simula a aposentadoria, faz o pedido com
  anexos, acompanha por protocolo e recebe a resposta no site, na área do segurado ou com aviso no
  WhatsApp.
- **Servidor:** vê a fila, o que o agente leu e consultou, a minuta com as fontes, e decide: aprova,
  corrige, pede documento ou reprova.
- **Gestão:** acompanha os indicadores e gera o relatório gerencial, que também passa por aprovação.

O caminho de um pedido:

1. O cidadão envia texto, áudio ou arquivos e recebe um protocolo.
2. O sistema transcreve o áudio e lê os arquivos, com OCR no que é digitalizado.
3. O agente consulta o catálogo de serviços e os documentos oficiais e propõe uma minuta com fontes.
4. O código confere se cada prazo, valor e contato da minuta tem origem. Sem origem, a minuta cai e
   o servidor analisa sem ela.
5. O servidor aprova, devolve para correção, pede um documento ou reprova.
6. Só a resposta aprovada chega ao cidadão.

| Ficha do pedido: o que o agente fez | Dashboard de indicadores |
|---|---|
| ![Ficha com os passos do agente: leu áudio e PDF, buscou no acervo](docs/imagens/ficha-do-pedido.jpg) | ![Dashboard com solicitações por serviço e situação](docs/imagens/dashboard.jpg) |

## Instalar e rodar

Precisa do Docker com o Compose (no macOS, OrbStack ou Docker Desktop) e de uma chave da OpenAI.
Sem a chave, o site e o painel abrem, mas o chatbot fica fora do ar e o pedido novo para em
"Em análise".

**1. Configurar.** Copie o exemplo e preencha `OPENAI_API_KEY`, `POSTGRES_PASSWORD` e `SENHA_DEMO`.
O `.env` nunca vai para o git.

```bash
cp .env.example .env
```

**2. Subir.** A API cria as tabelas e grava 88.371 segurados fictícios e 24 meses de atendimentos.

```bash
docker compose up -d --wait
```

**3. Criar as contas e os pedidos de exemplo.** Sem custo.

```bash
docker compose exec api python -m plataforma.usuarios_demo    # contas do painel
docker compose exec api python -m plataforma.segurados_demo   # três segurados; imprime os CPFs
docker compose exec api python -m plataforma.pedidos_demo     # nove pedidos, em várias situações
```

**4. Indexar os documentos oficiais.** Sem este passo o chatbot não tem em que se basear e se
abstém. Indexar o acervo inteiro custa cerca de US$ 0,05 na OpenAI.

```bash
docker compose exec api python -m plataforma.acervo coletar
docker compose exec api python -m plataforma.acervo indexar
docker compose exec api python -m plataforma.acervo situacao   # confere o que entrou
```

O `situacao` mostra 50 documentos indexados e 3 pendentes. Dois saem da busca de propósito, por
estarem vencidos. O terceiro, a Lei Complementar 202/2004, fica no site da SEFAZ, que costuma
recusar a coleta automática: baixe o arquivo no navegador e envie pelo painel, em Acervo →
Atualizar → Enviar arquivo baixado. O chatbot funciona sem ele.

**5. Encher a demonstração (opcional).** Os dois primeiros chamam a OpenAI. Os dois últimos são de
graça e trazem o dado público real do dashboard.

```bash
docker compose exec api python -m plataforma.fila_demo        # 49 pedidos pelo agente de verdade
docker compose exec api python -m plataforma.relatorios_demo  # 16 relatórios gerenciais
docker compose exec api python -m plataforma.camadas coletar rpps_segurados
docker compose exec api python -m plataforma.camadas refinar rpps_segurados
```

### Onde abrir

| Endereço | O que é | Como entrar |
|---|---|---|
| http://localhost:3000 | Site público | Sem login |
| http://localhost:3000/minha-area | Área do segurado | Um CPF impresso pelo `segurados_demo` e a `SENHA_DEMO` |
| http://localhost:3000/painel | Painel dos servidores | O nome do perfil e a `SENHA_DEMO` |
| http://localhost:8501/painel/dashboard | Dashboard | Com a sessão do painel aberta como `gestor`, `analista_gestao` ou `coringa` |
| http://localhost:8000/docs | Documentação da API | Sem login |

Perfis do painel: `atendente`, `analista_beneficios`, `analista_gestao`, `gestor`, `curador_acervo`,
`auditor` e `admin`. Para apresentar, `coringa` abre todas as áreas com uma conta só. Quem escreve
um texto não o aprova, nem a `coringa`: use uma segunda conta.

O passeio de 15 minutos por tudo isso está em [comece aqui](docs/comece-aqui.md).

### Spark, Hop e Beam

Ficam fora da subida normal e rodam quando chamados. As imagens ocupam cerca de 13 GB.

```bash
docker compose --profile hop run --rm hop   # carga do dado público, com o refino no Spark
```

O cluster do Spark e o Apache Beam estão no passo 9 do [comece aqui](docs/comece-aqui.md).

## Como foi feito

| Parte | Tecnologia | Pasta |
|---|---|---|
| Site, área do segurado e painel | Next.js, Tailwind e MUI | `frontend/` |
| API, worker e agente | Python, FastAPI, SQLAlchemy, arq e Agno | `backend/` |
| Dashboard | Streamlit | `dashboard/` |
| Banco, busca por significado e fila | PostgreSQL com pgvector e Redis | `compose.yaml` |
| Modelos | OpenAI (texto, embeddings, transcrição e voz) e Tesseract, local, para o OCR | `backend/` |
| Dados em camadas bronze, silver e gold | Python, com Apache Spark, Hop e Beam sob demanda | `backend/`, `infra/hop/`, `beam/` |
| Serviços, documentos, regras e instruções do agente | Arquivos YAML e Markdown, fora do código | `dominio/mtprev/` |

De qual aula ou desafio do curso veio cada tecnologia:
[plano do produto](docs/planejamento/plano-do-produto.md#ferramentas-do-curso-o-que-entra).

## Testes e qualidade

```bash
docker compose run --rm --no-deps api sh -c "ruff check . && mypy src tests && pytest -q"
docker compose run --rm --no-deps dashboard sh -c "ruff check . && mypy . && pytest -q"
docker compose exec web pnpm check
```

Nenhum chama a OpenAI. Os três rodam no GitHub em todo PR, que também exige 80% de cobertura da API.
A qualidade das respostas é medida à parte, contra perguntas com gabarito; o resultado e os erros
estão na [matriz de testes](docs/entrega/matriz-de-testes.md#avaliação-contra-o-modelo).

## Onde está cada entregável

Os itens do §11 do [enunciado](docs/requisitos/projeto-final-requisitos.md):

| Entregável | Onde |
|---|---|
| Código-fonte e configurações sem segredos | Este repositório e o [`.env.example`](.env.example) |
| Dependências | `pyproject.toml` e `uv.lock` em `backend/`, `dashboard/` e `beam/`; `package.json` em `frontend/` |
| Ficha do contexto e regras de negócio | [Ficha do contexto](docs/entrega/ficha-do-contexto.md) e [`dominio/mtprev/`](dominio/mtprev/) |
| Dados fictícios e gabaritos | [`dados/geradores/`](dados/geradores/) e [`dados/avaliacao/`](dados/avaliacao/) |
| Esquemas de dados | [`backend/src/plataforma/contratos/`](backend/src/plataforma/contratos/), [`openapi.json`](backend/openapi.json) e [contratos](docs/contratos/) |
| Acervo e instruções de indexação | [Manifesto](dominio/mtprev/acervo/manifesto.yaml) dos 53 documentos e o passo 4 acima |
| Arquitetura e agente (PEAS) | [Arquitetura](docs/arquitetura.md) e [agente](docs/agente.md) |
| Matriz de testes e evidências, requisito por requisito | [Matriz de testes](docs/entrega/matriz-de-testes.md) |
| Exemplos de dashboard, minutas, decisões, respostas e logs | [`dados/exemplos/`](dados/exemplos/) |
| Relatório técnico: limitações, custos e riscos | [Relatório técnico](docs/entrega/relatorio-tecnico.md) |
| Custos de IA, por uso e no volume do MTPrev | [Relatório técnico, seção 4](docs/entrega/relatorio-tecnico.md#4-custos) |
| Roteiro da demonstração | [Roteiro](docs/entrega/roteiro-da-demonstracao.md) |

## Equipe

Cada trilha é dona de uma parte ([divisão de tarefas](docs/planejamento/divisao-de-tarefas.md)):

| Trilha | Responsável |
|---|---|
| A. Núcleo, agente e interfaces | [@vctorgriggi](https://github.com/vctorgriggi) |
| B. Entrada de dados | [@vinyuji](https://github.com/vinyuji) |
| C. Gestão, canais e auditoria | [@DevTulioDantas](https://github.com/DevTulioDantas) |
| D. Domínio, avaliação e entrega | [@libia-alves](https://github.com/libia-alves) |

Para contribuir, leia o [`AGENTS.md`](AGENTS.md). Para o servidor de demonstração, o
[guia de implantação](docs/deploy.md).

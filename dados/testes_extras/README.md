# Dados de teste extras

Dois geradores autocontidos (só a biblioteca padrão, semente fixa) e o que eles gravam. Nada no
sistema lê esta pasta: nenhum teste, nenhuma importação, nenhum manifesto do acervo.

| Gerador | Grava em | O que gera |
|---|---|---|
| `gerar_massa_mtprev.py` | `massa/` | 300 segurados, 350 atendimentos (15 em quarentena), 300 solicitações (15 em quarentena) e 50 casos de texto e perguntas |
| `gerar_extras_rag_mtprev.py` | `rag_ficticio/` | 20 documentos `MTPREV-SIM`, o manifesto deles, 287 trechos, 100 perguntas com gabarito e 200 consultas de carga |

```bash
python3 dados/testes_extras/gerar_massa_mtprev.py
python3 dados/testes_extras/gerar_extras_rag_mtprev.py
```

Rodar de novo reproduz os arquivos byte a byte; mudou o gerador, regenere e commite junto.

- A massa que o sistema carrega (dashboard, relatórios, base operacional) vem de
  `python -m plataforma.geradores`, com os números de `dados/geradores/parametros.yaml`. Esta é
  outra, com regras próprias.
- Nunca indexar os documentos `MTPREV-SIM` no acervo: são textos inventados, com prazos e
  procedimentos simulados, e o chatbot os citaria como norma do MTPrev.
- Os geradores passam no ruff e no mypy do backend (`ruff.toml` desta pasta), mas ficam fora do
  `pytest` e dos comandos de verificação do `AGENTS.md`.

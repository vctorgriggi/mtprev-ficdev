"""Geradores sintéticos: `python -m plataforma.geradores <comando>`, no contêiner da API.

semear                  segurados na base e atendimentos na bronze, refinados até a silver; o
                        `docker compose up` roda este na subida, e rodar de novo não duplica
segurados ARQUIVO       grava a massa em JSONL, sem tocar no banco
atendimentos ARQUIVO    grava os atendimentos em JSONL, como a bronze recebe
casos [PASTA]           grava os casos com arquivos (requerimentos preenchidos, digitalizados ou
                        fotografados) e o casos.jsonl; padrão: casos/ no volume de arquivos
"""

import argparse
import asyncio
from pathlib import Path

from plataforma.config import configuracao
from plataforma.geradores.atendimentos import gerar_atendimentos
from plataforma.geradores.carga import semear
from plataforma.geradores.casos import gerar_casos
from plataforma.geradores.parametros import parametros
from plataforma.geradores.segurados import gerar_segurados
from plataforma.persistencia.sessao import fabrica_sessoes


def main() -> None:
    raiz = argparse.ArgumentParser(prog="python -m plataforma.geradores", description=__doc__)
    raiz.add_argument("--escala", type=float, default=1.0, help="1 = 1:1 com a pesquisa")
    comandos = raiz.add_subparsers(dest="comando", required=True)
    comandos.add_parser("semear")
    for nome in ("segurados", "atendimentos"):
        comandos.add_parser(nome).add_argument("arquivo", type=Path)
    c = comandos.add_parser("casos")
    c.add_argument("pasta", type=Path, nargs="?", default=configuracao().arquivos_dir / "casos")
    c.add_argument("--quantos", type=int, default=60)
    args = raiz.parse_args()
    p = parametros()

    match args.comando:
        case "segurados":
            linhas = [s.model_dump_json() for s in gerar_segurados(p, args.escala)]
            args.arquivo.write_text("\n".join(linhas) + "\n", encoding="utf-8")
            print(f"{len(linhas)} segurado(s) em {args.arquivo}")
        case "atendimentos":
            linhas = gerar_atendimentos(p, args.escala)
            args.arquivo.write_text("\n".join(linhas) + "\n", encoding="utf-8")
            print(f"{len(linhas)} atendimento(s) em {args.arquivo}")
        case "casos":
            casos = gerar_casos(p, args.pasta, args.quantos)
            print(f"{len(casos)} caso(s) em {args.pasta}")
        case "semear":

            async def rodar() -> None:
                async with fabrica_sessoes()() as sessao:
                    r = await semear(sessao, p, args.escala)
                lote = "novo" if r.atendimentos_novo else "já carregado antes"
                print(
                    f"segurados: {r.segurados_novos} novo(s); atendimentos: lote "
                    f"{r.atendimentos_lote} ({lote}), {r.aceitos} aceito(s) e "
                    f"{r.rejeitados} rejeitado(s) na silver"
                )

            asyncio.run(rodar())


if __name__ == "__main__":
    main()

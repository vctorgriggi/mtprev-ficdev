"""Exporta a auditoria de um dia em JSONL, uma linha por evento, para quem audita fora do painel.

    python -m plataforma.auditoria exportar --dia 2026-12-09 [--saida auditoria.jsonl]
"""

import argparse
import asyncio
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from plataforma.auditoria import consultas
from plataforma.auditoria.esquemas import EventoAuditoria
from plataforma.persistencia.sessao import fabrica_sessoes


async def linhas_do_dia(dia: date) -> list[str]:
    async with fabrica_sessoes()() as sessao:
        eventos = await consultas.do_dia(sessao, dia)
    return [EventoAuditoria.model_validate(e).model_dump_json() for e in eventos]


def principal(argumentos: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m plataforma.auditoria")
    comandos = parser.add_subparsers(dest="comando", required=True)
    exportar = comandos.add_parser("exportar", help="eventos de um dia (UTC) em JSONL")
    exportar.add_argument("--dia", type=date.fromisoformat, required=True, help="AAAA-MM-DD")
    exportar.add_argument("--saida", type=Path, help="arquivo de destino; sem ele, a tela")
    args = parser.parse_args(argumentos)

    linhas = asyncio.run(linhas_do_dia(args.dia))
    texto = "".join(f"{linha}\n" for linha in linhas)
    if args.saida:
        args.saida.write_text(texto, encoding="utf-8")
        print(f"{len(linhas)} eventos em {args.saida}", file=sys.stderr)
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())

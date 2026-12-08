"""Camadas de dados: `python -m plataforma.camadas <comando>`, no contêiner da API.

carregar CONJUNTO ARQUIVO   guarda o arquivo na bronze, uma linha por registro; o mesmo arquivo
                            não entra duas vezes
refinar CONJUNTO            passa a bronze pendente pelo contrato: o que passa vai para a silver,
                            o resto para silver.rejeitados com o motivo
situacao                    por conjunto: lotes, registros, aceitos, rejeitados e pendentes
"""

import argparse
import asyncio
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.camadas import bronze, silver
from plataforma.camadas.conjuntos import CONJUNTOS, Conjunto
from plataforma.persistencia.modelos import (
    LoteBronzeModelo,
    RegistroBronzeModelo,
    RejeitadoModelo,
)
from plataforma.persistencia.sessao import fabrica_sessoes


async def situacao(sessao: AsyncSession, conjunto: Conjunto) -> str:
    lotes = await sessao.scalar(
        select(func.count()).where(LoteBronzeModelo.conjunto == conjunto.nome)
    )
    registros = await sessao.scalar(
        select(func.count())
        .select_from(RegistroBronzeModelo)
        .join(LoteBronzeModelo)
        .where(LoteBronzeModelo.conjunto == conjunto.nome)
    )
    aceitos = await sessao.scalar(select(func.count()).select_from(conjunto.silver))
    rejeitados = await sessao.scalar(
        select(func.count()).where(RejeitadoModelo.conjunto == conjunto.nome)
    )
    pendentes = await sessao.scalar(
        select(func.count()).select_from(silver.pendentes(conjunto).subquery())
    )
    return (
        f"{conjunto.nome}: {lotes} lote(s), {registros} registro(s) na bronze; "
        f"{aceitos} aceito(s), {rejeitados} rejeitado(s), {pendentes} pendente(s)"
    )


def main() -> None:
    raiz = argparse.ArgumentParser(prog="python -m plataforma.camadas", description=__doc__)
    comandos = raiz.add_subparsers(dest="comando", required=True)
    c = comandos.add_parser("carregar")
    c.add_argument("conjunto", choices=CONJUNTOS)
    c.add_argument("arquivo", type=Path)
    c = comandos.add_parser("refinar")
    c.add_argument("conjunto", choices=CONJUNTOS)
    comandos.add_parser("situacao")
    args = raiz.parse_args()
    # Lido antes do loop: leitura de arquivo bloqueia.
    conteudo = args.arquivo.read_bytes() if args.comando == "carregar" else b""

    async def rodar() -> None:
        async with fabrica_sessoes()() as sessao:
            match args.comando:
                case "carregar":
                    carga = await bronze.carregar(
                        sessao, CONJUNTOS[args.conjunto], args.arquivo.name, conteudo
                    )
                    estado = "novo" if carga.novo else "já carregado antes; nada mudou"
                    print(f"lote {carga.lote_id}: {carga.registros} registro(s), {estado}")
                case "refinar":
                    refino = await silver.refinar(sessao, CONJUNTOS[args.conjunto])
                    print(f"{refino.aceitos} aceito(s), {refino.rejeitados} rejeitado(s)")
                case "situacao":
                    for conjunto in CONJUNTOS.values():
                        print(await situacao(sessao, conjunto))

    asyncio.run(rodar())


if __name__ == "__main__":
    main()

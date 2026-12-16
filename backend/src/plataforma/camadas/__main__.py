"""Camadas de dados: `python -m plataforma.camadas <comando>`, no contêiner da API.

coletar CONJUNTO            baixa o conjunto público real da fonte e guarda na bronze, com a URL da
                            consulta; resposta igual à da coleta anterior não vira lote novo
carregar CONJUNTO ARQUIVO   guarda o arquivo na bronze, uma linha por registro; o mesmo arquivo
                            não entra duas vezes
refinar CONJUNTO            passa a bronze pendente pelo contrato: o que passa vai para a silver,
                            o resto para silver.rejeitados com o motivo. Com --motor spark, o
                            mesmo refino roda no Apache Spark (camadas/spark.py)
situacao                    por conjunto: lotes, registros, aceitos, rejeitados e pendentes
"""

import argparse
import asyncio
import sys
from pathlib import Path

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.camadas import bronze, silver
from plataforma.camadas.coleta import COLETORES, ErroColeta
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
    c = comandos.add_parser("coletar")
    c.add_argument("conjunto", choices=COLETORES)
    c = comandos.add_parser("carregar")
    c.add_argument("conjunto", choices=CONJUNTOS)
    c.add_argument("arquivo", type=Path)
    c = comandos.add_parser("refinar")
    c.add_argument("conjunto", choices=CONJUNTOS)
    c.add_argument("--motor", choices=("python", "spark"), default="python")
    comandos.add_parser("situacao")
    args = raiz.parse_args()
    if args.comando == "refinar" and args.motor == "spark":
        # Importado só aqui: o PySpark e o Java ficam na imagem do Spark, não na da API.
        from plataforma.camadas import spark

        sessao_spark = spark.sessao_spark(args.conjunto)
        try:
            refino = spark.refinar(sessao_spark, CONJUNTOS[args.conjunto])
        finally:
            sessao_spark.stop()
        print(f"{refino.aceitos} aceito(s), {refino.rejeitados} rejeitado(s), no Spark")
        return
    # Lido antes do loop: leitura de arquivo bloqueia.
    conteudo = args.arquivo.read_bytes() if args.comando == "carregar" else b""

    async def rodar() -> None:
        async with fabrica_sessoes()() as sessao:
            match args.comando:
                case "coletar":
                    try:
                        async with httpx.AsyncClient() as cliente:
                            coleta = await COLETORES[args.conjunto](cliente)
                    except ErroColeta as e:
                        sys.exit(f"coleta falhou, nada foi carregado: {e}")
                    carga = await bronze.carregar(
                        sessao, CONJUNTOS[args.conjunto], coleta.origem, coleta.conteudo
                    )
                    estado = "novo" if carga.novo else "igual à coleta anterior; nada mudou"
                    print(f"lote {carga.lote_id}: {carga.registros} registro(s), {estado}")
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

"""Camadas de dados: `python -m plataforma.camadas <comando>`, no contêiner da API.

coletar CONJUNTO            baixa o conjunto público real da fonte e guarda na bronze, com a URL da
                            consulta; resposta igual à da coleta anterior não vira lote novo
carregar CONJUNTO ARQUIVO   guarda o arquivo na bronze, uma linha por registro; o mesmo arquivo
                            não entra duas vezes
refinar CONJUNTO            passa a bronze pendente pelo contrato: o que passa vai para a silver,
                            o resto para silver.rejeitados com o motivo. Com --motor spark, o
                            mesmo refino roda no Apache Spark (camadas/spark.py)
conferir CONJUNTO           termina com erro se a bronze está vazia ou se recebidos e aceitos +
                            rejeitados não batem: é o último passo do workflow do Hop
situacao                    por conjunto: lotes, registros, aceitos, rejeitados e pendentes
"""

import argparse
import asyncio
import sys
from dataclasses import dataclass
from pathlib import Path

import httpx
from sqlalchemy import Select, func, select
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


@dataclass(frozen=True)
class Contagem:
    lotes: int
    recebidos: int
    aceitos: int
    rejeitados: int
    pendentes: int

    @property
    def confere(self) -> bool:
        return self.pendentes == 0 and 0 < self.recebidos == self.aceitos + self.rejeitados

    def __str__(self) -> str:
        return (
            f"{self.lotes} lote(s), {self.recebidos} registro(s) na bronze; "
            f"{self.aceitos} aceito(s), {self.rejeitados} rejeitado(s), "
            f"{self.pendentes} pendente(s)"
        )


async def contar(sessao: AsyncSession, conjunto: Conjunto) -> Contagem:
    async def total(consulta: Select[int]) -> int:
        return await sessao.scalar(consulta) or 0

    return Contagem(
        lotes=await total(select(func.count()).where(LoteBronzeModelo.conjunto == conjunto.nome)),
        recebidos=await total(
            select(func.count())
            .select_from(RegistroBronzeModelo)
            .join(LoteBronzeModelo)
            .where(LoteBronzeModelo.conjunto == conjunto.nome)
        ),
        aceitos=await total(select(func.count()).select_from(conjunto.silver)),
        rejeitados=await total(
            select(func.count()).where(RejeitadoModelo.conjunto == conjunto.nome)
        ),
        pendentes=await total(
            select(func.count()).select_from(silver.pendentes(conjunto).subquery())
        ),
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
    c = comandos.add_parser("conferir")
    c.add_argument("conjunto", choices=CONJUNTOS)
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
                case "conferir":
                    contagem = await contar(sessao, CONJUNTOS[args.conjunto])
                    print(f"{args.conjunto}: {contagem}")
                    if not contagem.confere:
                        sys.exit("não confere: a bronze está vazia ou há registro sem destino")
                case "situacao":
                    for conjunto in CONJUNTOS.values():
                        print(f"{conjunto.nome}: {await contar(sessao, conjunto)}")

    asyncio.run(rodar())


if __name__ == "__main__":
    main()

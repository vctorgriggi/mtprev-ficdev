"""O refino no Spark (issue #96) dá o mesmo resultado do refino em Python, com o arquivo pequeno de
exemplo. Precisa de Java e PySpark: roda na imagem do Spark e é pulado na da API.

    docker compose --profile spark run --rm spark pytest -q tests/test_camadas_spark.py
"""

import asyncio
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

pytest.importorskip("pyspark")

from plataforma.camadas import bronze, silver  # noqa: E402
from plataforma.camadas import spark as motor_spark  # noqa: E402
from plataforma.camadas.conjuntos import CONJUNTOS  # noqa: E402
from plataforma.persistencia.modelos import AtendimentoSilverModelo, RejeitadoModelo  # noqa: E402

ATENDIMENTOS = CONJUNTOS["atendimentos"]
EXEMPLO = Path(__file__).parent / "dados" / "atendimentos.jsonl"


@pytest.fixture(scope="module")
def spark() -> Iterator[Any]:
    sessao = motor_spark.sessao_spark("teste")
    yield sessao
    sessao.stop()


async def _resultado(sessao: AsyncSession) -> tuple[list[tuple[Any, ...]], list[tuple[Any, ...]]]:
    """A silver e a quarentena, sem o id gerado pelo banco."""
    colunas = [c for c in AtendimentoSilverModelo.__table__.columns if c.name != "id"]
    linhas = (
        await sessao.execute(select(*colunas).order_by(AtendimentoSilverModelo.registro_id))
    ).all()
    rejeicoes = (
        await sessao.execute(
            select(
                RejeitadoModelo.registro_id, RejeitadoModelo.conjunto, RejeitadoModelo.motivo
            ).order_by(RejeitadoModelo.registro_id)
        )
    ).all()
    return [tuple(r) for r in linhas], [tuple(r) for r in rejeicoes]


async def test_spark_refina_como_o_python_e_nao_duplica(sessao: AsyncSession, spark: Any) -> None:
    await bronze.carregar(sessao, ATENDIMENTOS, "a.jsonl", EXEMPLO.read_bytes())

    pelo_spark = await asyncio.to_thread(motor_spark.refinar, spark, ATENDIMENTOS)
    no_spark = await _resultado(sessao)
    # O arquivo de exemplo tem válidos, inválidos, ausentes e uma chave repetida.
    assert pelo_spark.aceitos > 0 and pelo_spark.rejeitados > 0
    assert (pelo_spark.aceitos, pelo_spark.rejeitados) == (len(no_spark[0]), len(no_spark[1]))
    assert any(motivo.startswith("duplicado:") for _, _, motivo in no_spark[1])

    # Rodar de novo não acha nada pendente.
    de_novo = await asyncio.to_thread(motor_spark.refinar, spark, ATENDIMENTOS)
    assert de_novo == silver.Refino(aceitos=0, rejeitados=0)
    assert await _resultado(sessao) == no_spark

    # O mesmo arquivo, refinado em Python: o mesmo resultado, linha por linha.
    await sessao.execute(text("TRUNCATE silver.atendimentos, silver.rejeitados"))
    await sessao.commit()
    pelo_python = await silver.refinar(sessao, ATENDIMENTOS)
    assert pelo_python == pelo_spark
    assert await _resultado(sessao) == no_spark


async def test_chave_que_ja_esta_na_silver_vira_duplicado_no_spark(
    sessao: AsyncSession, spark: Any
) -> None:
    primeiro = (
        '{"identificador": "ATD-2026-000001", "data": "2026-01-05", "canal": "presencial", '
        '"assunto": "ctc"}\n'
    )
    await bronze.carregar(sessao, ATENDIMENTOS, "1.jsonl", primeiro.encode())
    assert await silver.refinar(sessao, ATENDIMENTOS) == silver.Refino(aceitos=1, rejeitados=0)

    # Outro arquivo traz a mesma chave: o Spark a manda para a quarentena, apontando o dono.
    segundo = primeiro.replace('"ctc"', '"pensao"')
    await bronze.carregar(sessao, ATENDIMENTOS, "2.jsonl", segundo.encode())
    resultado = await asyncio.to_thread(motor_spark.refinar, spark, ATENDIMENTOS)
    assert resultado == silver.Refino(aceitos=0, rejeitados=1)
    _, rejeicoes = await _resultado(sessao)
    dono = await sessao.scalar(select(AtendimentoSilverModelo.registro_id))
    assert rejeicoes[0][2] == f"duplicado: identificador ATD-2026-000001 já veio no registro {dono}"

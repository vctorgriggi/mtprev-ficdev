"""Agregação mensal dos atendimentos em Apache Beam (RF25 do Desafio 2 de Dados).

    docker compose --profile beam run --rm beam python agregar.py --executor direct
    docker compose --profile beam run --rm beam python agregar.py --executor spark

Exporta `silver.atendimentos` para Parquet, uma pasta por ano, agrega por mês e canal, grava o
resultado em Parquet e o compara com `gold.atendimentos_mensais`. Diferença encerra com erro: a
regra está escrita aqui e na view, e é esta conferência que impede as duas de se afastarem.

O dashboard não lê esta saída: ele segue na gold. O executor `spark` é o Spark 4.0.2 que vem no
Beam, em modo local. O cluster do compose é 4.3, e o Beam 2.78 não conversa com ele.
"""

import argparse
import os
import shutil
import sys
import time
from collections.abc import Iterable, Iterator
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

import apache_beam as beam
import psycopg
import pyarrow as pa
import pyarrow.dataset as ds
from apache_beam.options.pipeline_options import PipelineOptions

# O mês vai como texto: o Beam não agrupa por `date`, que não tem codificação determinística.
Chave = tuple[str, str]
# atendimentos, com_resolucao_informada, resolvidos, avaliados, satisfeitos
Contagem = tuple[int, int, int, int, int]

PASTA = Path(os.environ.get("CAMADAS_DIR", "/camadas"))
EXECUTORES = {
    "direct": ["--runner=DirectRunner"],
    "spark": [
        "--runner=SparkRunner",
        f"--spark_job_server_jar={os.environ.get('BEAM_SPARK_JAR', '')}",
        "--spark_master_url=local[2]",
        "--environment_type=LOOPBACK",
    ],
}

SILVER = pa.schema(
    [
        ("registro_id", pa.int64()),
        ("identificador", pa.string()),
        ("data", pa.date32()),
        ("canal", pa.string()),
        ("assunto", pa.string()),
        ("resolvido", pa.bool_()),
        ("avaliacao", pa.string()),
        ("ano", pa.int32()),
    ]
)
TAXA = pa.decimal128(5, 4)
GOLD = pa.schema(
    [
        ("mes", pa.date32()),
        ("canal", pa.string()),
        ("atendimentos", pa.int64()),
        ("com_resolucao_informada", pa.int64()),
        ("resolvidos", pa.int64()),
        ("taxa_resolucao", TAXA),
        ("avaliados", pa.int64()),
        ("satisfeitos", pa.int64()),
        ("taxa_satisfacao", TAXA),
    ]
)


def contar(linha: dict[str, Any]) -> tuple[Chave, Contagem]:
    avaliacao = linha["avaliacao"]
    return (linha["data"].replace(day=1).isoformat(), linha["canal"]), (
        1,
        int(linha["resolvido"] is not None),
        int(linha["resolvido"] is True),
        int(avaliacao is not None),
        int(avaliacao in ("otimo", "bom")),
    )


def somar(contagens: Iterable[Contagem]) -> Contagem:
    total = [0, 0, 0, 0, 0]
    for contagem in contagens:
        for i, n in enumerate(contagem):
            total[i] += n
    return (total[0], total[1], total[2], total[3], total[4])


def taxa(parte: int, todo: int) -> Decimal | None:
    """Com 4 casas e meio para cima, como o `round` do Postgres; sem denominador, nula."""
    if todo == 0:
        return None
    return (Decimal(parte) / todo).quantize(Decimal("0.0001"), ROUND_HALF_UP)


def linha_gold(chave: Chave, contagem: Contagem) -> dict[str, Any]:
    atendimentos, informados, resolvidos, avaliados, satisfeitos = contagem
    return {
        "mes": date.fromisoformat(chave[0]),
        "canal": chave[1],
        "atendimentos": atendimentos,
        "com_resolucao_informada": informados,
        "resolvidos": resolvidos,
        "taxa_resolucao": taxa(resolvidos, informados),
        "avaliados": avaliados,
        "satisfeitos": satisfeitos,
        "taxa_satisfacao": taxa(satisfeitos, avaliados),
    }


def limpar(pasta: Path) -> None:
    """Rodar de novo troca a saída inteira: parte velha não se mistura com a nova."""
    shutil.rmtree(pasta, ignore_errors=True)
    pasta.mkdir(parents=True)


def gravar_silver(lotes: Iterable[pa.RecordBatch], pasta: Path) -> None:
    limpar(pasta)
    ds.write_dataset(
        lotes,
        pasta,
        schema=SILVER,
        format="parquet",
        partitioning=ds.partitioning(pa.schema([SILVER.field("ano")]), flavor="hive"),
    )


def exportar(conexao: psycopg.Connection[Any], pasta: Path) -> int:
    """`silver.atendimentos` em Parquet, em blocos, sem carregar a tabela inteira na memória."""
    total = 0

    def lotes() -> Iterator[pa.RecordBatch]:
        nonlocal total
        with conexao.cursor(name="silver") as cursor:
            cursor.execute(
                "SELECT registro_id, identificador, data, canal::text, assunto, resolvido, "
                "avaliacao::text, extract(year FROM data)::int FROM silver.atendimentos"
            )
            while linhas := cursor.fetchmany(20_000):
                total += len(linhas)
                yield pa.RecordBatch.from_arrays(
                    [
                        pa.array(coluna, campo.type)
                        for coluna, campo in zip(zip(*linhas, strict=True), SILVER, strict=True)
                    ],
                    schema=SILVER,
                )

    gravar_silver(lotes(), pasta)
    return total


def agregar(entrada: Path, saida: Path, opcoes: list[str]) -> None:
    limpar(saida)
    with beam.Pipeline(options=PipelineOptions(opcoes)) as p:
        (
            p
            | "Ler a silver" >> beam.io.ReadFromParquet(f"{entrada}/*/*.parquet")
            | "Mês e canal" >> beam.Map(contar)
            | "Somar" >> beam.CombinePerKey(somar)
            | "Taxas" >> beam.MapTuple(linha_gold)
            | "Gravar"
            >> beam.io.WriteToParquet(f"{saida}/parte", GOLD, file_name_suffix=".parquet")
        )


def ler(pasta: Path) -> list[dict[str, Any]]:
    linhas: list[dict[str, Any]] = ds.dataset(pasta, schema=GOLD).to_table().to_pylist()
    return sorted(linhas, key=lambda linha: (linha["mes"], linha["canal"]))


def view_gold(conexao: psycopg.Connection[Any]) -> list[dict[str, Any]]:
    cursor = conexao.execute(
        "SELECT mes, canal::text, atendimentos, com_resolucao_informada, resolvidos, "
        "taxa_resolucao, avaliados, satisfeitos, taxa_satisfacao FROM gold.atendimentos_mensais"
    )
    linhas = [dict(zip(GOLD.names, linha, strict=True)) for linha in cursor]
    return sorted(linhas, key=lambda linha: (linha["mes"], linha["canal"]))


def main() -> None:
    raiz = argparse.ArgumentParser(description=__doc__)
    raiz.add_argument("--executor", choices=EXECUTORES, default="direct")
    executor = raiz.parse_args().executor
    silver = PASTA / "silver" / "atendimentos"
    gold = PASTA / "gold" / f"atendimentos_mensais_{executor}"

    url = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://", 1)
    with psycopg.connect(url) as conexao:
        # Uma foto só do banco: a exportação e a view veem os mesmos dados.
        conexao.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        conexao.read_only = True
        registros = exportar(conexao, silver)
        esperado = view_gold(conexao)
    if not registros:
        sys.exit("silver.atendimentos está vazia: nada a agregar")

    inicio = time.monotonic()
    agregar(silver, gold, EXECUTORES[executor])
    duracao = time.monotonic() - inicio

    obtido = ler(gold)
    if obtido != esperado:
        diferentes = sum(linha not in esperado for linha in obtido)
        sys.exit(
            f"difere de gold.atendimentos_mensais: {len(obtido)} linha(s) no Beam, "
            f"{len(esperado)} na view, {diferentes} sem par"
        )
    print(
        f"{executor}: {registros} registro(s) em {len(obtido)} linha(s), {duracao:.1f} s; "
        f"igual a gold.atendimentos_mensais ({gold})"
    )


if __name__ == "__main__":
    main()

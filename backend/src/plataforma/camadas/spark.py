"""Refino bronze → silver no Apache Spark (issue #96): o mesmo resultado de `silver.refinar`,
calculado num cluster.

    docker compose --profile spark up -d spark-mestre spark-trabalhador-1 spark-trabalhador-2
    docker compose --profile spark run --rm spark python -m plataforma.camadas refinar \
        rpps_segurados --motor spark

O volume de hoje (cerca de 130 mil registros na bronze) não exige Spark: ele entra como escolha
de tecnologia do projeto, e o cluster é simulado no Docker, um mestre e dois trabalhadores numa
máquina só. Sem `SPARK_MESTRE`, o job roda em modo local, dentro do próprio processo.

O que fica igual ao refino em Python, de propósito:
- a validação é `silver.classificar`, o contrato Pydantic do conjunto; cada trabalhador a executa
  na sua partição, e nada da regra é reescrito em Spark;
- só entra o que está pendente (`silver.pendentes`), então rodar de novo não duplica;
- a chave repetida não entra: o primeiro registro bronze a chegar fica, e os outros vão para
  `silver.rejeitados` com o mesmo motivo do Python;
- a trava do conjunto no Postgres é a mesma, e um refino espera o outro terminar.
"""

import json
import os
import socket
from collections.abc import Iterable, Iterator
from functools import partial
from typing import Any

import psycopg
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F
from pyspark.sql.types import LongType, StringType, StructField, StructType
from sqlalchemy import Table
from sqlalchemy.dialects import postgresql
from sqlalchemy.engine import make_url

from plataforma.camadas.conjuntos import CONJUNTOS, Conjunto
from plataforma.camadas.silver import Refino, classificar, motivo_duplicado, pendentes
from plataforma.config import configuracao
from plataforma.contratos.camadas import FormatoBruto
from plataforma.persistencia.modelos import RejeitadoModelo

JAR_JDBC = os.environ.get("SPARK_JDBC_JAR", "/opt/jars/postgresql.jar")
# Duas partições por trabalhador: o suficiente para a tela do Spark mostrar o trabalho dividido.
PARTICOES = int(os.environ.get("SPARK_PARTICOES", "4"))

CLASSIFICADO = StructType(
    [
        StructField("registro_id", LongType(), nullable=False),
        StructField("chave", StringType()),
        StructField("dados", StringType()),
        StructField("motivo", StringType()),
    ]
)


def sessao_spark(nome: str) -> SparkSession:
    mestre = os.environ.get("SPARK_MESTRE", "local[2]")
    construtor = SparkSession.builder.master(mestre)
    if not mestre.startswith("local"):
        # Os trabalhadores devolvem o resultado ao driver pelo IP do contêiner: o nome que o
        # `docker compose run` dá a ele não é resolvido pelos outros.
        construtor = construtor.config(
            "spark.driver.host", socket.gethostbyname(socket.gethostname())
        ).config("spark.driver.bindAddress", "0.0.0.0")
    return (
        construtor.appName(f"mtprev · refinar {nome}")
        .config("spark.jars", JAR_JDBC)
        .config("spark.driver.memory", os.environ.get("SPARK_MEMORIA_DRIVER", "512m"))
        .config("spark.executor.memory", os.environ.get("SPARK_MEMORIA_EXECUTOR", "512m"))
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )


def jdbc(url_banco: str) -> tuple[str, dict[str, str]]:
    """A URL do SQLAlchemy no formato do driver JDBC do Postgres."""
    url = make_url(url_banco)
    endereco = f"jdbc:postgresql://{url.host}:{url.port or 5432}/{url.database}"
    # Texto sem tipo: o Postgres converte para data, número, booleano e os enums da silver.
    return endereco, {
        "user": url.username or "",
        "password": url.password or "",
        "driver": "org.postgresql.Driver",
        "stringtype": "unspecified",
    }


def _conexao(url_banco: str) -> psycopg.Connection[Any]:
    url = make_url(url_banco)
    return psycopg.connect(
        host=url.host,
        port=url.port or 5432,
        dbname=url.database,
        user=url.username,
        password=url.password,
        autocommit=True,
    )


def _sql_pendentes(conjunto: Conjunto) -> str:
    consulta = pendentes(conjunto).compile(
        dialect=postgresql.dialect(),  # type: ignore[no-untyped-call]
        compile_kwargs={"literal_binds": True},
    )
    # O enum do formato vira texto: o Spark não conhece os tipos próprios do Postgres.
    return f"SELECT id, conteudo, formato::text AS formato FROM ({consulta}) AS p"


def _classificar_particao(nome: str, linhas: Iterable[Any]) -> Iterator[tuple[Any, ...]]:
    """Roda no trabalhador: cada registro da partição passa pelo contrato do conjunto."""
    conjunto = CONJUNTOS[nome]
    for linha in linhas:
        dados, motivo = classificar(conjunto, linha["conteudo"], FormatoBruto(linha["formato"]))
        if dados is None:
            yield linha["id"], None, None, motivo
        else:
            yield linha["id"], str(dados[conjunto.chave]), json.dumps(dados, default=str), None


def _tabela(conjunto: Conjunto) -> Table:
    tabela: Table = conjunto.silver.__table__  # type: ignore[assignment]
    return tabela


def refinar(spark: SparkSession, conjunto: Conjunto, url_banco: str | None = None) -> Refino:
    url_banco = url_banco or configuracao().database_url
    endereco, propriedades = jdbc(url_banco)
    tabela = _tabela(conjunto)
    sql = _sql_pendentes(conjunto)

    with _conexao(url_banco) as conexao:
        # A mesma trava do refino em Python: os dois nunca classificam o mesmo registro.
        conexao.execute("SELECT pg_advisory_lock(hashtext(%s))", (conjunto.nome,))
        try:
            limites = conexao.execute(f"SELECT min(id), max(id) FROM ({sql}) AS l").fetchone()
            if limites is None or limites[0] is None:
                return Refino(aceitos=0, rejeitados=0)
            novos, rejeitados = _calcular(spark, conjunto, endereco, propriedades, sql, limites)
            aceitos, recusados = novos.count(), rejeitados.count()
            colunas = [c.name for c in tabela.columns if c.name != "id"]
            novos.select(*colunas).write.jdbc(
                endereco, f"{tabela.schema}.{tabela.name}", mode="append", properties=propriedades
            )
            rejeitados.write.jdbc(
                endereco,
                f"{RejeitadoModelo.__table__.schema}.{RejeitadoModelo.__tablename__}",
                mode="append",
                properties=propriedades,
            )
            return Refino(aceitos=aceitos, rejeitados=recusados)
        finally:
            conexao.execute("SELECT pg_advisory_unlock(hashtext(%s))", (conjunto.nome,))


def _calcular(
    spark: SparkSession,
    conjunto: Conjunto,
    endereco: str,
    propriedades: dict[str, str],
    sql: str,
    limites: tuple[Any, ...],
) -> tuple[DataFrame, DataFrame]:
    """As linhas novas da silver e as rejeições, já calculadas: gravar uma não muda a outra."""
    tabela = _tabela(conjunto)
    bronze = spark.read.jdbc(
        endereco,
        f"({sql}) AS pendentes",
        column="id",
        lowerBound=limites[0],
        upperBound=limites[1] + 1,
        numPartitions=PARTICOES,
        properties=propriedades,
    )
    classificados = spark.createDataFrame(
        bronze.rdd.mapPartitions(partial(_classificar_particao, conjunto.nome)), CLASSIFICADO
    ).localCheckpoint()

    # Na mesma chave, o primeiro registro bronze fica, como no ON CONFLICT do refino em Python.
    ordem = Window.partitionBy("chave").orderBy("registro_id")
    validos = (
        classificados.where(F.col("motivo").isNull())
        .withColumn("posicao", F.row_number().over(ordem))
        .withColumn("dono", F.first("registro_id").over(ordem))
    )
    antigos = spark.read.jdbc(
        endereco,
        f"(SELECT {conjunto.chave}::text AS chave, registro_id AS dono_antigo "
        f"FROM {tabela.schema}.{tabela.name}) AS existentes",
        properties=propriedades,
    )
    primeiros = validos.where(F.col("posicao") == 1).join(antigos, "chave", "left")

    campos = StructType(
        [
            StructField(c.name, StringType())
            for c in tabela.columns
            if c.name not in ("id", "registro_id")
        ]
    )
    novos = (
        primeiros.where(F.col("dono_antigo").isNull())
        .withColumn("campos", F.from_json("dados", campos))
        .select("registro_id", "campos.*")
    ).localCheckpoint()

    def duplicado(dono: str) -> Any:
        exemplo = motivo_duplicado(conjunto, "{chave}", 0)
        antes, depois = exemplo.split("{chave}")
        return F.concat(
            F.lit(antes),
            F.col("chave"),
            F.lit(depois.removesuffix("0")),
            F.col(dono).cast("string"),
        )

    rejeitados = (
        classificados.where(F.col("motivo").isNotNull())
        .select("registro_id", "motivo")
        .unionByName(
            validos.where(F.col("posicao") > 1).select(
                "registro_id", duplicado("dono").alias("motivo")
            )
        )
        .unionByName(
            primeiros.where(F.col("dono_antigo").isNotNull()).select(
                "registro_id", duplicado("dono_antigo").alias("motivo")
            )
        )
        .withColumn("conjunto", F.lit(conjunto.nome))
    ).localCheckpoint()
    return novos, rejeitados

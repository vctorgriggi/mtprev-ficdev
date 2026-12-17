FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /uvx /bin/

# Java do executor do Spark.
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-21-jre-headless \
    && rm -rf /var/lib/apt/lists/*

# O executor do Beam para o Spark 4, com o Spark 4.0.2 dentro (397 MB).
ADD --checksum=sha256:b04246cd42cf8881e7ee27ece7371a6ee73a60ec0c53cd28386ea3aa44f31785 \
    https://repo1.maven.org/maven2/org/apache/beam/beam-runners-spark-4-job-server/2.78.0/beam-runners-spark-4-job-server-2.78.0.jar \
    /opt/jars/beam-spark.jar

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_NO_CACHE=1 \
    PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    BEAM_SPARK_JAR=/opt/jars/beam-spark.jar

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
# O DirectRunner baixa o próprio executor na primeira vez: aqui, para o job não depender da rede.
RUN python -c "import apache_beam as b; p = b.Pipeline('DirectRunner'); p | b.Create([1]); p.run().wait_until_finish()"
COPY . .

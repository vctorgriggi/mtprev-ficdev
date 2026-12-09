"""indicadores na gold (RF07, trilha C)

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-09 15:00:00

Views só sobre a silver (e, para a qualidade dos dados, sobre a bronze que a originou). Contagens
somáveis, nunca taxas prontas: quem filtra soma os numeradores e os denominadores e só então
divide, para a taxa de um filtro não virar média de taxas.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ATENDIMENTOS_AGREGADOS = """
CREATE VIEW gold.atendimentos_agregados AS
SELECT
    date_trunc('month', data)::date AS mes,
    canal,
    meio_digital,
    assunto,
    CASE
        WHEN resolvido THEN 'resolvido'
        WHEN NOT resolvido THEN 'nao_resolvido'
        ELSE 'nao_informado'
    END AS situacao,
    count(*) AS atendimentos,
    count(avaliacao) AS avaliados,
    count(*) FILTER (WHERE avaliacao IN ('otimo', 'bom')) AS satisfeitos
FROM silver.atendimentos
GROUP BY 1, 2, 3, 4, 5
"""

# Pydantic escreve "Field required" para campo que faltou; o refino grava "duplicado: ..." para a
# chave repetida. Registro com campo faltando e outro erro conta como campo ausente.
QUALIDADE_DOS_DADOS = """
CREATE VIEW gold.qualidade_dos_dados AS
WITH recebidos AS (
    SELECT l.conjunto, count(*) AS n
    FROM bronze.registros r JOIN bronze.lotes l ON l.id = r.lote_id
    GROUP BY 1
),
recusas AS (
    SELECT
        conjunto,
        count(*) FILTER (WHERE motivo LIKE 'duplicado:%') AS duplicados,
        count(*) FILTER (
            WHERE motivo NOT LIKE 'duplicado:%' AND motivo LIKE '%Field required%'
        ) AS campo_ausente,
        count(*) FILTER (
            WHERE motivo NOT LIKE 'duplicado:%' AND motivo NOT LIKE '%Field required%'
        ) AS invalidos
    FROM silver.rejeitados
    GROUP BY 1
),
atendimentos AS (
    SELECT
        count(*) AS aceitos,
        count(*) FILTER (WHERE resolvido IS NULL) AS sem_resolucao,
        count(*) FILTER (WHERE avaliacao IS NULL) AS sem_avaliacao
    FROM silver.atendimentos
)
SELECT v.conjunto, v.ordem, v.medida, v.quantidade, v.denominador
FROM recebidos rb
LEFT JOIN recusas rc ON rc.conjunto = rb.conjunto
CROSS JOIN atendimentos a
CROSS JOIN LATERAL (VALUES
    (rb.conjunto, 1, 'recebidos', rb.n, rb.n),
    (rb.conjunto, 2, 'aceitos', a.aceitos, rb.n),
    (rb.conjunto, 3, 'recusados_duplicados', coalesce(rc.duplicados, 0), rb.n),
    (rb.conjunto, 4, 'recusados_campo_ausente', coalesce(rc.campo_ausente, 0), rb.n),
    (rb.conjunto, 5, 'recusados_invalidos', coalesce(rc.invalidos, 0), rb.n),
    (rb.conjunto, 6, 'aguardando_refino',
        rb.n - a.aceitos - coalesce(rc.duplicados + rc.campo_ausente + rc.invalidos, 0), rb.n),
    (rb.conjunto, 7, 'sem_resolucao_informada', a.sem_resolucao, a.aceitos),
    (rb.conjunto, 8, 'sem_avaliacao', a.sem_avaliacao, a.aceitos)
) AS v(conjunto, ordem, medida, quantidade, denominador)
WHERE rb.conjunto = 'atendimentos'
"""

VERSAO_DOS_DADOS = """
CREATE VIEW gold.versao_dos_dados AS
SELECT DISTINCT ON (conjunto)
    conjunto,
    count(*) OVER (PARTITION BY conjunto) AS lotes,
    left(sha256, 12) AS ultimo_lote,
    carregado_em AS ultima_carga_em
FROM bronze.lotes
ORDER BY conjunto, id DESC
"""

COMENTARIOS = {
    "atendimentos_agregados": {
        None: "Atendimentos da silver por mês, canal, meio, assunto e situação; somáveis.",
        "situacao": "resolvido, nao_resolvido ou nao_informado (o registro não diz).",
        "avaliados": "Denominador da satisfação: quem não avaliou fica fora.",
        "satisfeitos": "Avaliação ótimo ou bom.",
    },
    "qualidade_dos_dados": {
        None: "Do recebido na bronze ao aceito na silver: duplicados, ausentes e inválidos.",
        "denominador": "recebidos para as etapas do refino; aceitos para os campos nulos.",
    },
    "versao_dos_dados": {
        None: "Lotes carregados por conjunto; o relatório registra esta versão.",
    },
}


def upgrade() -> None:
    for sql in (ATENDIMENTOS_AGREGADOS, QUALIDADE_DOS_DADOS, VERSAO_DOS_DADOS):
        op.execute(sql)
    for view, colunas in COMENTARIOS.items():
        for coluna, texto in colunas.items():
            if coluna is None:
                op.execute(f"COMMENT ON VIEW gold.{view} IS '{texto}'")
            else:
                op.execute(f"COMMENT ON COLUMN gold.{view}.{coluna} IS '{texto}'")


def downgrade() -> None:
    for view in ("versao_dos_dados", "qualidade_dos_dados", "atendimentos_agregados"):
        op.execute(f"DROP VIEW gold.{view}")

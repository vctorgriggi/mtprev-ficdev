"""A mesma regra nos dois executores, com números conferidos à mão."""

from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pyarrow as pa
import pytest

from agregar import EXECUTORES, SILVER, agregar, gravar_silver, ler, taxa


def _linha(dia: date, canal: str, resolvido: bool | None, avaliacao: str | None) -> dict[str, Any]:
    return {
        "registro_id": 1,
        "identificador": "ATD-2026-000001",
        "data": dia,
        "canal": canal,
        "assunto": "ctc",
        "resolvido": resolvido,
        "avaliacao": avaliacao,
        "ano": dia.year,
    }


LINHAS = [
    _linha(date(2025, 12, 31), "telefone", None, None),
    _linha(date(2026, 1, 1), "telefone", True, "otimo"),
    _linha(date(2026, 1, 31), "telefone", True, "ruim"),
    _linha(date(2026, 1, 15), "telefone", False, "bom"),
    _linha(date(2026, 1, 15), "digital", None, "regular"),
]


@pytest.mark.parametrize("executor", EXECUTORES)
def test_agrega_por_mes_e_canal(tmp_path: Path, executor: str) -> None:
    gravar_silver([pa.RecordBatch.from_pylist(LINHAS, schema=SILVER)], tmp_path / "silver")
    assert {p.name for p in (tmp_path / "silver").iterdir()} == {"ano=2025", "ano=2026"}

    # Duas vezes: a segunda troca a saída, não soma.
    for _ in range(2):
        agregar(tmp_path / "silver", tmp_path / "gold", EXECUTORES[executor])

    obtido = [tuple(linha.values()) for linha in ler(tmp_path / "gold")]
    assert obtido == [
        (date(2025, 12, 1), "telefone", 1, 0, 0, None, 0, 0, None),
        (date(2026, 1, 1), "digital", 1, 0, 0, None, 1, 0, Decimal("0.0000")),
        (date(2026, 1, 1), "telefone", 3, 3, 2, Decimal("0.6667"), 3, 2, Decimal("0.6667")),
    ]


def test_taxa_arredonda_meio_para_cima_como_o_postgres() -> None:
    assert taxa(1, 20_000) == Decimal("0.0001")
    assert taxa(0, 0) is None

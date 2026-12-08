"""`nucleo` é regra pura. Importar algo fora da lista é decisão consciente: mude a lista no PR."""

import ast
from pathlib import Path

import plataforma.nucleo

PERMITIDOS = {
    "__future__",
    "collections",
    "dataclasses",
    "datetime",
    "decimal",
    "enum",
    "functools",
    "itertools",
    "math",
    "re",
    "typing",
    "unicodedata",
    "pydantic",
    "plataforma.contratos",
    "plataforma.nucleo",
}


def importacoes_proibidas(fonte: str) -> list[str]:
    modulos: list[str] = []
    for no in ast.walk(ast.parse(fonte)):
        if isinstance(no, ast.Import):
            modulos += [alias.name for alias in no.names]
        elif isinstance(no, ast.ImportFrom):
            modulos.append("." if no.level else no.module or "")
    return [m for m in modulos if not any(m == p or m.startswith(f"{p}.") for p in PERMITIDOS)]


def test_nucleo_so_importa_o_permitido() -> None:
    raiz = Path(plataforma.nucleo.__file__).parent
    violacoes = {
        str(arquivo.relative_to(raiz)): proibidas
        for arquivo in sorted(raiz.rglob("*.py"))
        if (proibidas := importacoes_proibidas(arquivo.read_text(encoding="utf-8")))
    }
    assert violacoes == {}


def test_detector_pega_banco_rede_e_import_relativo() -> None:
    fonte = (
        "import sqlalchemy\nfrom plataforma.persistencia import modelos\nfrom . import x\nimport os"
    )
    assert importacoes_proibidas(fonte) == ["sqlalchemy", "plataforma.persistencia", ".", "os"]
    assert importacoes_proibidas("from plataforma.contratos.enums import Perfil") == []

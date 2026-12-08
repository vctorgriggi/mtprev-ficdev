from alembic import command

from plataforma.api.exportar_openapi import DESTINO, gerar
from tests.conftest import config_alembic


def test_modelos_e_migracoes_batem() -> None:
    command.check(config_alembic())


def test_openapi_commitado_esta_atualizado() -> None:
    assert DESTINO.read_text(encoding="utf-8") == gerar(), (
        "rode: python -m plataforma.api.exportar_openapi"
    )

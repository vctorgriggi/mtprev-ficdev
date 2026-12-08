from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine

from plataforma.config import configuracao
from plataforma.contratos.camadas import CAMADAS
from plataforma.persistencia.modelos import Base

if context.config.config_file_name is not None:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)

# Quem chama pode apontar outro banco (os testes usam mtprev_teste).
url = context.config.get_main_option("sqlalchemy.url") or configuracao().database_url


def _incluir(nome: str | None, tipo: str, _pais: object) -> bool:
    # Só o schema padrão (None) e os das camadas; o que mais houver no banco não é nosso.
    if tipo == "schema":
        return nome is None or nome in CAMADAS
    return True


# psycopg 3 serve aos dois modos; a migração roda síncrona.
with create_engine(url).connect() as conexao:
    context.configure(
        connection=conexao,
        target_metadata=Base.metadata,
        compare_type=True,
        include_schemas=True,
        include_name=_incluir,
    )
    with context.begin_transaction():
        context.run_migrations()

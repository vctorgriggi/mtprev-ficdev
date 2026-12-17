import os

# Antes de importar a plataforma: a configuração é lida uma vez e fica em cache.
URL_TESTE = os.environ.get(
    "DATABASE_URL_TESTE", "postgresql+psycopg://mtprev:mtprev@localhost:55432/mtprev_teste"
)
assert URL_TESTE.rsplit("/", 1)[-1].endswith("_teste"), (
    "os testes apagam dados: só no banco *_teste"
)
os.environ["DATABASE_URL"] = URL_TESTE

from collections.abc import AsyncIterator, Awaitable, Callable, Iterator  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from plataforma.api.app import criar_app  # noqa: E402
from plataforma.api.dependencias import (  # noqa: E402
    obter_armazenamento,
    obter_cota_de_pedidos,
    obter_fila,
)
from plataforma.aplicacao.autenticacao import gravar_usuario  # noqa: E402
from plataforma.armazenamento import ArmazenamentoLocal  # noqa: E402
from plataforma.contratos.enums import Perfil  # noqa: E402
from plataforma.persistencia.sessao import fabrica_sessoes  # noqa: E402

BACKEND = Path(__file__).resolve().parents[1]


def config_alembic() -> Config:
    config = Config(BACKEND / "alembic.ini")
    config.set_main_option("sqlalchemy.url", URL_TESTE)
    return config


@pytest.fixture(scope="session", autouse=True)
def banco_migrado() -> Iterator[None]:
    config = config_alembic()
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    yield


class FilaFalsa:
    def __init__(self) -> None:
        self.protocolos: list[str] = []
        self.rodadas: list[int] = []
        self.entregas: list[str] = []
        self.acervo: list[tuple[str, bool]] = []
        self.avisos: list[str] = []

    async def processar(self, protocolo: str, rodada: int) -> None:
        self.protocolos.append(protocolo)
        self.rodadas.append(rodada)

    async def entregar(self, protocolo: str, rodada: int) -> None:
        self.entregas.append(protocolo)

    async def avisar(self, protocolo: str, rodada: int) -> None:
        self.avisos.append(protocolo)

    async def atualizar_acervo(self, identificador: str, coletar: bool, pedido: int) -> None:
        self.acervo.append((identificador, coletar))


@pytest.fixture
async def sessao() -> AsyncIterator[AsyncSession]:
    async with fabrica_sessoes()() as s:
        yield s
        tabelas = (
            "historico_situacao, arquivos, complementacoes, dicionarios_resposta, solicitacoes, "
            "extracoes_anexo, "
            "audios_resposta, avaliacoes_atendimento, "
            "sessoes_segurado, contas_segurado, segurados, sessoes, usuarios, tentativas_falhas, "
            "acervo_eventos, acervo_trechos, acervo_documentos, auditoria, "
            "relatorios_revisoes, relatorios_versoes, relatorios, "
            "silver.atendimentos, silver.solicitacoes, silver.pedidos, silver.rpps_segurados, "
            "silver.rejeitados, "
            "bronze.registros, bronze.lotes"
        )
        await s.execute(text(f"TRUNCATE {tabelas}"))
        await s.commit()


@pytest.fixture
def fila() -> FilaFalsa:
    return FilaFalsa()


@pytest.fixture
def armazenamento(tmp_path: Path) -> ArmazenamentoLocal:
    return ArmazenamentoLocal(tmp_path / "anexos")


class CotaFalsa:
    def __init__(self) -> None:
        self.livre = True
        self.clientes: list[str] = []

    async def consumir(self, cliente: str) -> bool:
        self.clientes.append(cliente)
        return self.livre


@pytest.fixture
def cota_de_pedidos() -> CotaFalsa:
    return CotaFalsa()


@pytest.fixture
def app(fila: FilaFalsa, armazenamento: ArmazenamentoLocal, cota_de_pedidos: CotaFalsa) -> FastAPI:
    """Sem o ciclo de vida: nada de Redis nem OpenAI; o teste sobrepõe o que precisar."""
    app = criar_app(ciclo=False)
    app.dependency_overrides[obter_fila] = lambda: fila
    app.dependency_overrides[obter_armazenamento] = lambda: armazenamento
    app.dependency_overrides[obter_cota_de_pedidos] = lambda: cota_de_pedidos
    return app


@pytest.fixture
async def cliente(sessao: AsyncSession, app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://teste") as c:
        yield c


SENHA_TESTE = "senha-de-teste-123"


@pytest.fixture
def entrar_como(
    cliente: AsyncClient, sessao: AsyncSession
) -> Callable[..., Awaitable[dict[str, str]]]:
    """Cria um usuário com o perfil, entra e devolve o cabeçalho com o token. O login é o do
    perfil; quando o teste precisa de duas pessoas do mesmo perfil, ele diz o da segunda."""

    async def entrar(perfil: Perfil, login: str | None = None) -> dict[str, str]:
        login = login or perfil.value
        await gravar_usuario(
            sessao, login=login, nome=f"Teste {login}", perfil=perfil, senha=SENHA_TESTE
        )
        r = await cliente.post("/autenticacao/entrar", json={"login": login, "senha": SENHA_TESTE})
        assert r.status_code == 200, r.text
        return {"authorization": f"Bearer {r.json()['token']}"}

    return entrar

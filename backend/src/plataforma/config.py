from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

_RAIZ_REPO = Path(__file__).resolve().parents[3]


Esforco = Literal["none", "low", "medium", "high"]


class Configuracao(BaseSettings):
    # `OPENAI_API_KEY=` vazia no .env, como no .env.example, vale como ausente: o compose a repassa
    # como texto vazio, e quem testa `is None` tentaria abrir o cliente sem chave.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_ignore_empty=True)

    database_url: str = "postgresql+psycopg://mtprev:mtprev@localhost:5432/mtprev"
    redis_url: str = "redis://localhost:6379/0"
    dominio_dir: Path = _RAIZ_REPO / "dominio" / "mtprev"
    avaliacao_dir: Path = _RAIZ_REPO / "dados" / "avaliacao"
    geradores_dir: Path = _RAIZ_REPO / "dados" / "geradores"
    arquivos_dir: Path = Path("/var/lib/mtprev/arquivos")
    openai_api_key: SecretStr | None = None
    modelo_agente: str = "gpt-6-luna"
    esforco_agente: Esforco | None = None
    # Por requisição ao modelo: sem limite, uma chamada travada segura o cidadão e o worker.
    tempo_limite_modelo_s: float = 60
    modelo_embedding: str = "text-embedding-3-large"
    # Leitura da resposta em voz. A OpenAI desliga o gpt-4o-mini-tts em 06/01/2027: a troca é aqui
    # e em `aplicacao/voz.py`, o resto não muda.
    modelo_voz: str = "gpt-4o-mini-tts"
    voz: str = "marin"
    # Chatbot público: perguntas por cliente na janela e no dia, somados todos os clientes.
    orientacao_por_cliente: int = 20
    orientacao_janela_s: int = 600
    orientacao_por_dia: int = 1000
    # Pedido do portal, sem login: cada um roda o agente.
    pedidos_por_cliente: int = 10
    pedidos_janela_s: int = 3600
    pedidos_por_dia: int = 300
    # Anexos de uma solicitação; o Next tem de aceitar o corpo (`next.config.ts`).
    anexo_max_bytes: int = 10 * 1024 * 1024
    anexos_por_solicitacao: int = 5


@lru_cache
def configuracao() -> Configuracao:
    return Configuracao()

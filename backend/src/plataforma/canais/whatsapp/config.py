"""Configuração do canal. Fica aqui, e não em `plataforma.config`, porque só o canal a usa e ele
só existe na demonstração: sem `EVOLUTION_URL`, `EVOLUTION_CHAVE` e `WHATSAPP_SEGREDO` o canal fica
desligado e a rota do webhook responde 404."""

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfigWhatsApp(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_ignore_empty=True)

    evolution_url: str | None = None
    evolution_chave: SecretStr | None = None
    evolution_instancia: str = "mtprev"
    # A Evolution não assina o webhook: o segredo vai num header que ela manda e a rota confere.
    whatsapp_segredo: SecretStr | None = None
    # Para onde a Evolution manda as mensagens, dentro da rede do Docker.
    whatsapp_url_webhook: str = "http://api:8000/canais/whatsapp"
    # Com o n8n no meio (infra/n8n), o texto vai a este webhook dele em vez de ir à Evolution.
    # Vazio, ou com o n8n fora do ar, vai direto.
    whatsapp_url_envio: str | None = None
    # Os links das mensagens apontam para o site público.
    whatsapp_url_site: str = "http://localhost:3000"
    # A conversa e o protocolo conferido valem por 30 min; o pedido de aviso, por 30 dias.
    whatsapp_memoria_s: int = 1800
    whatsapp_aviso_dias: int = 30
    whatsapp_por_numero: int = 20
    whatsapp_janela_s: int = 600
    whatsapp_por_dia: int = 1000
    # A mensagem de abertura vai a quem talvez nunca tenha falado com o número: o limite por
    # destino evita usar o site para importunar alguém, e o do dia protege a conta de bloqueio.
    whatsapp_aberturas_por_numero: int = 10
    whatsapp_aberturas_janela_s: int = 3600
    whatsapp_aberturas_por_dia: int = 150

    @property
    def ligado(self) -> bool:
        return bool(self.evolution_url and self.evolution_chave and self.whatsapp_segredo)


@lru_cache
def config_whatsapp() -> ConfigWhatsApp:
    return ConfigWhatsApp()

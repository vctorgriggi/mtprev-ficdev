from functools import lru_cache

import yaml

from plataforma.config import configuracao
from plataforma.contratos.simulacao import ParametrosAposentadoria


@lru_cache
def carregar_regras_aposentadoria() -> ParametrosAposentadoria:
    caminho = configuracao().dominio_dir / "regras" / "aposentadoria.yaml"
    return ParametrosAposentadoria.model_validate(
        yaml.safe_load(caminho.read_text(encoding="utf-8"))
    )

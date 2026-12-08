from functools import lru_cache

import yaml
from pydantic import BaseModel

from plataforma.config import configuracao
from plataforma.contratos.enums import CodigoServico
from plataforma.contratos.servico import ServicoCatalogo


class Catalogo(BaseModel):
    versao: int
    servicos: list[ServicoCatalogo]

    def por_codigo(self, codigo: CodigoServico) -> ServicoCatalogo | None:
        return next((s for s in self.servicos if s.codigo == codigo), None)


@lru_cache
def carregar_catalogo() -> Catalogo:
    caminho = configuracao().dominio_dir / "servicos" / "catalogo.yaml"
    return Catalogo.model_validate(yaml.safe_load(caminho.read_text(encoding="utf-8")))

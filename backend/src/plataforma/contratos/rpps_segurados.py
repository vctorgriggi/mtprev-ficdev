"""Segurados do RPPS do Estado de Mato Grosso, da avaliação atuarial anual (DRAA) que o Estado envia
ao Ministério da Previdência: API pública CADPREV, tabela DRAA_ESTATISTICA. Dado real e agregado:
cada linha é um grupo (exercício, plano, órgão, categoria) com a contagem por sexo, nunca uma
pessoa. O registro chega como a API o entrega; o contrato escolhe e traduz os campos que usa."""

import hashlib
import json
import re
import unicodedata
from datetime import date
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PlanoRpps(StrEnum):
    PREVIDENCIARIO = "previdenciario"
    FINANCEIRO = "financeiro"
    # Militares a partir de 2022: o Tesouro paga, e a massa saiu dos dois planos civis.
    MANTIDOS_PELO_TESOURO = "mantidos_pelo_tesouro"


class MassaRpps(StrEnum):
    CIVIL = "civil"
    MILITAR = "militar"


class GrupoSegurados(StrEnum):
    ATIVOS = "ativos"
    APOSENTADOS = "aposentados"
    PENSIONISTAS = "pensionistas"


# Civil: a população diz o grupo. "Servidores iminentes" são ativos perto de se aposentar.
_DA_POPULACAO = {
    "servidores": GrupoSegurados.ATIVOS,
    "servidores_iminentes": GrupoSegurados.ATIVOS,
    "aposentados": GrupoSegurados.APOSENTADOS,
    "pensionistas": GrupoSegurados.PENSIONISTAS,
}
# Militar: a população é sempre "militares", e o grupo vem na categoria.
_DA_CATEGORIA_MILITAR = {
    "militares_ativos": GrupoSegurados.ATIVOS,
    "militares_aposentados": GrupoSegurados.APOSENTADOS,
    "militares_pensionistas": GrupoSegurados.PENSIONISTAS,
}
# Campo da API → campo do contrato. O resto (médias, folha, regra de aposentadoria) fica na bronze.
_CAMPOS = {
    "dt_exercicio": "exercicio",
    "tp_plano": "plano",
    "tp_massa": "massa",
    "cnpj_orgao": "orgao_cnpj",
    "no_orgao": "orgao",
    "no_cat_populacao": "categoria",
}


# O andamento administrativo do envio muda sem mudar a massa: fora do identificador, ou a mesma
# linha entraria de novo na silver e o exercício contaria em dobro.
_FORA_DO_IDENTIFICADOR = {"te_situacao"}


def codigo(texto: str) -> str:
    """Texto da API em código: "Mantidos pelo Tesouro" → mantidos_pelo_tesouro."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", sem_acento.lower()).strip("_")


def _grupo(populacao: object, categoria: object) -> GrupoSegurados:
    if not isinstance(populacao, str) or not isinstance(categoria, str):
        raise ValueError("população ou categoria ausente")
    grupo = _DA_POPULACAO.get(codigo(populacao))
    if grupo is None and codigo(populacao) == "militares":
        grupo = _DA_CATEGORIA_MILITAR.get(codigo(categoria))
    if grupo is None:
        # Sem o valor recebido: o motivo vai para log e tela (camadas/silver.py).
        raise ValueError("população ou categoria fora da lista conhecida")
    return grupo


class RegistroRppsSegurados(BaseModel):
    # A API traz mais campos do que o conjunto usa; os que sobram ficam na bronze, como chegaram.
    model_config = ConfigDict(extra="ignore")

    identificador: str = Field(
        pattern=r"^[0-9a-f]{24}$", description="sha256 do registro da API, para achar repetição"
    )
    exercicio: int = Field(ge=2000, le=2100, description="Ano da avaliação atuarial")
    enviado_em: date = Field(description="Quando o Estado enviou o DRAA ao Ministério")
    plano: PlanoRpps
    massa: MassaRpps
    orgao_cnpj: str = Field(pattern=r"^\d{14}$")
    orgao: str = Field(min_length=1, max_length=200)
    grupo: GrupoSegurados
    categoria: str = Field(min_length=1, max_length=120)
    quantidade_masculina: int = Field(ge=0)
    quantidade_feminina: int = Field(ge=0)

    @model_validator(mode="before")
    @classmethod
    def _da_api(cls, bruto: Any) -> Any:
        if not isinstance(bruto, dict):
            return bruto
        # Duas linhas iguais da API são o mesmo grupo contado duas vezes; linhas que só diferem
        # na contagem são grupos distintos (a API não tem chave própria).
        massa = {k: v for k, v in bruto.items() if k not in _FORA_DO_IDENTIFICADOR}
        canonico = json.dumps(massa, sort_keys=True, ensure_ascii=False)
        dado: dict[str, Any] = {novo: bruto.get(velho) for velho, novo in _CAMPOS.items()}
        dado["identificador"] = hashlib.sha256(canonico.encode()).hexdigest()[:24]
        for campo in ("plano", "massa"):
            if isinstance(dado[campo], str):
                dado[campo] = codigo(dado[campo])
        envio = bruto.get("dt_envio")
        # "2026-03-24 11:46:10.243": só o dia interessa.
        dado["enviado_em"] = envio[:10] if isinstance(envio, str) else envio
        dado["grupo"] = _grupo(bruto.get("tp_populacao"), bruto.get("no_cat_populacao"))
        # Vazio é sexo sem ninguém no grupo (o grupo de militares só de homens vem com fem nulo).
        dado["quantidade_masculina"] = bruto.get("qt_grupo_masc") or 0
        dado["quantidade_feminina"] = bruto.get("qt_grupo_fem") or 0
        return dado

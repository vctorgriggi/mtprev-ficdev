from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError
from sqlalchemy import Select, exists, func, insert, select
from sqlalchemy.dialects.postgresql import insert as insert_pg
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.camadas.conjuntos import Conjunto
from plataforma.contratos.camadas import FormatoBruto
from plataforma.persistencia.modelos import (
    LoteBronzeModelo,
    RegistroBronzeModelo,
    RejeitadoModelo,
)


@dataclass(frozen=True)
class Refino:
    aceitos: int
    rejeitados: int


def _ler(contrato: type[BaseModel], conteudo: str, formato: FormatoBruto) -> BaseModel:
    match formato:
        case FormatoBruto.JSONL:
            return contrato.model_validate_json(conteudo)


def _motivo(erro: ValidationError) -> str:
    # Sem o valor recebido: o motivo vai para log e tela, e o valor pode ser dado pessoal.
    return "; ".join(
        f"{'.'.join(map(str, e['loc'])) or 'registro'}: {e['msg']}"
        for e in erro.errors(include_url=False, include_input=False)
    )


def classificar(
    conjunto: Conjunto, conteudo: str, formato: FormatoBruto
) -> tuple[dict[str, Any], None] | tuple[None, str]:
    """O registro bronze passado pelo contrato: os campos da silver, ou o motivo da rejeição. É a
    única regra de validação: o refino em Python e o job Spark chamam esta mesma função."""
    try:
        dado = _ler(conjunto.contrato, conteudo, formato)
    except ValidationError as e:
        return None, _motivo(e)
    return dado.model_dump(), None


def motivo_duplicado(conjunto: Conjunto, chave: Any, dono: int) -> str:
    return f"duplicado: {conjunto.chave} {chave} já veio no registro {dono}"


def pendentes(conjunto: Conjunto) -> Select[int, str, FormatoBruto]:
    """Registros bronze do conjunto que ainda não viraram linha silver nem rejeição."""
    silver = conjunto.silver
    return (
        select(RegistroBronzeModelo.id, RegistroBronzeModelo.conteudo, LoteBronzeModelo.formato)
        .join(LoteBronzeModelo)
        .where(LoteBronzeModelo.conjunto == conjunto.nome)
        .where(~exists().where(silver.registro_id == RegistroBronzeModelo.id))
        .where(~exists().where(RejeitadoModelo.registro_id == RegistroBronzeModelo.id))
    )


async def _duplicados(
    sessao: AsyncSession, conjunto: Conjunto, recusados: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """A rejeição de cada duplicado, apontando o registro que chegou antes com a mesma chave."""
    coluna = getattr(conjunto.silver, conjunto.chave)
    valores = [r[conjunto.chave] for r in recusados]
    consulta = select(coluna, conjunto.silver.registro_id).where(coluna.in_(valores))
    donos: dict[Any, int] = dict((await sessao.execute(consulta)).all())
    return [
        {
            "registro_id": r["registro_id"],
            "conjunto": conjunto.nome,
            "motivo": motivo_duplicado(conjunto, r[conjunto.chave], donos[r[conjunto.chave]]),
        }
        for r in recusados
    ]


async def refinar(sessao: AsyncSession, conjunto: Conjunto, tamanho: int = 1000) -> Refino:
    """Passa os registros bronze pendentes pelo contrato do conjunto, em blocos de `tamanho`, um
    commit por bloco: interrompido, recomeça de onde parou."""
    aceitos = rejeitados = 0
    while True:
        # Um refino por conjunto de cada vez: dois ao mesmo tempo classificariam o mesmo registro.
        await sessao.execute(select(func.pg_advisory_xact_lock(func.hashtext(conjunto.nome))))
        bloco = (
            await sessao.execute(
                pendentes(conjunto).order_by(RegistroBronzeModelo.id).limit(tamanho)
            )
        ).all()
        if not bloco:
            await sessao.commit()
            return Refino(aceitos=aceitos, rejeitados=rejeitados)

        validos: list[dict[str, Any]] = []
        recusas: list[dict[str, Any]] = []
        for registro_id, conteudo, formato in bloco:
            dados, motivo = classificar(conjunto, conteudo, formato)
            if dados is None:
                recusas.append(
                    {"registro_id": registro_id, "conjunto": conjunto.nome, "motivo": motivo}
                )
            else:
                validos.append({"registro_id": registro_id, **dados})

        if validos:
            # A chave repetida, no bloco ou de antes, não entra: o primeiro a chegar fica.
            inseridos = set(
                await sessao.scalars(
                    insert_pg(conjunto.silver)
                    .values(validos)
                    .on_conflict_do_nothing(index_elements=[conjunto.chave])
                    .returning(conjunto.silver.registro_id)
                )
            )
            aceitos += len(inseridos)
            repetidos = [v for v in validos if v["registro_id"] not in inseridos]
            if repetidos:
                recusas += await _duplicados(sessao, conjunto, repetidos)
        if recusas:
            await sessao.execute(insert(RejeitadoModelo), recusas)
            rejeitados += len(recusas)
        await sessao.commit()

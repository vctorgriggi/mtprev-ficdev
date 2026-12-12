from dataclasses import dataclass
from itertools import batched

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.camadas import bronze, silver
from plataforma.camadas.conjuntos import CONJUNTOS
from plataforma.geradores.atendimentos import gerar_atendimentos
from plataforma.geradores.parametros import Parametros
from plataforma.geradores.segurados import gerar_segurados, total
from plataforma.geradores.solicitacoes import gerar_solicitacoes
from plataforma.persistencia.modelos import SeguradoModelo

_POR_INSERT = 1000


@dataclass(frozen=True)
class Conjunto:
    lote: int
    novo: bool
    aceitos: int
    rejeitados: int


@dataclass(frozen=True)
class Semeadura:
    segurados_novos: int
    conjuntos: dict[str, Conjunto]


async def semear_segurados(sessao: AsyncSession, p: Parametros, escala: float = 1.0) -> int:
    """Grava a massa gerada; quem já está (mesma matrícula ou CPF) fica como está. Devolve
    quantos entraram."""
    ja_estao = await sessao.scalar(
        select(func.count()).where(SeguradoModelo.matricula.startswith(p.prefixo_matricula))
    )
    # Gerar 88 mil leva segundos: com a massa inteira no banco, a subida do compose não espera.
    if ja_estao == total(p, escala):
        return 0
    novos = 0
    for bloco in batched(gerar_segurados(p, escala), _POR_INSERT, strict=False):
        resultado = await sessao.execute(
            insert(SeguradoModelo)
            .values([s.model_dump() for s in bloco])
            .on_conflict_do_nothing()
            .returning(SeguradoModelo.id)
        )
        novos += len(resultado.all())
    await sessao.commit()
    return novos


async def _carregar(sessao: AsyncSession, nome: str, linhas: list[str], semente: int) -> Conjunto:
    conjunto = CONJUNTOS[nome]
    conteudo = "\n".join(linhas) + "\n"
    carga = await bronze.carregar(
        sessao, conjunto, f"gerador-{nome}-{semente}.jsonl", conteudo.encode()
    )
    refino = await silver.refinar(sessao, conjunto)
    return Conjunto(carga.lote_id, carga.novo, refino.aceitos, refino.rejeitados)


async def semear(sessao: AsyncSession, p: Parametros, escala: float = 1.0) -> Semeadura:
    """Segurados na base operacional; atendimentos e solicitações na bronze, refinados até a
    silver. Rodar de novo não duplica: a bronze reconhece o arquivo pelo sha, e a silver só refina
    o pendente."""
    novos = await semear_segurados(sessao, p, escala)
    conjuntos = {
        "atendimentos": await _carregar(
            sessao, "atendimentos", gerar_atendimentos(p, escala), p.semente
        ),
        "solicitacoes": await _carregar(
            sessao, "solicitacoes", gerar_solicitacoes(p, escala), p.semente
        ),
    }
    return Semeadura(novos, conjuntos)

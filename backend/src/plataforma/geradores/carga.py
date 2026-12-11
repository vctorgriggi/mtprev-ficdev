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
from plataforma.persistencia.modelos import SeguradoModelo

_POR_INSERT = 1000


@dataclass(frozen=True)
class Semeadura:
    segurados_novos: int
    atendimentos_lote: int
    atendimentos_novo: bool
    aceitos: int
    rejeitados: int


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


async def semear(sessao: AsyncSession, p: Parametros, escala: float = 1.0) -> Semeadura:
    """Segurados na base operacional; atendimentos na bronze e refinados até a silver. Rodar de
    novo não duplica: a bronze reconhece o arquivo pelo sha, e a silver só refina o pendente."""
    novos = await semear_segurados(sessao, p, escala)
    atendimentos = CONJUNTOS["atendimentos"]
    conteudo = "\n".join(gerar_atendimentos(p, escala)) + "\n"
    carga = await bronze.carregar(
        sessao, atendimentos, f"gerador-atendimentos-{p.semente}.jsonl", conteudo.encode()
    )
    refino = await silver.refinar(sessao, atendimentos)
    return Semeadura(novos, carga.lote_id, carga.novo, refino.aceitos, refino.rejeitados)

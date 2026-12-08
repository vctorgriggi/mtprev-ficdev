import hashlib
from dataclasses import dataclass

from sqlalchemy import insert, select
from sqlalchemy.dialects.postgresql import insert as insert_pg
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.camadas.conjuntos import Conjunto
from plataforma.contratos.camadas import FormatoBruto
from plataforma.persistencia.modelos import LoteBronzeModelo, RegistroBronzeModelo

_POR_INSERT = 5000


@dataclass(frozen=True)
class Carga:
    lote_id: int
    registros: int
    novo: bool


def _linhas(conteudo: bytes) -> list[tuple[int, str]]:
    """(número da linha no arquivo, texto); linha em branco não é registro."""
    # Só \n separa registro: `splitlines` também quebra em U+2028 e U+0085, que uma string JSON
    # pode trazer. O BOM de editor no começo do arquivo não é dado.
    texto = conteudo.decode("utf-8-sig")
    linhas = (linha.removesuffix("\r") for linha in texto.split("\n"))
    return [(n, linha) for n, linha in enumerate(linhas, start=1) if linha.strip()]


async def carregar(
    sessao: AsyncSession,
    conjunto: Conjunto,
    origem: str,
    conteudo: bytes,
    formato: FormatoBruto = FormatoBruto.JSONL,
) -> Carga:
    """Guarda o arquivo como chegou, uma linha por registro. Idempotente pelo sha do conteúdo:
    `origem` (o nome do arquivo) é só registro, não identidade."""
    sha = hashlib.sha256(conteudo).hexdigest()
    linhas = _linhas(conteudo)

    lote_id = await sessao.scalar(
        insert_pg(LoteBronzeModelo)
        .values(
            conjunto=conjunto.nome,
            origem=origem,
            formato=formato,
            sha256=sha,
            linhas=len(linhas),
        )
        # Duas cargas do mesmo arquivo ao mesmo tempo: a segunda não faz nada.
        .on_conflict_do_nothing(index_elements=["conjunto", "sha256"])
        .returning(LoteBronzeModelo.id)
    )
    if lote_id is None:
        existente = await sessao.scalar(
            select(LoteBronzeModelo).where(
                LoteBronzeModelo.conjunto == conjunto.nome, LoteBronzeModelo.sha256 == sha
            )
        )
        assert existente is not None
        return Carga(lote_id=existente.id, registros=existente.linhas, novo=False)

    for inicio in range(0, len(linhas), _POR_INSERT):
        await sessao.execute(
            insert(RegistroBronzeModelo),
            [
                {"lote_id": lote_id, "linha": n, "conteudo": texto}
                for n, texto in linhas[inicio : inicio + _POR_INSERT]
            ],
        )
    await sessao.commit()
    return Carga(lote_id=lote_id, registros=len(linhas), novo=True)

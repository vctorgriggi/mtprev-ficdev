"""Leitura dos anexos guardada pelo sha256 do original. Complementação, correção e nova
tentativa rodam o agente de novo, e sem isto cada rodada repetiria o OCR e a transcrição paga."""

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.ingestao.contratos import ResultadoExtracao
from plataforma.persistencia.modelos import ExtracaoAnexoModelo


async def guardada(sessao: AsyncSession, sha256: str, leitor: str) -> ResultadoExtracao | None:
    linha = await sessao.get(ExtracaoAnexoModelo, sha256)
    if linha is None or linha.leitor != leitor:
        return None
    return ResultadoExtracao.model_validate(linha.resultado)


async def guardar(sessao: AsyncSession, resultado: ResultadoExtracao, leitor: str) -> None:
    """Só a leitura que deu certo por inteiro: a falha pode ser passageira (a transcrição fora
    do ar, o OCR que caiu numa página)."""
    if not resultado.sucesso or resultado.parcial:
        return
    conteudo = resultado.model_dump(mode="json")
    await sessao.execute(
        insert(ExtracaoAnexoModelo)
        .values(sha256=resultado.arquivo_sha256, leitor=leitor, resultado=conteudo)
        .on_conflict_do_update(
            index_elements=[ExtracaoAnexoModelo.sha256],
            set_={"leitor": leitor, "resultado": conteudo},
        )
    )
    await sessao.commit()

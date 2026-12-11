"""Coletar e indexar um documento do manifesto: o mesmo passo na linha de comando e no worker.
Cada função devolve uma linha que diz o que aconteceu."""

import asyncio

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.acervo import coleta, extracao, indice
from plataforma.acervo.curadoria import Ajuste
from plataforma.acervo.embeddings import Embutidor
from plataforma.acervo.trechos import Parametros
from plataforma.contratos.acervo import DocumentoAcervo, SituacaoAcervo


async def coletar(
    sessao: AsyncSession, cliente: httpx.AsyncClient, doc: DocumentoAcervo, ajuste: Ajuste
) -> str:
    if ajuste.pendente:
        await indice.marcar(sessao, doc.identificador, SituacaoAcervo.PENDENTE, ajuste.pendente)
        return f"pendente  {ajuste.pendente}"
    try:
        coletado = await coleta.coletar(cliente, doc, ajuste)
    except coleta.Bloqueio as e:
        if coleta.localizar(doc, ajuste):
            return f"bloqueado ({e}); mantém o arquivo do volume"
        motivo = f"bloqueado: {e}; baixe no navegador e envie o arquivo"
        await indice.marcar(sessao, doc.identificador, SituacaoAcervo.PENDENTE, motivo)
        return f"BLOQUEADO  {e}  ({doc.url})"
    await indice.registrar_coleta(sessao, doc.identificador)
    return f"coletado  {coletado.caminho.name}"


async def indexar(
    sessao: AsyncSession,
    doc: DocumentoAcervo,
    ajuste: Ajuste,
    embutidor: Embutidor,
    parametros: Parametros,
) -> str:
    caminho = coleta.localizar(doc, ajuste)
    if ajuste.pendente or caminho is None:
        atual = await indice.registro(sessao, doc.identificador)
        motivo = ajuste.pendente or atual.motivo or "não coletado"
        await indice.marcar(sessao, doc.identificador, SituacaoAcervo.PENDENTE, motivo)
        return f"pendente  {motivo}"
    try:
        # O OCR leva segundos por página: fora do event loop do worker.
        paginas = await asyncio.to_thread(
            extracao.extrair, caminho, ajuste, extracao.leitor_local()
        )
    except extracao.RecorteFalhou as e:
        await indice.marcar(sessao, doc.identificador, SituacaoAcervo.PENDENTE, f"recorte: {e}")
        return f"pendente  recorte: {e}"
    if not paginas:
        await indice.marcar(sessao, doc.identificador, SituacaoAcervo.PENDENTE, "sem texto")
        return "pendente  sem texto extraído"
    mudou = await indice.indexar(sessao, doc, paginas, embutidor, parametros)
    atual = await indice.registro(sessao, doc.identificador)
    rotulo = "indexado" if mudou else "inalterado"
    return f"{rotulo}  {atual.paginas} páginas ou seções, {atual.trechos} trechos"

"""Pipeline do acervo: `python -m plataforma.acervo <comando>`, no contêiner da API.

coletar [IDS]           baixa do manifesto para o volume; o bloqueado fica pendente com o motivo
importar ID ARQUIVO     o arquivo que a pessoa baixou no navegador, no lugar do bloqueado
indexar [IDS]           extrai, divide, gera embeddings e grava; o que não mudou fica como está
buscar PERGUNTA [-k N]  os trechos mais próximos, com documento, versão e página
situacao                a situação de cada documento no índice
"""

import argparse
import asyncio
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.acervo import coleta, extracao, indice
from plataforma.acervo.curadoria import carregar_curadoria
from plataforma.acervo.embeddings import embutidor_configurado
from plataforma.acervo.manifesto import carregar_manifesto
from plataforma.acervo.trechos import Parametros
from plataforma.contratos.acervo import DocumentoAcervo, SituacaoAcervo
from plataforma.persistencia.modelos import AcervoDocumentoModelo
from plataforma.persistencia.sessao import fabrica_sessoes


def _documentos(ids: list[str]) -> list[DocumentoAcervo]:
    manifesto = carregar_manifesto()
    if not ids:
        return manifesto.documentos
    docs = [manifesto.por_id(i) for i in ids]
    faltam = [i for i, d in zip(ids, docs, strict=True) if d is None]
    if faltam:
        raise SystemExit(f"fora do manifesto: {', '.join(faltam)}")
    return [d for d in docs if d is not None]


async def coletar(sessao: AsyncSession, ids: list[str]) -> None:
    curadoria = carregar_curadoria()
    async with coleta.novo_cliente() as cliente:
        for doc in _documentos(ids):
            ajuste = curadoria.de(doc.identificador)
            if ajuste.pendente:
                await indice.marcar(
                    sessao, doc.identificador, SituacaoAcervo.PENDENTE, ajuste.pendente
                )
                print(f"{doc.identificador}  pendente  {ajuste.pendente}")
                continue
            try:
                coletado = await coleta.coletar(cliente, doc, ajuste)
            except coleta.Bloqueio as e:
                if coleta.localizar(doc.identificador):
                    print(f"{doc.identificador}  bloqueado ({e}); mantém o arquivo do volume")
                    continue
                motivo = f"bloqueado: {e}; baixe no navegador e use importar"
                await indice.marcar(sessao, doc.identificador, SituacaoAcervo.PENDENTE, motivo)
                print(f"{doc.identificador}  BLOQUEADO  {e}  ({doc.url})")
                continue
            await indice.registrar_coleta(sessao, doc.identificador)
            print(f"{doc.identificador}  coletado  {coletado.caminho.name}")


async def importar(sessao: AsyncSession, identificador: str, origem: Path) -> None:
    [doc] = _documentos([identificador])
    try:
        coletado = coleta.importar(doc, origem)
    except coleta.Bloqueio as e:
        raise SystemExit(f"{identificador}: o arquivo também é página de bloqueio ({e})") from e
    await indice.registrar_coleta(sessao, identificador)
    print(f"{identificador}  importado  {coletado.caminho.name}")


async def indexar(sessao: AsyncSession, ids: list[str], parametros: Parametros) -> None:
    curadoria = carregar_curadoria()
    embutidor = embutidor_configurado()
    for doc in _documentos(ids):
        ajuste = curadoria.de(doc.identificador)
        caminho = coleta.localizar(doc.identificador)
        if ajuste.pendente or caminho is None:
            atual = await indice.registro(sessao, doc.identificador)
            motivo = ajuste.pendente or atual.motivo or "não coletado"
            await indice.marcar(sessao, doc.identificador, SituacaoAcervo.PENDENTE, motivo)
            print(f"{doc.identificador}  pendente  {motivo}")
            continue
        try:
            paginas = extracao.extrair(caminho, ajuste)
        except extracao.RecorteFalhou as e:
            await indice.marcar(sessao, doc.identificador, SituacaoAcervo.PENDENTE, f"recorte: {e}")
            print(f"{doc.identificador}  pendente  recorte: {e}")
            continue
        if not paginas:
            await indice.marcar(sessao, doc.identificador, SituacaoAcervo.PENDENTE, "sem texto")
            print(f"{doc.identificador}  pendente  sem texto extraído")
            continue
        mudou = await indice.indexar(sessao, doc, paginas, embutidor, parametros)
        atual = await indice.registro(sessao, doc.identificador)
        rotulo = "indexado" if mudou else "inalterado"
        partes = f"{atual.paginas} páginas ou seções, {atual.trechos} trechos"
        print(f"{doc.identificador}  {rotulo}  {partes}")
    if not ids:
        for identificador in await indice.desautorizar_fora_do_manifesto(
            sessao, carregar_manifesto()
        ):
            print(f"{identificador}  desautorizado  saiu do manifesto")


async def buscar(sessao: AsyncSession, pergunta: str, k: int) -> None:
    achados = await indice.buscar(
        sessao, embutidor_configurado(), carregar_manifesto(), pergunta, k
    )
    for a in achados:
        print(f"\n[{a.distancia:.3f}] {a.documento_id} ({a.lugar}) — {a.titulo}")
        print(a.texto)


async def situacao(sessao: AsyncSession) -> None:
    docs = (
        await sessao.scalars(
            select(AcervoDocumentoModelo).order_by(AcervoDocumentoModelo.identificador)
        )
    ).all()
    for d in docs:
        print(f"{d.identificador}  {d.situacao:<13} {d.trechos:>4} trechos  {d.motivo or ''}")


def main() -> None:
    raiz = argparse.ArgumentParser(prog="python -m plataforma.acervo", description=__doc__)
    comandos = raiz.add_subparsers(dest="comando", required=True)
    c = comandos.add_parser("coletar")
    c.add_argument("ids", nargs="*")
    c = comandos.add_parser("importar")
    c.add_argument("id")
    c.add_argument("arquivo", type=Path)
    c = comandos.add_parser("indexar")
    c.add_argument("ids", nargs="*")
    c.add_argument("--tamanho", type=int, default=Parametros.tamanho)
    c.add_argument("--sobreposicao", type=int, default=Parametros.sobreposicao)
    c = comandos.add_parser("buscar")
    c.add_argument("pergunta")
    c.add_argument("-k", type=int, default=5)
    comandos.add_parser("situacao")
    args = raiz.parse_args()

    async def rodar() -> None:
        async with fabrica_sessoes()() as sessao:
            match args.comando:
                case "coletar":
                    await coletar(sessao, args.ids)
                case "importar":
                    await importar(sessao, args.id, args.arquivo)
                case "indexar":
                    await indexar(sessao, args.ids, Parametros(args.tamanho, args.sobreposicao))
                case "buscar":
                    await buscar(sessao, args.pergunta, args.k)
                case "situacao":
                    await situacao(sessao)

    asyncio.run(rodar())


if __name__ == "__main__":
    main()

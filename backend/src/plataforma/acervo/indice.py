"""Índice do acervo no Postgres com pgvector: a situação de cada documento, os trechos e a busca.
A busca só devolve documento indexado, não suspenso, em vigor e que ainda está no manifesto."""

import hashlib
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.acervo.embeddings import Embutidor
from plataforma.acervo.extracao import Pagina
from plataforma.acervo.manifesto import Manifesto, carregar_manifesto, hoje
from plataforma.acervo.trechos import Parametros, Trecho, dividir
from plataforma.contratos.acervo import DocumentoAcervo, SituacaoAcervo
from plataforma.persistencia.modelos import AcervoDocumentoModelo, AcervoTrechoModelo
from plataforma.persistencia.sessao import fabrica_sessoes


@dataclass(frozen=True)
class TrechoEncontrado:
    documento_id: str
    titulo: str
    versao: str | None
    pagina: int | None
    secao: str | None
    texto: str
    distancia: float

    @property
    def lugar(self) -> str:
        if self.pagina is not None:
            return f"p. {self.pagina}"
        return self.secao or "documento inteiro"


async def registro(sessao: AsyncSession, identificador: str) -> AcervoDocumentoModelo:
    atual = await sessao.scalar(
        select(AcervoDocumentoModelo).where(AcervoDocumentoModelo.identificador == identificador)
    )
    if atual is None:
        atual = AcervoDocumentoModelo(
            identificador=identificador, situacao=SituacaoAcervo.PENDENTE, paginas=0, trechos=0
        )
        sessao.add(atual)
    return atual


async def _limpar_trechos(sessao: AsyncSession, documento: AcervoDocumentoModelo) -> None:
    if documento.id is not None:
        await sessao.execute(
            delete(AcervoTrechoModelo).where(AcervoTrechoModelo.documento_id == documento.id)
        )
    documento.trechos = 0
    documento.paginas = 0
    documento.sha256_texto = None
    documento.indexado_em = None


async def marcar(
    sessao: AsyncSession, identificador: str, situacao: SituacaoAcervo, motivo: str
) -> None:
    """Tira o documento da busca: pendente ou desautorizado, com o motivo."""
    documento = await registro(sessao, identificador)
    await _limpar_trechos(sessao, documento)
    documento.situacao = situacao
    documento.motivo = motivo
    await sessao.commit()


async def registrar_coleta(sessao: AsyncSession, identificador: str) -> None:
    """Arquivo novo no volume. O indexado continua na busca até o próximo `indexar`, que só
    troca os trechos se o texto mudou."""
    documento = await registro(sessao, identificador)
    if documento.situacao is not SituacaoAcervo.INDEXADO:
        documento.situacao = SituacaoAcervo.COLETADO
        documento.motivo = None
    documento.coletado_em = datetime.now(UTC)
    await sessao.commit()


def _assinatura(paginas: list[Pagina]) -> str:
    texto = "\f".join(f"{p.numero}|{p.secao}|{p.texto}" for p in paginas)
    return hashlib.sha256(texto.encode()).hexdigest()


def texto_para_embutir(doc: DocumentoAcervo, t: Trecho) -> str:
    # O título e a seção entram no vetor para a pergunta achar o trecho que não os repete.
    return "\n".join(x for x in (doc.titulo, t.secao, t.texto) if x)


async def indexar(
    sessao: AsyncSession,
    doc: DocumentoAcervo,
    paginas: list[Pagina],
    embutidor: Embutidor,
    parametros: Parametros,
) -> bool:
    """Troca os trechos do documento pelos novos; False quando nada mudou desde o último índice."""
    documento = await registro(sessao, doc.identificador)
    assinatura = _assinatura(paginas)
    if (
        documento.situacao is SituacaoAcervo.INDEXADO
        and documento.sha256_texto == assinatura
        and documento.modelo_embedding == embutidor.modelo
        and documento.parametros == str(parametros)
    ):
        return False

    trechos = dividir(paginas, parametros)
    vetores = await embutidor([texto_para_embutir(doc, t) for t in trechos])
    await _limpar_trechos(sessao, documento)
    await sessao.flush()
    sessao.add_all(
        AcervoTrechoModelo(
            documento_id=documento.id,
            ordem=t.ordem,
            pagina=t.pagina,
            secao=t.secao,
            texto=t.texto,
            embedding=v,
        )
        for t, v in zip(trechos, vetores, strict=True)
    )
    documento.situacao = SituacaoAcervo.INDEXADO
    documento.motivo = None
    documento.sha256_texto = assinatura
    documento.paginas = len(paginas)
    documento.trechos = len(trechos)
    documento.modelo_embedding = embutidor.modelo
    documento.parametros = str(parametros)
    documento.indexado_em = datetime.now(UTC)
    await sessao.commit()
    return True


async def desautorizar_fora_do_manifesto(sessao: AsyncSession, manifesto: Manifesto) -> list[str]:
    ids = {d.identificador for d in manifesto.documentos}
    fora = (
        await sessao.scalars(
            select(AcervoDocumentoModelo).where(
                AcervoDocumentoModelo.identificador.not_in(ids),
                AcervoDocumentoModelo.situacao != SituacaoAcervo.DESAUTORIZADO,
            )
        )
    ).all()
    for documento in fora:
        await marcar(
            sessao, documento.identificador, SituacaoAcervo.DESAUTORIZADO, "saiu do manifesto"
        )
    return [d.identificador for d in fora]


async def buscar(
    sessao: AsyncSession, embutidor: Embutidor, manifesto: Manifesto, pergunta: str, k: int = 5
) -> list[TrechoEncontrado]:
    [vetor] = await embutidor([pergunta])
    dia = hoje()
    distancia = AcervoTrechoModelo.embedding.cosine_distance(vetor)
    linhas = await sessao.execute(
        select(AcervoTrechoModelo, AcervoDocumentoModelo.identificador, distancia)
        .join(AcervoDocumentoModelo)
        .where(
            AcervoDocumentoModelo.situacao == SituacaoAcervo.INDEXADO,
            AcervoDocumentoModelo.suspenso.is_(False),
            AcervoDocumentoModelo.modelo_embedding == embutidor.modelo,
            AcervoDocumentoModelo.identificador.in_(
                [d.identificador for d in manifesto.documentos if not d.fora_de_vigencia(dia)]
            ),
        )
        .order_by(distancia)
        .limit(k)
    )
    encontrados = []
    for trecho, identificador, d in linhas:
        doc = manifesto.por_id(identificador)
        assert doc is not None  # o filtro acima só deixa passar quem está no manifesto
        encontrados.append(
            TrechoEncontrado(
                documento_id=identificador,
                titulo=doc.titulo,
                versao=doc.versao,
                pagina=trecho.pagina,
                secao=trecho.secao,
                texto=trecho.texto,
                distancia=float(d),
            )
        )
    return encontrados


Buscador = Callable[[str], Awaitable[list[TrechoEncontrado]]]


def buscador_do_acervo(embutidor: Embutidor, k: int = 5) -> Buscador:
    """A busca com sessão própria, para a ferramenta do agente, que roda fora de requisição."""

    async def buscar_no_acervo(pergunta: str) -> list[TrechoEncontrado]:
        async with fabrica_sessoes()() as sessao:
            return await buscar(sessao, embutidor, carregar_manifesto(), pergunta, k)

    return buscar_no_acervo

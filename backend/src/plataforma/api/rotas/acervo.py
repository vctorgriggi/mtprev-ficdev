from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from plataforma.acervo.manifesto import hoje
from plataforma.api.dependencias import Sessao, exigir_perfil, obter_fila
from plataforma.api.esquemas import (
    DocumentoNoAcervo,
    EstadoNoIndice,
    EventoDoAcervo,
    FichaDoAcervo,
    PedidoDeAtualizacao,
    Suspensao,
)
from plataforma.api.fila import Fila
from plataforma.aplicacao import acervo
from plataforma.contratos.acervo import SituacaoAcervo
from plataforma.contratos.enums import Perfil
from plataforma.persistencia.modelos import AcervoEventoModelo, UsuarioModelo

roteador = APIRouter(prefix="/acervo", tags=["acervo"])

SoCurador = exigir_perfil(Perfil.CURADOR_ACERVO)
Curador = Annotated[UsuarioModelo, Depends(SoCurador)]
FilaDoWorker = Annotated[Fila, Depends(obter_fila)]

# O maior documento do acervo tem 8 MB; folga para a próxima edição.
ARQUIVO_MAX_BYTES = 30 * 1024 * 1024

_RESPOSTAS: dict[int | str, dict[str, Any]] = {
    404: {"description": "Fora do manifesto"},
    409: {"description": "Não cabe no estado do documento"},
}


def _documento(item: acervo.NoAcervo) -> DocumentoNoAcervo:
    r = item.registro
    estado = EstadoNoIndice(
        situacao=r.situacao if r else SituacaoAcervo.PENDENTE,
        motivo=r.motivo if r else "não coletado",
        paginas=r.paginas if r else 0,
        trechos=r.trechos if r else 0,
        suspenso=bool(r and r.suspenso),
        fora_de_vigencia=item.documento.fora_de_vigencia(hoje()),
        na_fila=item.na_fila,
        arquivo=item.arquivo,
        coletado_em=r.coletado_em if r else None,
        indexado_em=r.indexado_em if r else None,
    )
    return DocumentoNoAcervo(
        documento=item.documento,
        estado=estado,
        pendente_na_curadoria=item.ajuste.pendente,
        recorte=item.ajuste.recorte is not None,
        recebe_arquivo=item.ajuste.fonte is None,
    )


def _evento(e: AcervoEventoModelo) -> EventoDoAcervo:
    return EventoDoAcervo(
        acao=e.acao, detalhe=e.detalhe, autor=e.usuario.nome if e.usuario else None, em=e.em
    )


async def _ficha(sessao: Sessao, identificador: str) -> FichaDoAcervo:
    try:
        item, eventos = await acervo.ficha(sessao, identificador)
    except acervo.ForaDoManifesto:
        raise HTTPException(404, "documento fora do manifesto") from None
    return FichaDoAcervo(**_documento(item).model_dump(), eventos=[_evento(e) for e in eventos])


def _recusa(erro: Exception) -> HTTPException:
    if isinstance(erro, acervo.ForaDoManifesto):
        return HTTPException(404, "documento fora do manifesto")
    if isinstance(erro, acervo.ArquivoRecusado):
        return HTTPException(422, f"o arquivo não é o documento: {erro}")
    return HTTPException(409, str(erro))


@roteador.get("", dependencies=[Depends(SoCurador)])
async def listar_acervo(sessao: Sessao) -> list[DocumentoNoAcervo]:
    """Os documentos do manifesto, na ordem dele, com o estado de cada um no índice."""
    return [_documento(i) for i in await acervo.listar(sessao)]


@roteador.get("/{identificador}", dependencies=[Depends(SoCurador)], responses=_RESPOSTAS)
async def ficha_do_acervo(identificador: str, sessao: Sessao) -> FichaDoAcervo:
    return await _ficha(sessao, identificador)


@roteador.post("/{identificador}/suspensao", responses=_RESPOSTAS)
async def suspender_documento(
    identificador: str, suspensao: Suspensao, sessao: Sessao, curador: Curador
) -> FichaDoAcervo:
    """Tira o documento da busca do agente na hora, sem apagar o índice."""
    try:
        await acervo.suspender(sessao, identificador, curador, suspensao.motivo)
    except (acervo.ForaDoManifesto, acervo.Recusada) as erro:
        raise _recusa(erro) from None
    return await _ficha(sessao, identificador)


@roteador.delete("/{identificador}/suspensao", responses=_RESPOSTAS)
async def autorizar_documento(
    identificador: str, sessao: Sessao, curador: Curador
) -> FichaDoAcervo:
    """Devolve à busca o documento suspenso, com o índice que já tinha."""
    try:
        await acervo.autorizar(sessao, identificador, curador)
    except (acervo.ForaDoManifesto, acervo.Recusada) as erro:
        raise _recusa(erro) from None
    return await _ficha(sessao, identificador)


@roteador.post(
    "/{identificador}/atualizacao", status_code=status.HTTP_202_ACCEPTED, responses=_RESPOSTAS
)
async def atualizar_documento(
    identificador: str,
    pedido: PedidoDeAtualizacao,
    sessao: Sessao,
    curador: Curador,
    fila: FilaDoWorker,
) -> FichaDoAcervo:
    """Põe na fila do worker a coleta (se pedida) e a indexação. Texto igual ao já indexado não
    gera embeddings de novo."""
    try:
        evento = await acervo.pedir_atualizacao(
            sessao, identificador, curador, coletar=pedido.coletar
        )
    except (acervo.ForaDoManifesto, acervo.Recusada) as erro:
        raise _recusa(erro) from None
    await fila.atualizar_acervo(identificador, pedido.coletar, evento)
    return await _ficha(sessao, identificador)


@roteador.post(
    "/{identificador}/arquivo",
    status_code=status.HTTP_202_ACCEPTED,
    max_body_size=ARQUIVO_MAX_BYTES + 64 * 1024,
    form_limits={"max_files": 1, "max_fields": 1},
    responses={
        **_RESPOSTAS,
        413: {"description": f"Arquivo maior que {ARQUIVO_MAX_BYTES // 1024**2} MB"},
        422: {"description": "O arquivo não é o documento (bloqueio ou formato trocado)"},
    },
)
async def enviar_arquivo(
    identificador: str,
    arquivo: UploadFile,
    sessao: Sessao,
    curador: Curador,
    fila: FilaDoWorker,
) -> FichaDoAcervo:
    """O arquivo que a pessoa baixou no navegador quando a origem bloqueia a coleta: passa pelas
    mesmas conferências e vai para a fila de indexação."""
    conteudo = await arquivo.read(ARQUIVO_MAX_BYTES + 1)
    if len(conteudo) > ARQUIVO_MAX_BYTES:
        raise HTTPException(413, "arquivo maior que o limite do acervo")
    try:
        evento = await acervo.receber_arquivo(sessao, identificador, curador, conteudo)
    except (acervo.ForaDoManifesto, acervo.Recusada, acervo.ArquivoRecusado) as erro:
        raise _recusa(erro) from None
    await fila.atualizar_acervo(identificador, False, evento)
    return await _ficha(sessao, identificador)

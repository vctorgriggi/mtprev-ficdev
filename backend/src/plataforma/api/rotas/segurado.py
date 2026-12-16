"""Área do segurado: entrar com CPF e senha e cuidar dos próprios pedidos, sem o código de
acompanhamento. Pedido de outra pessoa responde como inexistente."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Header, HTTPException, Response, status

from plataforma.api.cota import Cota
from plataforma.api.dependencias import (
    Portador,
    SeguradoAtual,
    Sessao,
    obter_armazenamento,
    obter_cota_de_pedidos,
    obter_fila,
    obter_locutor,
)
from plataforma.api.esquemas import (
    AvaliacaoDoAtendimento,
    ComplementacaoDoSegurado,
    CredenciaisSegurado,
    MeuAndamento,
    MinhaSolicitacao,
    NovaAvaliacao,
    NovaSolicitacaoDoSegurado,
    SeguradoLogado,
    SessaoSeguradoAberta,
    SolicitacaoRegistrada,
)
from plataforma.api.fila import Fila
from plataforma.api.rotas.solicitacoes import (
    ARQUIVOS_NO_FORMULARIO,
    LIMITE_DO_CORPO,
    ErroDeAnexos,
    abrir_solicitacao,
    montar_andamento,
    registrar_complementacao,
)
from plataforma.aplicacao import avaliacoes, contas_segurado, limites, revisao, voz
from plataforma.aplicacao.voz import Locutor
from plataforma.armazenamento import Armazenamento
from plataforma.canais.whatsapp.rotas import EntradaWhatsApp, obter_aviso_de_abertura
from plataforma.contratos.enums import Canal
from plataforma.nucleo.estados import ETAPA_PUBLICA
from plataforma.persistencia.modelos import SolicitacaoModelo

log = logging.getLogger(__name__)

roteador = APIRouter(prefix="/segurado", tags=["segurado"])


@roteador.post("/entrar")
async def entrar(credenciais: CredenciaisSegurado, sessao: Sessao) -> SessaoSeguradoAberta:
    try:
        resultado = await contas_segurado.entrar(sessao, credenciais.cpf, credenciais.senha)
    except limites.MuitasTentativas:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "muitas tentativas; espere alguns minutos"
        ) from None
    if resultado is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "CPF ou senha incorretos")
    token, aberta = resultado
    return SessaoSeguradoAberta(
        token=token,
        expira_em=aberta.expira_em,
        segurado=SeguradoLogado.model_validate(aberta.conta.segurado),
    )


@roteador.get("/eu")
async def eu(segurado: SeguradoAtual) -> SeguradoLogado:
    return SeguradoLogado.model_validate(segurado)


@roteador.post("/sair", status_code=status.HTTP_204_NO_CONTENT)
async def sair(credencial: Portador, sessao: Sessao) -> None:
    if credencial is not None:
        await contas_segurado.sair(sessao, credencial.credentials)


@roteador.get("/solicitacoes")
async def minhas_solicitacoes(segurado: SeguradoAtual, sessao: Sessao) -> list[MinhaSolicitacao]:
    return [
        MinhaSolicitacao(
            protocolo=s.protocolo,
            servico_codigo=s.servico_codigo,
            etapa=ETAPA_PUBLICA[s.situacao],
            criada_em=s.criada_em,
            atualizada_em=s.atualizada_em,
        )
        for s in await contas_segurado.solicitacoes_do_segurado(sessao, segurado)
    ]


async def _minha(segurado: SeguradoAtual, sessao: Sessao, protocolo: str) -> SolicitacaoModelo:
    solicitacao = await contas_segurado.solicitacao_do_segurado(sessao, segurado, protocolo)
    if solicitacao is None:
        raise HTTPException(404, "solicitação não encontrada")
    return solicitacao


Minha = Annotated[SolicitacaoModelo, Depends(_minha)]


@roteador.get("/solicitacoes/{protocolo}")
async def minha_solicitacao(solicitacao: Minha, sessao: Sessao) -> MeuAndamento:
    andamento = await montar_andamento(sessao, solicitacao)
    avaliacao = await avaliacoes.avaliacao_de(sessao, solicitacao)
    return MeuAndamento(
        **andamento.model_dump(),
        avaliacao=AvaliacaoDoAtendimento.model_validate(avaliacao) if avaliacao else None,
    )


@roteador.post(
    "/solicitacoes/{protocolo}/avaliacao",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Ainda sem resposta entregue, ou já avaliada"}},
)
async def avaliar_atendimento(
    dados: NovaAvaliacao, solicitacao: Minha, sessao: Sessao
) -> AvaliacaoDoAtendimento:
    try:
        avaliacao = await avaliacoes.avaliar(sessao, solicitacao, dados.nota, dados.comentario)
    except avaliacoes.AvaliacaoRecusada:
        raise HTTPException(
            409, "só dá para avaliar uma vez, depois da resposta entregue"
        ) from None
    return AvaliacaoDoAtendimento.model_validate(avaliacao)


@roteador.get(
    "/solicitacoes/{protocolo}/resposta/audio",
    response_class=Response,
    responses={
        200: {"content": {"audio/mpeg": {}}, "description": "A resposta lida em voz"},
        503: {"description": "Voz indisponível; a resposta escrita continua valendo"},
    },
)
async def ouvir_resposta(
    solicitacao: Minha,
    sessao: Sessao,
    armazenamento: Annotated[Armazenamento, Depends(obter_armazenamento)],
    locutor: Annotated[Locutor, Depends(obter_locutor)],
) -> Response:
    """Só a resposta entregue; a primeira escuta gera o áudio, as outras leem o guardado."""
    dicionario = await revisao.ultimo_dicionario(sessao, solicitacao)
    resposta = dicionario.resposta_publica().resposta if dicionario else None
    if resposta is None:
        raise HTTPException(404, "a solicitação ainda não tem resposta")
    try:
        audio = await voz.audio_da_resposta(sessao, armazenamento, locutor, resposta)
    except Exception:
        # Voz da OpenAI fora do ar: a resposta escrita continua na página; o log guarda a causa.
        log.exception("audio da resposta: falha ao gerar")
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "áudio indisponível no momento"
        ) from None
    return Response(
        audio, media_type="audio/mpeg", headers={"cache-control": "private, max-age=3600"}
    )


@roteador.post(
    "/solicitacoes",
    status_code=status.HTTP_201_CREATED,
    max_body_size=LIMITE_DO_CORPO,
    form_limits={"max_files": ARQUIVOS_NO_FORMULARIO, "max_fields": 20},
    responses={
        422: {"model": ErroDeAnexos, "description": "Anexo recusado, com o motivo de cada um"},
        429: {"description": "Muitos pedidos do mesmo segurado, ou do dia"},
    },
)
async def nova_solicitacao(
    dados: Annotated[NovaSolicitacaoDoSegurado, Form(media_type="multipart/form-data")],
    segurado: SeguradoAtual,
    sessao: Sessao,
    fila: Annotated[Fila, Depends(obter_fila)],
    armazenamento: Annotated[Armazenamento, Depends(obter_armazenamento)],
    resposta: Response,
    cota: Annotated[Cota, Depends(obter_cota_de_pedidos)],
    avisos: Annotated[EntradaWhatsApp | None, Depends(obter_aviso_de_abertura)],
    chave_idempotencia: Annotated[str | None, Header(max_length=80)] = None,
) -> SolicitacaoRegistrada:
    # Cada pedido roda o agente, como o do portal: a conta é a do segurado, não a do endereço.
    if not await cota.consumir(f"segurado:{segurado.id}"):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "muitos pedidos em pouco tempo; tente mais tarde"
        )
    return await abrir_solicitacao(
        sessao,
        fila,
        armazenamento,
        resposta,
        servico=dados.servico,
        texto=dados.texto,
        canal=Canal.AREA_SEGURADO,
        segurado_id=segurado.id,
        whatsapp=dados.whatsapp,
        avisos=avisos,
        arquivos=dados.arquivos,
        chave_idempotencia=chave_idempotencia,
    )


@roteador.post(
    "/solicitacoes/{protocolo}/complementacao",
    status_code=status.HTTP_204_NO_CONTENT,
    max_body_size=LIMITE_DO_CORPO,
    form_limits={"max_files": ARQUIVOS_NO_FORMULARIO, "max_fields": 20},
    responses={
        422: {"model": ErroDeAnexos, "description": "Anexo recusado, com o motivo de cada um"}
    },
)
async def complementar(
    dados: Annotated[ComplementacaoDoSegurado, Form(media_type="multipart/form-data")],
    solicitacao: Minha,
    sessao: Sessao,
    fila: Annotated[Fila, Depends(obter_fila)],
    armazenamento: Annotated[Armazenamento, Depends(obter_armazenamento)],
) -> None:
    await registrar_complementacao(
        sessao, fila, armazenamento, solicitacao, dados.texto, dados.arquivos
    )

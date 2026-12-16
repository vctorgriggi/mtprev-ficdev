import asyncio
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import (
    APIRouter,
    Depends,
    Form,
    Header,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.exc import StaleDataError

from plataforma.api.cota import Cota
from plataforma.api.dependencias import (
    Sessao,
    exigir_perfil,
    obter_armazenamento,
    obter_cliente,
    obter_cota_de_pedidos,
    obter_fila,
)
from plataforma.api.esquemas import (
    AndamentoPublico,
    ConsultaAndamento,
    DecisaoRevisao,
    EdicaoMinuta,
    EtapaAndamento,
    NovaComplementacao,
    NovaSolicitacao,
    PaginaSolicitacoes,
    SolicitacaoDetalhe,
    SolicitacaoRegistrada,
    SolicitacaoResumo,
    SolicitanteDoPedido,
)
from plataforma.api.fila import Fila
from plataforma.aplicacao import anexos, limites, revisao, solicitacoes
from plataforma.aplicacao.catalogo import carregar_catalogo
from plataforma.armazenamento import Armazenamento
from plataforma.auditoria import consultas, passos, passos_publicos
from plataforma.auditoria.esquemas import ExecucaoDoAgente
from plataforma.canais.whatsapp.rotas import EntradaWhatsApp, obter_aviso_de_abertura
from plataforma.config import configuracao
from plataforma.contratos.anexos import AnexoRecusado, MotivoRecusa, RecusaDeAnexos
from plataforma.contratos.enums import Canal, CodigoServico, Perfil, SituacaoSolicitacao
from plataforma.nucleo.estados import ETAPA_PUBLICA, TransicaoInvalida, etapas_publicas
from plataforma.persistencia.modelos import ArquivoModelo, SolicitacaoModelo, UsuarioModelo

roteador = APIRouter(prefix="/solicitacoes", tags=["solicitacoes"])

# Quem trabalha a fila de solicitações individuais (plano do produto §2).
LEEM_SOLICITACOES = exigir_perfil(Perfil.ATENDENTE, Perfil.ANALISTA_BENEFICIOS, Perfil.AUDITOR)
SoAnalista = Annotated[UsuarioModelo, Depends(exigir_perfil(Perfil.ANALISTA_BENEFICIOS))]
# A tabela de transições decide qual decisão cada um pode tomar.
Revisor = Annotated[
    UsuarioModelo, Depends(exigir_perfil(Perfil.ATENDENTE, Perfil.ANALISTA_BENEFICIOS))
]


class ErroDeAnexos(BaseModel):
    detail: RecusaDeAnexos


async def receber_anexos(arquivos: list[UploadFile]) -> list[anexos.Anexo]:
    """Todos aceitos ou nenhum: com um arquivo recusado, nada é gravado e a resposta diz qual e
    por quê, para cada um."""
    cfg = configuracao()
    aceitos: list[anexos.Anexo] = []
    recusas: list[AnexoRecusado] = []
    for indice, arquivo in enumerate(arquivos):
        nome = anexos.nome_seguro(arquivo.filename or "")
        try:
            if indice >= cfg.anexos_por_solicitacao:
                raise anexos.Recusado(MotivoRecusa.MUITOS_ARQUIVOS)
            # Um byte além do limite basta para saber que passou: o resto nem é lido.
            conteudo = await arquivo.read(cfg.anexo_max_bytes + 1)
            aceitos.append(
                await asyncio.to_thread(anexos.validar, nome, conteudo, cfg.anexo_max_bytes)
            )
        except anexos.Recusado as recusa:
            recusas.append(AnexoRecusado(indice=indice, nome=nome, motivo=recusa.motivo))
    if recusas:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, RecusaDeAnexos(arquivos=recusas).model_dump()
        )
    return aceitos


async def abrir_solicitacao(
    sessao: AsyncSession,
    fila: Fila,
    armazenamento: Armazenamento,
    resposta: Response,
    *,
    servico: CodigoServico,
    texto: str,
    canal: Canal,
    arquivos: list[UploadFile],
    chave_idempotencia: str | None,
    cpf: str | None = None,
    segurado_id: int | None = None,
    whatsapp: str | None = None,
    avisos: EntradaWhatsApp | None = None,
) -> SolicitacaoRegistrada:
    """Grava os anexos, abre o pedido e o põe na fila; o reenvio com a mesma chave responde 200."""
    recebidos = await receber_anexos(arquivos)
    texto_limpo = texto.strip()
    tem_audio = any(a.tipo_mime.startswith("audio/") for a in recebidos)
    if not texto_limpo and not tem_audio:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "informe o texto ou envie um áudio explicando o pedido",
        )
    # O mesmo arquivo duas vezes é um anexo só: o original é endereçado pelo conteúdo.
    guardados: dict[str, anexos.AnexoGuardado] = {}
    for anexo in recebidos:
        guardado = await anexos.guardar(armazenamento, anexo)
        guardados.setdefault(guardado.sha256, guardado)
    solicitacao, criada, codigo = await solicitacoes.criar(
        sessao,
        servico=servico,
        texto=texto_limpo,
        canal=canal,
        cpf=cpf,
        segurado_id=segurado_id,
        chave_idempotencia=chave_idempotencia,
        anexos=list(guardados.values()),
    )
    if criada:
        await fila.processar(solicitacao.protocolo, solicitacoes.rodada(solicitacao))
    else:
        resposta.status_code = status.HTTP_200_OK
    avisado = False
    if whatsapp is not None and avisos is not None:
        # Na área o pedido se abre pelo login; o código dele não é mostrado em lugar nenhum.
        avisado = await avisos.avisar_abertura(
            solicitacao.protocolo, whatsapp, codigo if canal is Canal.PORTAL else None
        )
    return SolicitacaoRegistrada(
        protocolo=solicitacao.protocolo,
        situacao=solicitacao.situacao,
        criada_em=solicitacao.criada_em,
        codigo_acompanhamento=codigo,
        aviso_whatsapp=avisado,
    )


async def montar_andamento(
    sessao: AsyncSession, solicitacao: SolicitacaoModelo
) -> AndamentoPublico:
    """O que o solicitante vê do pedido, pelo código ou pela área logada."""
    desde, ultima_e_dele = passos_publicos.rodada(
        [(h.de, h.para, h.em) for h in solicitacao.historico]
    )
    assistente = passos_publicos.montar(
        solicitacao.situacao,
        desde=desde,
        ultima_e_dele=ultima_e_dele,
        eventos=await consultas.trilha(sessao, protocolo=solicitacao.protocolo),
        tem_anexos=bool(solicitacao.arquivos),
        servicos={s.codigo.value: s.nome for s in carregar_catalogo().servicos},
    )
    andamento = AndamentoPublico(
        protocolo=solicitacao.protocolo,
        servico_codigo=solicitacao.servico_codigo,
        etapa=ETAPA_PUBLICA[solicitacao.situacao],
        criada_em=solicitacao.criada_em,
        etapas=[
            EtapaAndamento(etapa=etapa, em=em)
            for etapa, em in etapas_publicas((h.para, h.em) for h in solicitacao.historico)
        ],
        assistente=assistente,
    )
    dicionario = await revisao.ultimo_dicionario(sessao, solicitacao)
    if dicionario is None:
        return andamento
    publica = dicionario.resposta_publica()
    return andamento.model_copy(
        update={
            "resposta": publica.resposta,
            "fontes": publica.fontes,
            "pendencias": publica.pendencias,
        }
    )


async def registrar_complementacao(
    sessao: AsyncSession,
    fila: Fila,
    armazenamento: Armazenamento,
    solicitacao: SolicitacaoModelo,
    texto: str,
    arquivos: list[UploadFile],
) -> None:
    """Grava a resposta às pendências e devolve o pedido ao agente numa rodada nova."""
    if solicitacao.situacao is not SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO:
        raise HTTPException(409, "o pedido não está esperando complementação")
    recebidos = await receber_anexos(arquivos)
    guardados = [await anexos.guardar(armazenamento, a) for a in recebidos]
    dicionario = await revisao.ultimo_dicionario(sessao, solicitacao)
    try:
        await solicitacoes.complementar(
            sessao,
            solicitacao,
            texto=texto,
            pendencias=dicionario.resposta_publica().pendencias if dicionario else [],
            anexos=guardados,
        )
    except solicitacoes.ForaDaComplementacao, StaleDataError:
        # Duas complementações ao mesmo tempo: a segunda chega com o pedido já em processamento.
        raise HTTPException(409, "o pedido não está esperando complementação") from None
    await fila.processar(solicitacao.protocolo, solicitacoes.rodada(solicitacao))


# O Starlette grava o corpo inteiro em arquivo temporário antes de a rota ver os anexos: o teto
# vem antes. Um pouco acima do permitido, para o excedente ser recusado arquivo a arquivo.
LIMITE_DO_CORPO = (configuracao().anexos_por_solicitacao + 1) * configuracao().anexo_max_bytes
# Pelo mesmo motivo, folga na contagem: quem manda arquivos a mais ouve quais passaram do limite,
# em vez de o formulário inteiro ser recusado sem explicação.
ARQUIVOS_NO_FORMULARIO = configuracao().anexos_por_solicitacao + 15


@roteador.post(
    "",
    status_code=status.HTTP_201_CREATED,
    max_body_size=LIMITE_DO_CORPO,
    form_limits={"max_files": ARQUIVOS_NO_FORMULARIO, "max_fields": 20},
    responses={
        422: {"model": ErroDeAnexos, "description": "Anexo recusado, com o motivo de cada um"},
        429: {"description": "Muitos pedidos do mesmo endereço, ou do dia"},
    },
)
async def criar_solicitacao(
    dados: Annotated[NovaSolicitacao, Form(media_type="multipart/form-data")],
    sessao: Sessao,
    fila: Annotated[Fila, Depends(obter_fila)],
    armazenamento: Annotated[Armazenamento, Depends(obter_armazenamento)],
    resposta: Response,
    cota: Annotated[Cota, Depends(obter_cota_de_pedidos)],
    cliente: Annotated[str, Depends(obter_cliente)],
    avisos: Annotated[EntradaWhatsApp | None, Depends(obter_aviso_de_abertura)],
    chave_idempotencia: Annotated[str | None, Header(max_length=80)] = None,
) -> SolicitacaoRegistrada:
    if not await cota.consumir(cliente):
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
        canal=Canal.PORTAL,
        cpf=dados.cpf,
        whatsapp=dados.whatsapp,
        avisos=avisos,
        arquivos=dados.arquivos,
        chave_idempotencia=chave_idempotencia,
    )


@roteador.get("", dependencies=[Depends(LEEM_SOLICITACOES)])
async def listar_solicitacoes(
    sessao: Sessao,
    situacao: SituacaoSolicitacao | None = None,
    servico: CodigoServico | None = None,
    em_aberto: Annotated[bool, Query(description="Só as que ainda não foram respondidas")] = False,
    protocolo: Annotated[
        str | None, Query(min_length=1, max_length=20, description="Parte do protocolo")
    ] = None,
    ordem: Literal["mais_antigas", "mais_recentes"] = "mais_antigas",
    pagina: Annotated[int, Query(ge=1)] = 1,
    por_pagina: Annotated[int, Query(ge=1, le=100)] = 25,
) -> PaginaSolicitacoes:
    """A fila. Por padrão, da mais antiga para a mais nova: o prazo corre desde a abertura, e
    quem espera há mais tempo vem primeiro."""
    filtros = []
    if situacao is not None:
        filtros.append(SolicitacaoModelo.situacao == situacao)
    if em_aberto:
        filtros.append(SolicitacaoModelo.situacao != SituacaoSolicitacao.RESPONDIDA)
    if servico is not None:
        filtros.append(SolicitacaoModelo.servico_codigo == servico)
    if protocolo is not None:
        filtros.append(
            SolicitacaoModelo.protocolo.contains(protocolo.strip().upper(), autoescape=True)
        )
    total = await sessao.scalar(select(func.count()).select_from(SolicitacaoModelo).where(*filtros))
    criterio = (
        (SolicitacaoModelo.criada_em.asc(), SolicitacaoModelo.id.asc())
        if ordem == "mais_antigas"
        else (SolicitacaoModelo.criada_em.desc(), SolicitacaoModelo.id.desc())
    )
    linhas = await sessao.scalars(
        select(SolicitacaoModelo)
        .where(*filtros)
        .order_by(*criterio)
        .offset((pagina - 1) * por_pagina)
        .limit(por_pagina)
    )
    return PaginaSolicitacoes(
        itens=[SolicitacaoResumo.model_validate(s) for s in linhas], total=total or 0
    )


# POST: o código vai no corpo, não na URL, que acaba em log.
@roteador.post("/andamento")
async def consultar_andamento(consulta: ConsultaAndamento, sessao: Sessao) -> AndamentoPublico:
    try:
        solicitacao = await solicitacoes.consultar_andamento(
            sessao, consulta.protocolo, consulta.codigo
        )
    except limites.MuitasTentativas:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "muitas tentativas; espere alguns minutos"
        ) from None
    if solicitacao is None:
        raise HTTPException(404, "protocolo ou código não conferem")
    return await montar_andamento(sessao, solicitacao)


@roteador.post(
    "/complementacao",
    status_code=status.HTTP_204_NO_CONTENT,
    max_body_size=LIMITE_DO_CORPO,
    form_limits={"max_files": ARQUIVOS_NO_FORMULARIO, "max_fields": 20},
    responses={
        422: {"model": ErroDeAnexos, "description": "Anexo recusado, com o motivo de cada um"}
    },
)
async def complementar_solicitacao(
    dados: Annotated[NovaComplementacao, Form(media_type="multipart/form-data")],
    sessao: Sessao,
    fila: Annotated[Fila, Depends(obter_fila)],
    armazenamento: Annotated[Armazenamento, Depends(obter_armazenamento)],
) -> None:
    """O solicitante responde às pendências com protocolo e código; o agente refaz a minuta."""
    try:
        solicitacao = await solicitacoes.consultar_andamento(sessao, dados.protocolo, dados.codigo)
    except limites.MuitasTentativas:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "muitas tentativas; espere alguns minutos"
        ) from None
    if solicitacao is None:
        raise HTTPException(404, "protocolo ou código não conferem")
    await registrar_complementacao(
        sessao, fila, armazenamento, solicitacao, dados.texto, dados.arquivos
    )


async def detalhar(sessao: AsyncSession, solicitacao: SolicitacaoModelo) -> SolicitacaoDetalhe:
    detalhe = SolicitacaoDetalhe.model_validate(solicitacao)
    detalhe.dicionario = await revisao.ultimo_dicionario(sessao, solicitacao)
    detalhe.autores_da_minuta = await revisao.autores_da_minuta(sessao, solicitacao)
    quem = await solicitacoes.solicitante(sessao, solicitacao)
    detalhe.solicitante = SolicitanteDoPedido.model_validate(quem) if quem else None
    return detalhe


@roteador.get("/{protocolo}", dependencies=[Depends(LEEM_SOLICITACOES)])
async def obter_solicitacao(protocolo: str, sessao: Sessao) -> SolicitacaoDetalhe:
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None:
        raise HTTPException(404, "protocolo não encontrado")
    return await detalhar(sessao, solicitacao)


@roteador.get("/{protocolo}/agente", dependencies=[Depends(LEEM_SOLICITACOES)])
async def acompanhar_agente(protocolo: str, sessao: Sessao) -> ExecucaoDoAgente:
    """O agente trabalhando no pedido: os passos da última rodada, lidos da trilha. A ficha
    pergunta de novo enquanto `em_andamento`."""
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None:
        raise HTTPException(404, "protocolo não encontrado")
    entradas = [
        h.em for h in solicitacao.historico if h.para is SituacaoSolicitacao.EM_PROCESSAMENTO
    ]
    return passos.montar(
        solicitacao.situacao,
        desde=max(entradas) if entradas else None,
        eventos=await consultas.trilha(sessao, protocolo=protocolo),
        tem_anexos=bool(solicitacao.arquivos),
        servicos={s.codigo.value: s.nome for s in carregar_catalogo().servicos},
    )


@roteador.get(
    "/{protocolo}/arquivos/{arquivo_id}",
    dependencies=[Depends(LEEM_SOLICITACOES)],
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
)
async def baixar_arquivo(
    protocolo: str,
    arquivo_id: int,
    sessao: Sessao,
    armazenamento: Annotated[Armazenamento, Depends(obter_armazenamento)],
) -> Response:
    arquivo = await sessao.scalar(
        select(ArquivoModelo)
        .join(SolicitacaoModelo, SolicitacaoModelo.id == ArquivoModelo.solicitacao_id)
        .where(SolicitacaoModelo.protocolo == protocolo, ArquivoModelo.id == arquivo_id)
    )
    if arquivo is None:
        raise HTTPException(404, "anexo não encontrado")
    conteudo = await anexos.ler(armazenamento, arquivo.sha256)
    # O nome veio do cidadão: só em `filename*`, codificado, e sempre como download.
    return Response(
        conteudo,
        media_type=arquivo.tipo_mime,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(arquivo.nome_original)}",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@roteador.post("/{protocolo}/revisao", status_code=status.HTTP_204_NO_CONTENT)
async def revisar_minuta(
    protocolo: str,
    decisao: DecisaoRevisao,
    revisor: Revisor,
    sessao: Sessao,
    fila: Annotated[Fila, Depends(obter_fila)],
) -> None:
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None:
        raise HTTPException(404, "protocolo não encontrado")
    try:
        await revisao.revisar(
            sessao,
            solicitacao,
            revisor,
            decisao.decisao,
            decisao.justificativa,
            versao=decisao.versao,
            pendencias=decisao.pendencias,
        )
    except revisao.ForaDaRevisao:
        raise HTTPException(409, "a solicitação não está aguardando revisão") from None
    except revisao.SemMinuta:
        raise HTTPException(409, "não há minuta para aprovar") from None
    except revisao.AutorNaoAprova:
        raise HTTPException(409, "quem escreveu a minuta não a aprova") from None
    except revisao.VersaoDesatualizada:
        raise HTTPException(409, "há uma versão mais nova da minuta") from None
    except StaleDataError:
        raise HTTPException(409, "a solicitação mudou enquanto você revisava") from None
    except TransicaoInvalida:
        raise HTTPException(403, "seu perfil não toma essa decisão") from None
    if decisao.decisao == "aprovada":
        await fila.entregar(protocolo, solicitacoes.rodada(solicitacao))
    elif decisao.decisao == "em_correcao":
        await fila.processar(protocolo, solicitacoes.rodada(solicitacao))
    elif decisao.decisao == "aguardando_complementacao":
        await fila.avisar(protocolo, solicitacoes.rodada(solicitacao))


@roteador.post("/{protocolo}/reprocessamento", status_code=status.HTTP_204_NO_CONTENT)
async def reprocessar(
    protocolo: str,
    quem: Revisor,
    sessao: Sessao,
    fila: Annotated[Fila, Depends(obter_fila)],
) -> None:
    """Põe de volta na fila do agente o pedido que parou em erro de processamento."""
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None:
        raise HTTPException(404, "protocolo não encontrado")
    try:
        await solicitacoes.reprocessar(sessao, solicitacao, quem)
    except solicitacoes.ForaDoErro, StaleDataError:
        raise HTTPException(409, "a solicitação não está em erro de processamento") from None
    except TransicaoInvalida:
        raise HTTPException(403, "seu perfil não reprocessa solicitações") from None
    await fila.processar(protocolo, solicitacoes.rodada(solicitacao))


@roteador.put("/{protocolo}/minuta", status_code=status.HTTP_204_NO_CONTENT)
async def editar_minuta(
    protocolo: str, edicao: EdicaoMinuta, analista: SoAnalista, sessao: Sessao
) -> None:
    """Reescreve a minuta: nova versão do dicionário, que volta a precisar de aprovação."""
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None:
        raise HTTPException(404, "protocolo não encontrado")
    try:
        await revisao.editar_minuta(
            sessao, solicitacao, analista, versao=edicao.versao, texto=edicao.texto
        )
    except revisao.ForaDaRevisao:
        raise HTTPException(409, "a solicitação não está aguardando revisão") from None
    except revisao.SemMinuta:
        raise HTTPException(409, "o agente ainda não preparou o dicionário") from None
    except revisao.VersaoDesatualizada:
        raise HTTPException(409, "há uma versão mais nova da minuta") from None

"""O acervo no painel. O catálogo (os 12 campos) e a curadoria vêm de `dominio/`, revisados por PR;
daqui saem o estado de cada documento no índice e o que o curador fez: suspender, autorizar de
novo, enviar o arquivo que a origem bloqueia e pedir coleta ou indexação ao worker."""

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from plataforma.acervo import coleta, extracao, indice
from plataforma.acervo.curadoria import Ajuste, carregar_curadoria
from plataforma.acervo.manifesto import carregar_manifesto
from plataforma.contratos.acervo import AcaoAcervo, DocumentoAcervo, SituacaoAcervo
from plataforma.persistencia.modelos import (
    AcervoDocumentoModelo,
    AcervoEventoModelo,
    UsuarioModelo,
)

# Mais que o pior caso do worker: três tentativas de até `job_timeout` (5 min) e as esperas entre
# elas. Passado isso, o pedido é dado como perdido e o painel aceita outro.
PEDIDO_VALE = timedelta(minutes=20)


class ForaDoManifesto(Exception):
    pass


class Recusada(Exception):
    """A ação não cabe no estado do documento; a mensagem diz por quê."""


class ArquivoRecusado(Exception):
    """O arquivo enviado não é o documento: página de bloqueio, formato trocado ou sem texto."""


def na_fila(registro: AcervoDocumentoModelo | None) -> bool:
    pedido = registro.atualizacao_pedida_em if registro else None
    return pedido is not None and pedido > datetime.now(UTC) - PEDIDO_VALE


@dataclass(frozen=True)
class NoAcervo:
    documento: DocumentoAcervo
    ajuste: Ajuste
    # Nenhum enquanto o documento nunca passou pela coleta.
    registro: AcervoDocumentoModelo | None

    @property
    def na_fila(self) -> bool:
        return na_fila(self.registro)

    @property
    def arquivo(self) -> str | None:
        caminho = coleta.localizar(self.documento, self.ajuste)
        return caminho.name if caminho else None


async def listar(sessao: AsyncSession) -> list[NoAcervo]:
    registros = {r.identificador: r for r in await sessao.scalars(select(AcervoDocumentoModelo))}
    curadoria = carregar_curadoria()
    return [
        NoAcervo(d, curadoria.de(d.identificador), registros.get(d.identificador))
        for d in carregar_manifesto().documentos
    ]


async def _do_manifesto(sessao: AsyncSession, identificador: str) -> NoAcervo:
    documento = carregar_manifesto().por_id(identificador)
    if documento is None:
        raise ForaDoManifesto(identificador)
    registro = await sessao.scalar(
        select(AcervoDocumentoModelo).where(AcervoDocumentoModelo.identificador == identificador)
    )
    return NoAcervo(documento, carregar_curadoria().de(identificador), registro)


async def ficha(
    sessao: AsyncSession, identificador: str
) -> tuple[NoAcervo, list[AcervoEventoModelo]]:
    item = await _do_manifesto(sessao, identificador)
    if item.registro is None:
        return item, []
    eventos = await sessao.scalars(
        select(AcervoEventoModelo)
        .options(selectinload(AcervoEventoModelo.usuario))
        .where(AcervoEventoModelo.documento_id == item.registro.id)
        .order_by(AcervoEventoModelo.id.desc())
    )
    return item, list(eventos)


async def _travado(sessao: AsyncSession, identificador: str) -> AcervoDocumentoModelo:
    """O registro com a linha travada: dois cliques simultâneos não passam os dois. O registro
    nasce com `on_conflict`: no primeiro pedido de um documento, o segundo clique espera o
    primeiro em vez de esbarrar no `unique`."""
    await sessao.execute(
        insert(AcervoDocumentoModelo)
        .values(identificador=identificador, situacao=SituacaoAcervo.PENDENTE, paginas=0, trechos=0)
        .on_conflict_do_nothing(index_elements=[AcervoDocumentoModelo.identificador])
    )
    return (
        await sessao.execute(
            select(AcervoDocumentoModelo)
            .where(AcervoDocumentoModelo.identificador == identificador)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).scalar_one()


async def _registrar(
    sessao: AsyncSession,
    registro: AcervoDocumentoModelo,
    acao: AcaoAcervo,
    usuario: UsuarioModelo | None,
    detalhe: str | None = None,
) -> AcervoEventoModelo:
    evento = AcervoEventoModelo(
        documento_id=registro.id,
        acao=acao,
        detalhe=detalhe,
        usuario_id=usuario.id if usuario else None,
    )
    sessao.add(evento)
    await sessao.flush()
    return evento


async def suspender(
    sessao: AsyncSession, identificador: str, usuario: UsuarioModelo, motivo: str
) -> None:
    await _do_manifesto(sessao, identificador)
    registro = await _travado(sessao, identificador)
    if registro.suspenso:
        raise Recusada("o documento já está suspenso")
    registro.suspenso = True
    await _registrar(sessao, registro, AcaoAcervo.SUSPENDEU, usuario, motivo)
    await sessao.commit()


async def autorizar(sessao: AsyncSession, identificador: str, usuario: UsuarioModelo) -> None:
    await _do_manifesto(sessao, identificador)
    registro = await _travado(sessao, identificador)
    if not registro.suspenso:
        raise Recusada("o documento não está suspenso")
    registro.suspenso = False
    await _registrar(sessao, registro, AcaoAcervo.AUTORIZOU, usuario)
    await sessao.commit()


def _pode_atualizar(item: NoAcervo) -> None:
    if item.ajuste.pendente:
        raise Recusada(f"pendente na curadoria: {item.ajuste.pendente}")


async def pedir_atualizacao(
    sessao: AsyncSession, identificador: str, usuario: UsuarioModelo, *, coletar: bool
) -> int:
    """Marca o pedido e devolve o id do evento, que identifica o job na fila."""
    item = await _do_manifesto(sessao, identificador)
    _pode_atualizar(item)
    if not coletar and item.arquivo is None:
        raise Recusada("não há arquivo para indexar: colete da origem ou envie o arquivo")
    registro = await _travado(sessao, identificador)
    if na_fila(registro):
        raise Recusada("já há um pedido deste documento na fila")
    registro.atualizacao_pedida_em = datetime.now(UTC)
    acao = AcaoAcervo.PEDIU_COLETA if coletar else AcaoAcervo.PEDIU_INDEXACAO
    evento = await _registrar(sessao, registro, acao, usuario)
    await sessao.commit()
    return evento.id


async def receber_arquivo(
    sessao: AsyncSession, identificador: str, usuario: UsuarioModelo, conteudo: bytes
) -> int:
    """Grava o arquivo no lugar do que a coleta trouxe e pede a indexação; devolve o id do
    evento, como `pedir_atualizacao`."""
    item = await _do_manifesto(sessao, identificador)
    _pode_atualizar(item)
    if item.ajuste.fonte is not None:
        raise Recusada("o documento é montado pela API do portal, não por arquivo")
    # Extrai antes de trocar o arquivo: um PDF digitalizado aceito aqui faria o worker tirar da
    # busca os trechos do arquivo bom.
    try:
        tipo = coleta.conferir(conteudo, item.documento.formato)
        paginas = await asyncio.to_thread(
            extracao.extrair_conteudo, conteudo, tipo, item.ajuste, extracao.leitor_local()
        )
    except coleta.Bloqueio as e:
        raise ArquivoRecusado(str(e)) from None
    except extracao.Ilegivel as e:
        raise ArquivoRecusado(f"o PDF não abre: {e}") from None
    except extracao.RecorteFalhou as e:
        raise ArquivoRecusado(f"o recorte da curadoria não se aplica: {e}") from None
    if not paginas:
        raise ArquivoRecusado("o arquivo não tem texto extraível, nem pelo OCR")
    registro = await _travado(sessao, identificador)
    if na_fila(registro):
        raise Recusada("já há um pedido deste documento na fila")
    recebido = coleta.gravar(identificador, conteudo, tipo)
    registro.atualizacao_pedida_em = datetime.now(UTC)
    detalhe = f"{recebido.caminho.name}, sha256 {recebido.sha256}"
    evento = await _registrar(sessao, registro, AcaoAcervo.ENVIOU_ARQUIVO, usuario, detalhe)
    await indice.registrar_coleta(sessao, identificador)
    return evento.id


async def concluir_atualizacao(
    sessao: AsyncSession, identificador: str, resultado: str, *, falhou: bool = False
) -> None:
    """O worker terminou o pedido: libera o documento para o próximo e deixa o resultado na
    trilha."""
    registro = await indice.registro(sessao, identificador)
    await sessao.flush()
    registro.atualizacao_pedida_em = None
    acao = AcaoAcervo.FALHOU if falhou else AcaoAcervo.CONCLUIU
    await _registrar(sessao, registro, acao, None, resultado)
    await sessao.commit()

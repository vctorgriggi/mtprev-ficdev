"""Criação e transição de solicitações. Toda mudança de situação passa por `transicionar`."""

import hashlib
import hmac
import secrets
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from plataforma.aplicacao import limites
from plataforma.aplicacao.anexos import AnexoGuardado
from plataforma.contratos.enums import (
    Canal,
    CodigoServico,
    Perfil,
    SituacaoSolicitacao,
    TipoAtor,
)
from plataforma.nucleo.estados import validar_transicao
from plataforma.persistencia.modelos import (
    ArquivoModelo,
    ComplementacaoModelo,
    HistoricoSituacaoModelo,
    SeguradoModelo,
    SolicitacaoModelo,
    UsuarioModelo,
)

# Sem 0/O, 1/I: o código é lido em voz alta e digitado à mão. 32 símbolos, 8 posições: 40 bits.
_ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def gerar_codigo() -> str:
    codigo = "".join(secrets.choice(_ALFABETO) for _ in range(8))
    return f"{codigo[:4]}-{codigo[4:]}"


def _hash_codigo(codigo: str) -> str:
    normalizado = "".join(c for c in codigo.upper() if c.isalnum())
    return hashlib.sha256(normalizado.encode()).hexdigest()


def formatar_protocolo(ano: int, numero: int) -> str:
    return f"MTP-{ano}-{numero:06d}"


async def _novo_protocolo(sessao: AsyncSession) -> str:
    numero = (await sessao.execute(text("SELECT nextval('protocolo_seq')"))).scalar_one()
    return formatar_protocolo(datetime.now(UTC).year, numero)


@dataclass(frozen=True)
class Solicitante:
    cpf: str
    # Só o login da área do segurado verifica; o CPF digitado no portal é declaração.
    verificado: bool
    cadastro: SeguradoModelo | None


async def solicitante(sessao: AsyncSession, solicitacao: SolicitacaoModelo) -> Solicitante | None:
    """Quem fez o pedido, até onde o sistema sabe, para o servidor conferir no painel."""
    if solicitacao.segurado_id is not None:
        dono = await sessao.get(SeguradoModelo, solicitacao.segurado_id)
        if dono is not None:
            return Solicitante(dono.cpf, True, dono)
    if solicitacao.cpf_informado is None:
        return None
    cadastro = await sessao.scalar(
        select(SeguradoModelo).where(SeguradoModelo.cpf == solicitacao.cpf_informado)
    )
    return Solicitante(solicitacao.cpf_informado, False, cadastro)


async def buscar(sessao: AsyncSession, protocolo: str) -> SolicitacaoModelo | None:
    consulta = (
        select(SolicitacaoModelo)
        .where(SolicitacaoModelo.protocolo == protocolo)
        .options(
            selectinload(SolicitacaoModelo.historico),
            selectinload(SolicitacaoModelo.arquivos),
            selectinload(SolicitacaoModelo.complementacoes).selectinload(
                ComplementacaoModelo.arquivos
            ),
        )
    )
    return (await sessao.execute(consulta)).scalar_one_or_none()


async def _reaberta(sessao: AsyncSession, chave: str, codigo: str) -> SolicitacaoModelo | None:
    """A solicitação já aberta com esta chave, agora com o código novo; None se não há."""
    # Um UPDATE só, sem a trava otimista: reenvios simultâneos trocam o código, e vale o último.
    protocolo = (
        await sessao.execute(
            update(SolicitacaoModelo)
            .where(SolicitacaoModelo.chave_idempotencia == chave)
            .values(codigo_acompanhamento_hash=_hash_codigo(codigo))
            .returning(SolicitacaoModelo.protocolo)
        )
    ).scalar_one_or_none()
    await sessao.commit()
    return None if protocolo is None else await buscar(sessao, protocolo)


async def criar(
    sessao: AsyncSession,
    *,
    servico: CodigoServico,
    texto: str,
    canal: Canal,
    cpf: str | None,
    chave_idempotencia: str | None,
    anexos: Sequence[AnexoGuardado] = (),
    segurado_id: int | None = None,
) -> tuple[SolicitacaoModelo, bool, str]:
    """Devolve (solicitação, criada_agora, código de acompanhamento).

    Mesma chave de idempotência devolve a existente com um código novo: o banco só guarda o
    hash, e quem reenvia com a chave é quem abriu o pedido e talvez não tenha visto o código.
    """
    codigo = gerar_codigo()
    if chave_idempotencia is not None:
        existente = await _reaberta(sessao, chave_idempotencia, codigo)
        if existente is not None:
            return existente, False, codigo

    solicitacao = SolicitacaoModelo(
        protocolo=await _novo_protocolo(sessao),
        chave_idempotencia=chave_idempotencia,
        segurado_id=segurado_id,
        cpf_informado=cpf,
        servico_codigo=servico,
        situacao=SituacaoSolicitacao.RECEBIDA,
        canal=canal,
        texto_original=texto,
        codigo_acompanhamento_hash=_hash_codigo(codigo),
    )
    solicitacao.historico.append(
        HistoricoSituacaoModelo(
            de=None, para=SituacaoSolicitacao.RECEBIDA, ator_tipo=TipoAtor.SOLICITANTE
        )
    )
    # Na mesma transação: não sobra solicitação sem os anexos com que foi aberta.
    solicitacao.arquivos.extend(
        ArquivoModelo(
            sha256=a.sha256, nome_original=a.nome, tipo_mime=a.tipo_mime, tamanho_bytes=a.tamanho
        )
        for a in anexos
    )
    sessao.add(solicitacao)
    try:
        await sessao.commit()
    except IntegrityError:
        await sessao.rollback()
        # Corrida entre dois envios com a mesma chave: o segundo devolve o primeiro. Outra
        # violação não é reenvio e sobe como veio.
        existente = (
            await _reaberta(sessao, chave_idempotencia, codigo) if chave_idempotencia else None
        )
        if existente is None:
            raise
        return existente, False, codigo
    criada = await buscar(sessao, solicitacao.protocolo)
    assert criada is not None
    return criada, True, codigo


async def consultar_andamento(
    sessao: AsyncSession, protocolo: str, codigo: str
) -> SolicitacaoModelo | None:
    """A solicitação, se o código bate com o protocolo. Protocolo inexistente e código errado
    dão o mesmo None, e os dois contam para a trava do protocolo."""
    chave = f"andamento:{protocolo}"
    tentativa = await limites.tentar(sessao, chave)
    solicitacao = await buscar(sessao, protocolo)
    guardado = solicitacao.codigo_acompanhamento_hash if solicitacao else None
    if guardado is None or not hmac.compare_digest(guardado, _hash_codigo(codigo)):
        return None
    await limites.acertou(sessao, tentativa)
    return solicitacao


class ForaDaComplementacao(Exception):
    """O pedido não está esperando o solicitante."""


async def complementar(
    sessao: AsyncSession,
    solicitacao: SolicitacaoModelo,
    *,
    texto: str,
    pendencias: Sequence[str],
    anexos: Sequence[AnexoGuardado] = (),
) -> None:
    """Grava a complementação e devolve o pedido ao processamento, numa transação só."""
    if solicitacao.situacao is not SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO:
        raise ForaDaComplementacao
    complementacao = ComplementacaoModelo(texto=texto.strip(), pendencias=list(pendencias))
    # O arquivo que já veio antes não entra de novo: o anexo é o mesmo.
    ja_recebidos = {a.sha256 for a in solicitacao.arquivos}
    for a in anexos:
        if a.sha256 in ja_recebidos:
            continue
        ja_recebidos.add(a.sha256)
        arquivo = ArquivoModelo(
            sha256=a.sha256, nome_original=a.nome, tipo_mime=a.tipo_mime, tamanho_bytes=a.tamanho
        )
        solicitacao.arquivos.append(arquivo)
        complementacao.arquivos.append(arquivo)
    solicitacao.complementacoes.append(complementacao)
    await transicionar(
        sessao, solicitacao, SituacaoSolicitacao.EM_PROCESSAMENTO, ator=TipoAtor.SOLICITANTE
    )


class ForaDoErro(Exception):
    """O pedido não está em erro de processamento."""


async def reprocessar(
    sessao: AsyncSession, solicitacao: SolicitacaoModelo, quem: UsuarioModelo
) -> None:
    """Erro de processamento → em processamento, por quem faz a triagem. O worker retoma dali."""
    if solicitacao.situacao is not SituacaoSolicitacao.ERRO_PROCESSAMENTO:
        raise ForaDoErro
    await transicionar(
        sessao,
        solicitacao,
        SituacaoSolicitacao.EM_PROCESSAMENTO,
        ator=TipoAtor.HUMANO,
        ator_id=quem.login,
        perfil=quem.perfil,
    )


async def paradas(
    sessao: AsyncSession, situacoes: Iterable[SituacaoSolicitacao], *, antes_de: datetime
) -> Sequence[SolicitacaoModelo]:
    """As que estão numa dessas situações sem mudar desde `antes_de`, com o histórico."""
    consulta = (
        select(SolicitacaoModelo)
        .where(
            SolicitacaoModelo.situacao.in_(list(situacoes)),
            SolicitacaoModelo.atualizada_em < antes_de,
        )
        .options(selectinload(SolicitacaoModelo.historico))
    )
    return (await sessao.execute(consulta)).scalars().all()


def rodada(solicitacao: SolicitacaoModelo) -> int:
    """Quantas vezes alguém de fora do worker mexeu no pedido. O worker e o agente não mudam
    esse número: a varredura reenfileira com o mesmo id de job que talvez ainda esteja na fila,
    e o arq não cria o segundo. Abertura, complementação, correção e reprocessamento mudam."""
    de_fora = {TipoAtor.SOLICITANTE, TipoAtor.HUMANO}
    return sum(1 for h in solicitacao.historico if h.ator_tipo in de_fora)


async def transicionar(
    sessao: AsyncSession,
    solicitacao: SolicitacaoModelo,
    para: SituacaoSolicitacao,
    *,
    ator: TipoAtor,
    ator_id: str | None = None,
    perfil: Perfil | None = None,
    justificativa: str | None = None,
) -> None:
    registrar_transicao(
        solicitacao, para, ator=ator, ator_id=ator_id, perfil=perfil, justificativa=justificativa
    )
    await sessao.commit()


def registrar_transicao(
    solicitacao: SolicitacaoModelo,
    para: SituacaoSolicitacao,
    *,
    ator: TipoAtor,
    ator_id: str | None = None,
    perfil: Perfil | None = None,
    justificativa: str | None = None,
) -> None:
    """Como `transicionar`, sem confirmar: para duas transições na mesma transação."""
    validar_transicao(solicitacao.situacao, para, ator, perfil, justificativa)
    solicitacao.historico.append(
        HistoricoSituacaoModelo(
            de=solicitacao.situacao,
            para=para,
            ator_tipo=ator,
            ator_id=ator_id,
            perfil=perfil,
            justificativa=justificativa,
        )
    )
    solicitacao.situacao = para

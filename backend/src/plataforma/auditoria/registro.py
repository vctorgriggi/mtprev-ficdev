"""Como uma etapa entra na trilha de auditoria.

A auditoria registra; não decide. Retentativas (3, no worker), tempo limite do modelo e
idempotência da entrega já existem nos donos delas: aqui só se anota o que aconteceu.
"""

import asyncio
import hashlib
import json
import logging
from collections.abc import AsyncIterator, Awaitable, Callable, Iterable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from functools import wraps
from time import perf_counter

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.agente.contratos import ChamadaFerramenta
from plataforma.contratos.enums import StatusEvento, TipoAtor
from plataforma.nucleo.minimizacao import mascarar
from plataforma.persistencia.modelos import EventoAuditoriaModelo
from plataforma.persistencia.sessao import fabrica_sessoes

log = logging.getLogger(__name__)

ERRO_MAX = 2000


@dataclass
class Execucao:
    """O que a etapa conta sobre si enquanto roda; tempo e desfecho o `auditar` mede."""

    ferramenta: str | None = None
    modelo: str | None = None
    versao_prompt: str | None = None
    fontes: list[str] = field(default_factory=list)
    tokens_entrada: int | None = None
    tokens_saida: int | None = None
    custo_usd: Decimal | None = None
    entrada: object = None
    saida: object = None


def resumo(conteudo: object) -> str | None:
    """sha256 estável do conteúdo (dict com chaves em qualquer ordem dá o mesmo resumo)."""
    if conteudo is None:
        return None
    if isinstance(conteudo, str):
        texto = conteudo
    else:
        texto = json.dumps(conteudo, sort_keys=True, default=str)
    return hashlib.sha256(texto.encode()).hexdigest()


async def registrar_evento(
    sessao: AsyncSession,
    *,
    etapa: str,
    ator: TipoAtor,
    status: StatusEvento,
    inicio: datetime,
    fim: datetime,
    protocolo: str | None = None,
    relatorio_id: int | None = None,
    tentativa: int = 1,
    erro: str | None = None,
    execucao: Execucao | None = None,
    chave_idempotencia: str | None = None,
) -> int | None:
    """Grava uma linha e devolve o id; `None` se a chave de idempotência já estava gravada."""
    e = execucao or Execucao()
    valores = {
        "protocolo": protocolo,
        "relatorio_id": relatorio_id,
        "etapa": etapa,
        "ferramenta": e.ferramenta,
        "ator": ator,
        "modelo": e.modelo,
        "versao_prompt": e.versao_prompt,
        "fontes": list(e.fontes),
        "inicio": inicio,
        "fim": fim,
        "duracao_ms": max(0, round((fim - inicio).total_seconds() * 1000)),
        "tentativa": tentativa,
        "status": status,
        # A mensagem de erro pode trazer o texto do cidadão: sai mascarada, como vai ao modelo.
        "erro": mascarar(erro)[:ERRO_MAX] if erro else None,
        "tokens_entrada": e.tokens_entrada,
        "tokens_saida": e.tokens_saida,
        "custo_usd": e.custo_usd,
        "hash_entrada": resumo(e.entrada),
        "hash_saida": resumo(e.saida),
        # Só o sucesso ocupa a chave: tentativa que falhou não pode impedir a próxima de gravar.
        "chave_idempotencia": chave_idempotencia if status is StatusEvento.OK else None,
    }
    comando = (
        insert(EventoAuditoriaModelo)
        .values(**valores)
        .on_conflict_do_nothing(index_elements=["chave_idempotencia"])
        .returning(EventoAuditoriaModelo.id)
    )
    identificador = (await sessao.execute(comando)).scalar_one_or_none()
    await sessao.commit()
    return identificador


def anotar_decisao(
    sessao: AsyncSession,
    *,
    etapa: str,
    responsavel: str,
    acao: str,
    protocolo: str | None = None,
    relatorio_id: int | None = None,
    entrada: object = None,
    saida: object = None,
) -> None:
    """A decisão de um servidor na trilha, na transação da própria decisão: grava junto com ela
    ou não grava, e quem chamou faz o commit."""
    agora = _agora()
    sessao.add(
        EventoAuditoriaModelo(
            protocolo=protocolo,
            relatorio_id=relatorio_id,
            etapa=etapa,
            ferramenta=acao,
            ator=TipoAtor.HUMANO,
            responsavel=responsavel,
            fontes=[],
            inicio=agora,
            fim=agora,
            duracao_ms=0,
            tentativa=1,
            status=StatusEvento.OK,
            hash_entrada=resumo(entrada),
            hash_saida=resumo(saida),
        )
    )


def _agora() -> datetime:
    return datetime.now(UTC)


@asynccontextmanager
async def auditar(
    etapa: str,
    *,
    ator: TipoAtor = TipoAtor.SISTEMA,
    protocolo: str | None = None,
    relatorio_id: int | None = None,
    tentativa: int = 1,
    timeout_s: float | None = None,
    chave_idempotencia: str | None = None,
) -> AsyncIterator[Execucao]:
    """Mede a etapa e grava o desfecho, dê certo ou não; a exceção segue para quem chamou.

    Grava numa sessão própria: se a etapa desfaz a transação dela, o registro fica.
    """
    execucao = Execucao()
    inicio, relogio = _agora(), perf_counter()
    status, erro = StatusEvento.OK, None
    limite = asyncio.timeout(timeout_s)
    try:
        async with limite:
            yield execucao
    except TimeoutError as excecao:
        if limite.expired():
            status, erro = StatusEvento.ABORTADO, f"passou do limite de {timeout_s:g} s"
        else:
            status, erro = StatusEvento.ERRO, _descrever(excecao)
        raise
    except asyncio.CancelledError:
        status, erro = StatusEvento.ABORTADO, "cancelada antes de terminar"
        raise
    except Exception as excecao:
        status, erro = StatusEvento.ERRO, _descrever(excecao)
        raise
    finally:
        fim = inicio + _duracao(relogio)
        try:
            async with fabrica_sessoes()() as sessao:
                await registrar_evento(
                    sessao,
                    etapa=etapa,
                    ator=ator,
                    status=status,
                    inicio=inicio,
                    fim=fim,
                    protocolo=protocolo,
                    relatorio_id=relatorio_id,
                    tentativa=tentativa,
                    erro=erro,
                    execucao=execucao,
                    chave_idempotencia=chave_idempotencia,
                )
        except Exception:
            # Falha da auditoria não derruba o atendimento; fica no log para quem opera.
            log.exception("não gravou a auditoria de %s (%s)", etapa, protocolo)


async def registrar_chamadas(
    chamadas: Iterable[ChamadaFerramenta], *, protocolo: str, tentativa: int = 1
) -> None:
    """Uma linha `agente.ferramenta` por chamada que o modelo fez, com a ferramenta, os
    argumentos (só o resumo) e as fontes que ela devolveu. Sessão própria, como `auditar`."""
    try:
        async with fabrica_sessoes()() as sessao:
            for c in chamadas:
                await registrar_evento(
                    sessao,
                    etapa="agente.ferramenta",
                    ator=TipoAtor.AGENTE,
                    status=StatusEvento.ERRO if c.erro else StatusEvento.OK,
                    inicio=c.inicio,
                    fim=c.fim,
                    protocolo=protocolo,
                    tentativa=tentativa,
                    erro=c.erro,
                    execucao=Execucao(ferramenta=c.nome, fontes=c.fontes, entrada=c.argumentos),
                )
    except Exception:
        log.exception("não gravou as chamadas de ferramenta de %s", protocolo)


def auditado[**P, R](
    etapa: str, *, ator: TipoAtor = TipoAtor.SISTEMA, timeout_s: float | None = None
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    """`auditar` como decorador. O protocolo vem do argumento nomeado `protocolo`, se houver."""

    def decorar(funcao: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @wraps(funcao)
        async def envolvida(*args: P.args, **kwargs: P.kwargs) -> R:
            protocolo = kwargs.get("protocolo")
            async with auditar(
                etapa,
                ator=ator,
                protocolo=protocolo if isinstance(protocolo, str) else None,
                timeout_s=timeout_s,
            ):
                return await funcao(*args, **kwargs)

        return envolvida

    return decorar


def _descrever(excecao: BaseException) -> str:
    return f"{type(excecao).__name__}: {excecao}"


def _duracao(relogio: float) -> timedelta:
    return timedelta(seconds=perf_counter() - relogio)

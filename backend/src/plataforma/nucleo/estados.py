"""Máquina de estados da solicitação (Final §9). O código decide; o agente só propõe."""

from collections.abc import Iterable
from dataclasses import dataclass

from plataforma.contratos.enums import EtapaPublica, Perfil, SituacaoSolicitacao, TipoAtor

S = SituacaoSolicitacao
A = TipoAtor


@dataclass(frozen=True)
class Regra:
    atores: frozenset[TipoAtor]
    perfis: frozenset[Perfil] = frozenset()
    exige_justificativa: bool = False


def _regra(
    *atores: TipoAtor, perfis: tuple[Perfil, ...] = (), justificativa: bool = False
) -> Regra:
    return Regra(frozenset(atores), frozenset(perfis), justificativa)


_ANALISTA = (Perfil.ANALISTA_BENEFICIOS,)
_TRIAGEM = (Perfil.ATENDENTE, Perfil.ANALISTA_BENEFICIOS)

TRANSICOES: dict[tuple[SituacaoSolicitacao, SituacaoSolicitacao], Regra] = {
    (S.RECEBIDA, S.EM_PROCESSAMENTO): _regra(A.SISTEMA),
    (S.RECEBIDA, S.ERRO_PROCESSAMENTO): _regra(A.SISTEMA),
    (S.EM_PROCESSAMENTO, S.AGUARDANDO_REVISAO): _regra(A.SISTEMA, A.AGENTE),
    (S.EM_PROCESSAMENTO, S.AGUARDANDO_COMPLEMENTACAO): _regra(A.SISTEMA, A.AGENTE),
    (S.EM_PROCESSAMENTO, S.ERRO_PROCESSAMENTO): _regra(A.SISTEMA, A.AGENTE),
    (S.ERRO_PROCESSAMENTO, S.EM_PROCESSAMENTO): _regra(A.SISTEMA, A.HUMANO, perfis=_TRIAGEM),
    (S.AGUARDANDO_COMPLEMENTACAO, S.EM_PROCESSAMENTO): _regra(
        A.SOLICITANTE, A.HUMANO, perfis=(Perfil.ATENDENTE,)
    ),
    (S.AGUARDANDO_REVISAO, S.APROVADA): _regra(A.HUMANO, perfis=_ANALISTA),
    (S.AGUARDANDO_REVISAO, S.REPROVADA): _regra(A.HUMANO, perfis=_ANALISTA, justificativa=True),
    (S.AGUARDANDO_REVISAO, S.EM_CORRECAO): _regra(A.HUMANO, perfis=_ANALISTA, justificativa=True),
    (S.AGUARDANDO_REVISAO, S.AGUARDANDO_COMPLEMENTACAO): _regra(
        A.HUMANO, perfis=_TRIAGEM, justificativa=True
    ),
    (S.REPROVADA, S.EM_PROCESSAMENTO): _regra(A.SISTEMA, A.HUMANO, perfis=_ANALISTA),
    # A minuta do agente sai e o analista escreve a resposta: o pedido não fica sem decisão.
    (S.REPROVADA, S.AGUARDANDO_REVISAO): _regra(A.SISTEMA),
    (S.EM_CORRECAO, S.EM_PROCESSAMENTO): _regra(A.SISTEMA, A.AGENTE, A.HUMANO, perfis=_ANALISTA),
    (S.APROVADA, S.RESPONDIDA): _regra(A.SISTEMA),
    # Edição depois da aprovação: nova versão do dicionário e nova revisão (RF10).
    (S.APROVADA, S.AGUARDANDO_REVISAO): _regra(A.HUMANO, perfis=_ANALISTA, justificativa=True),
}


class TransicaoInvalida(Exception):
    pass


def validar_transicao(
    de: SituacaoSolicitacao,
    para: SituacaoSolicitacao,
    ator: TipoAtor,
    perfil: Perfil | None = None,
    justificativa: str | None = None,
) -> Regra:
    regra = TRANSICOES.get((de, para))
    if regra is None:
        raise TransicaoInvalida(f"transição {de} → {para} não existe")
    if ator not in regra.atores:
        raise TransicaoInvalida(f"{ator} não pode mover {de} → {para}")
    if ator is TipoAtor.HUMANO and perfil not in regra.perfis:
        raise TransicaoInvalida(f"perfil {perfil} não pode mover {de} → {para}")
    if regra.exige_justificativa and not (justificativa or "").strip():
        raise TransicaoInvalida(f"{de} → {para} exige justificativa")
    return regra


def proximas(de: SituacaoSolicitacao) -> list[SituacaoSolicitacao]:
    return [para for (origem, para) in TRANSICOES if origem == de]


ETAPA_PUBLICA: dict[SituacaoSolicitacao, EtapaPublica] = {
    S.RECEBIDA: EtapaPublica.PROTOCOLADO,
    S.EM_PROCESSAMENTO: EtapaPublica.EM_ANALISE,
    S.AGUARDANDO_REVISAO: EtapaPublica.EM_ANALISE,
    S.EM_CORRECAO: EtapaPublica.EM_ANALISE,
    S.REPROVADA: EtapaPublica.EM_ANALISE,
    S.ERRO_PROCESSAMENTO: EtapaPublica.EM_ANALISE,
    # A resposta aprovada só é do cidadão depois de entregue.
    S.APROVADA: EtapaPublica.EM_ANALISE,
    S.AGUARDANDO_COMPLEMENTACAO: EtapaPublica.AGUARDANDO_COMPLEMENTACAO,
    S.RESPONDIDA: EtapaPublica.RESPONDIDO,
}


def etapas_publicas[T](
    historico: Iterable[tuple[SituacaoSolicitacao, T]],
) -> list[tuple[EtapaPublica, T]]:
    """A linha do tempo do cidadão: cada passagem pela mesma etapa aparece uma vez, na primeira
    situação que a abriu."""
    etapas: list[tuple[EtapaPublica, T]] = []
    for situacao, quando in historico:
        etapa = ETAPA_PUBLICA[situacao]
        if not etapas or etapas[-1][0] is not etapa:
            etapas.append((etapa, quando))
    return etapas

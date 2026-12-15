from collections.abc import Iterable
from enum import StrEnum


class SituacaoSolicitacao(StrEnum):
    RECEBIDA = "recebida"
    EM_PROCESSAMENTO = "em_processamento"
    AGUARDANDO_COMPLEMENTACAO = "aguardando_complementacao"
    AGUARDANDO_REVISAO = "aguardando_revisao"
    EM_CORRECAO = "em_correcao"
    REPROVADA = "reprovada"
    APROVADA = "aprovada"
    RESPONDIDA = "respondida"
    ERRO_PROCESSAMENTO = "erro_processamento"


class EtapaPublica(StrEnum):
    """O que o cidadão vê. Revisão, correção, reprovação e erro são trabalho interno: aparecem
    como análise, para a etiqueta não anunciar decisão que ninguém aprovou."""

    PROTOCOLADO = "protocolado"
    EM_ANALISE = "em_analise"
    AGUARDANDO_COMPLEMENTACAO = "aguardando_complementacao"
    RESPONDIDO = "respondido"


class CodigoServico(StrEnum):
    MTP01 = "MTP01"
    MTP02 = "MTP02"
    MTP03 = "MTP03"
    MTP04 = "MTP04"
    MTP05 = "MTP05"
    MTP06 = "MTP06"
    MTP07 = "MTP07"
    MTP08 = "MTP08"
    MTP09 = "MTP09"
    MTP10 = "MTP10"
    OUTROS = "OUTROS"


class Perfil(StrEnum):
    ATENDENTE = "atendente"
    ANALISTA_BENEFICIOS = "analista_beneficios"
    ANALISTA_GESTAO = "analista_gestao"
    GESTOR = "gestor"
    CURADOR_ACERVO = "curador_acervo"
    AUDITOR = "auditor"
    ADMIN = "admin"
    # Exceção à regra de ouro, só para a apresentação (AGENTS.md): age como qualquer perfil.
    CORINGA = "coringa"


def perfil_autoriza(perfil: Perfil | None, permitidos: Iterable[Perfil]) -> bool:
    """Se o perfil pode o que só `permitidos` podem; o coringa pode tudo."""
    return perfil is Perfil.CORINGA or perfil in set(permitidos)


class Canal(StrEnum):
    PORTAL = "portal"
    AREA_SEGURADO = "area_segurado"
    WHATSAPP = "whatsapp"
    PRESENCIAL = "presencial"


class TipoAtor(StrEnum):
    SISTEMA = "sistema"
    AGENTE = "agente"
    HUMANO = "humano"
    SOLICITANTE = "solicitante"


class StatusEvento(StrEnum):
    """Desfecho de uma etapa na trilha de auditoria (RF12)."""

    OK = "ok"
    ERRO = "erro"
    # Passou do tempo limite: a etapa foi interrompida, não terminou com erro próprio.
    ABORTADO = "abortado"


class SituacaoRelatorio(StrEnum):
    """Relatório gerencial (RF09). Não se confunde com a situação de uma solicitação: aprovar um
    relatório não aprova pedido de ninguém."""

    EM_REVISAO = "em_revisao"
    EM_CORRECAO = "em_correcao"
    # Não publica; um novo processamento o devolve à revisão.
    REPROVADO = "reprovado"
    # Visível ao gestor.
    APROVADO = "aprovado"


class DecisaoRelatorio(StrEnum):
    APROVAR = "aprovar"
    REPROVAR = "reprovar"
    SOLICITAR_CORRECAO = "solicitar_correcao"


class Plano(StrEnum):
    """Segregação de massas da Lei 11.643/2021; militares no SPSM."""

    PREVIDENCIARIO = "previdenciario"
    FINANCEIRO = "financeiro"
    MILITAR = "militar"


class SituacaoSegurado(StrEnum):
    """`inativo` cobre aposentado (civil) e reserva/reforma (militar)."""

    ATIVO = "ativo"
    INATIVO = "inativo"
    PENSIONISTA = "pensionista"

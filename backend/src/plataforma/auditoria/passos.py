"""O agente trabalhando, para a ficha do pedido: a última rodada da trilha em passos legíveis.

Lê só a trilha; não decide nada. Os passos saem do `resumo` que cada etapa gravou, e uma etapa
gravada antes do resumo existir aparece com o nome e o tempo, sem o detalhe.
"""

from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any

from plataforma.auditoria.esquemas import ExecucaoDoAgente, PassoDoAgente, TipoPasso
from plataforma.contratos.enums import SituacaoSolicitacao, StatusEvento
from plataforma.persistencia.modelos import EventoAuditoriaModelo

S = SituacaoSolicitacao

ETAPAS = {
    "ingestao.extrair",
    "agente.ferramenta",
    "agente.barreira",
    "agente.propor",
    "agente.verificar",
    "agente.encaminhar",
}
# O worker ainda vai pegar o pedido, ou já está com ele.
EM_ANDAMENTO = {S.RECEBIDA, S.EM_PROCESSAMENTO, S.EM_CORRECAO}
NA_FILA = frozenset({S.RECEBIDA, S.EM_CORRECAO})
# Relógios do banco e do worker no mesmo host; a folga só cobre o arredondamento.
FOLGA = timedelta(seconds=2)

_FORMATO = {
    "pdf": "PDF",
    "docx": "DOCX",
    "xlsx": "Planilha",
    "csv": "CSV",
    "json": "JSON",
    "audio": "Áudio",
    "imagem": "Imagem",
}


def montar(
    situacao: SituacaoSolicitacao,
    *,
    desde: datetime | None,
    eventos: Sequence[EventoAuditoriaModelo],
    tem_anexos: bool,
    servicos: Mapping[str, str],
) -> ExecucaoDoAgente:
    """`desde`: quando o pedido entrou em processamento pela última vez; `eventos`, a trilha."""
    da_rodada = [
        e for e in eventos if e.etapa in ETAPAS and (desde is None or e.inicio >= desde - FOLGA)
    ]
    # Pelo fim: a proposta termina depois das ferramentas que o modelo chamou durante ela.
    da_rodada.sort(key=lambda e: (e.fim, e.id))
    em_andamento = situacao in EM_ANDAMENTO
    # Na fila, a rodada nova ainda não começou: a anterior não aparece como se fosse dela.
    if situacao in NA_FILA:
        da_rodada = []
    return ExecucaoDoAgente(
        em_andamento=em_andamento,
        desde=desde,
        agora=_agora(situacao, da_rodada, tem_anexos) if em_andamento else None,
        passos=[_passo(e, servicos) for e in da_rodada],
    )


def _agora(
    situacao: SituacaoSolicitacao, eventos: Sequence[EventoAuditoriaModelo], tem_anexos: bool
) -> str:
    if situacao is S.EM_CORRECAO:
        return "O agente vai refazer a minuta com a observação do analista"
    if situacao is not S.EM_PROCESSAMENTO:
        return "Na fila do agente"
    etapas = {e.etapa for e in eventos}
    if tem_anexos and "ingestao.extrair" not in etapas:
        return "Lendo os anexos"
    if "agente.propor" not in etapas:
        return "O agente está analisando o pedido"
    return "Conferindo a minuta"


def _passo(e: EventoAuditoriaModelo, servicos: Mapping[str, str]) -> PassoDoAgente:
    tipo, titulo, detalhe = _descrever(e, e.resumo or {}, servicos)
    if e.status is not StatusEvento.OK:
        tipo, titulo, detalhe = "erro", f"{titulo}: falhou", e.erro
    return PassoDoAgente(
        tipo=tipo,
        titulo=titulo,
        detalhe=detalhe,
        fontes=list(e.fontes),
        inicio=e.inicio,
        fim=e.fim,
        duracao_ms=e.duracao_ms,
        status=e.status,
        tentativa=e.tentativa,
        modelo=e.modelo,
    )


def _descrever(
    e: EventoAuditoriaModelo, r: Mapping[str, Any], servicos: Mapping[str, str]
) -> tuple[TipoPasso, str, str | None]:
    match e.etapa, e.ferramenta:
        case "ingestao.extrair", _:
            anexos = r.get("anexos", [])
            n = len(anexos)
            titulo = f"Leu {n} anexo{'s' if n != 1 else ''}" if anexos else "Leu os anexos"
            return "leitura", titulo, "; ".join(_anexo(a) for a in anexos) or None
        case "agente.ferramenta", "consultar_servico":
            codigo = str(r.get("codigo", "")).strip().upper()
            nome = servicos.get(codigo)
            return (
                "ficha",
                f"Consultou a ficha do serviço {codigo}" if codigo else "Consultou um serviço",
                nome,
            )
        case "agente.ferramenta", "buscar_acervo":
            pergunta = r.get("pergunta")
            return "busca", "Buscou no acervo", f"“{pergunta}”" if pergunta else None
        case "agente.ferramenta", ferramenta:
            return "ficha", f"Usou a ferramenta {ferramenta}", None
        case "agente.barreira", _:
            problemas = r.get("problemas", [])
            detalhe = "; ".join(problemas) if problemas else None
            return "barreira", "A barreira barrou a primeira minuta; o agente refez", detalhe
        case "agente.propor", _:
            return _proposta(r)
        case "agente.verificar", _:
            return _verificacao(r)
        case "agente.encaminhar", _:
            return (
                "encaminhamento",
                "Encaminhou ao analista de benefícios",
                "Daqui em diante só um humano aprova a resposta",
            )
    return "ficha", e.etapa, None


def _anexo(a: Mapping[str, Any]) -> str:
    formato = _FORMATO.get(str(a.get("formato")), "Arquivo")
    if not a.get("sucesso"):
        return f"{formato} não foi lido"
    metodo = str(a.get("metodo", ""))
    if "ocr" in metodo:
        como = "lido por OCR"
    elif "stt" in metodo or a.get("formato") == "audio":
        como = "transcrito"
    else:
        como = "lido"
    trechos, tabelas = int(a.get("trechos", 0)), int(a.get("tabelas", 0))
    partes = [f"{formato} {como}", f"{trechos} trecho{'s' if trechos != 1 else ''}"]
    if tabelas:
        partes.append(f"{tabelas} tabela{'s' if tabelas != 1 else ''}")
    return ", ".join(partes)


def _proposta(r: Mapping[str, Any]) -> tuple[TipoPasso, str, str | None]:
    if not r:
        return "redacao", "O agente analisou o pedido", None
    if not r.get("minuta"):
        return (
            "redacao",
            "Não achou base para responder",
            "Absteve-se: o pedido vai ao analista sem minuta",
        )
    fontes, pendencias = int(r.get("fontes", 0)), int(r.get("pendencias", 0))
    partes = [
        # Conta trechos: vários podem sair do mesmo documento, e as etiquetas mostram os documentos.
        f"{fontes} trecho{'s' if fontes != 1 else ''} citado{'s' if fontes != 1 else ''}",
        f"{pendencias} pendência{'s' if pendencias != 1 else ''}",
    ]
    if int(r.get("rodadas", 1)) > 1:
        partes.append("na segunda tentativa")
    return "redacao", "Redigiu a minuta", ", ".join(partes)


def _verificacao(r: Mapping[str, Any]) -> tuple[TipoPasso, str, str | None]:
    verificacoes = r.get("verificacoes", [])
    if not verificacoes:
        return "verificacao", "Conferiu a minuta", None
    barrada = any(
        v.get("regra", "").startswith("Barreira") and v.get("resultado") == "falhou"
        for v in verificacoes
    )
    titulo = (
        "A barreira retirou a minuta: há dado sem origem"
        if barrada
        else "Conferiu a minuta: todo dado tem origem"
    )
    detalhe = "; ".join(f"{v.get('regra')}: {v.get('resultado')}" for v in verificacoes)
    return ("barreira" if barrada else "verificacao"), titulo, detalhe

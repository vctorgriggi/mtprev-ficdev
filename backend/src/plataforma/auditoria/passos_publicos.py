"""O agente trabalhando, na página de acompanhamento do solicitante.

A ficha do painel mostra tudo (`auditoria/passos.py`); aqui só o que é do solicitante: os anexos
que ele mandou lidos, o serviço e a legislação consultados, a ida a um servidor. Minuta, barreira,
segunda tentativa e devolução para correção ficam de fora, porque a Regra de ouro só entrega o
que um humano aprovou e a correção é conversa interna. Uma rodada de correção não conta como
rodada nova: o solicitante continua vendo a que o pedido dele começou.
"""

from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any

from plataforma.auditoria.esquemas import AssistenteNoPedido, PassoDoAssistente
from plataforma.contratos.enums import SituacaoSolicitacao, StatusEvento
from plataforma.persistencia.modelos import EventoAuditoriaModelo

S = SituacaoSolicitacao

# De onde o pedido vai ao agente por algo que o solicitante fez, ou pelo reprocessamento depois
# de uma falha; da correção (EM_CORRECAO) não.
INICIOS = frozenset({S.RECEBIDA, S.AGUARDANDO_COMPLEMENTACAO, S.ERRO_PROCESSAMENTO})
FOLGA = timedelta(seconds=2)

_FORMATO = {
    "pdf": "PDF",
    "docx": "Documento do Word",
    "xlsx": "Planilha",
    "csv": "Planilha",
    "json": "Arquivo de dados",
    "audio": "Áudio",
    "imagem": "Imagem",
}


def rodada(
    historico: Sequence[tuple[SituacaoSolicitacao | None, SituacaoSolicitacao, datetime]],
) -> tuple[datetime | None, bool]:
    """Quando começou a última rodada que o solicitante vê, e se a última entrada em
    processamento foi ela (e não uma correção). `historico`: (de, para, em), em ordem."""
    entradas = [(de, em) for de, para, em in historico if para is S.EM_PROCESSAMENTO]
    inicios = [em for de, em in entradas if de in INICIOS]
    desde = max(inicios) if inicios else None
    ultima_e_dele = bool(entradas) and entradas[-1][0] in INICIOS
    return desde, ultima_e_dele


def montar(
    situacao: SituacaoSolicitacao,
    *,
    desde: datetime | None,
    ultima_e_dele: bool,
    eventos: Sequence[EventoAuditoriaModelo],
    tem_anexos: bool,
    servicos: Mapping[str, str],
) -> AssistenteNoPedido:
    if situacao is S.RECEBIDA:
        return AssistenteNoPedido(trabalhando=True, agora="Seu pedido está na fila do assistente")
    da_rodada = sorted(
        (
            e
            for e in eventos
            if desde is not None and e.inicio >= desde - FOLGA and e.status is StatusEvento.OK
        ),
        key=lambda e: (e.fim, e.id),
    )
    passos: dict[str, PassoDoAssistente] = {}
    for e in da_rodada:
        chave, titulo, detalhe = _descrever(e, e.resumo or {}, servicos) or (None, "", None)
        # Uma passagem só por tipo: buscas repetidas e a releitura da correção não se somam.
        if chave and chave not in passos:
            passos[chave] = PassoDoAssistente(titulo=titulo, detalhe=detalhe, em=e.fim)
    trabalhando = (
        situacao is S.EM_PROCESSAMENTO and ultima_e_dele and "encaminhamento" not in passos
    )
    return AssistenteNoPedido(
        trabalhando=trabalhando,
        agora=_agora(passos, tem_anexos) if trabalhando else None,
        passos=list(passos.values()),
    )


def _agora(passos: Mapping[str, PassoDoAssistente], tem_anexos: bool) -> str:
    if tem_anexos and "leitura" not in passos:
        return "O assistente está lendo os arquivos que você mandou"
    return "O assistente está analisando seu pedido"


def _descrever(
    e: EventoAuditoriaModelo, r: Mapping[str, Any], servicos: Mapping[str, str]
) -> tuple[str, str, str | None] | None:
    match e.etapa, e.ferramenta:
        case "ingestao.extrair", _:
            anexos = r.get("anexos", [])
            detalhe = "; ".join(_anexo(a) for a in anexos) or None
            return "leitura", "O assistente leu os arquivos que você mandou", detalhe
        case "agente.ferramenta", "consultar_servico":
            nome = servicos.get(str(r.get("codigo", "")).strip().upper())
            return "servico", "Conferiu as regras do serviço pedido", nome
        case "agente.ferramenta", "buscar_acervo":
            return (
                "legislacao",
                "Consultou a legislação e as normas do MTPrev",
                "Leis, decretos e orientações oficiais do acervo do MTPrev",
            )
        case "agente.encaminhar", _:
            return (
                "encaminhamento",
                "Seu pedido foi para um servidor do MTPrev",
                "O assistente preparou o material; quem decide a resposta é um servidor",
            )
    return None


def _anexo(a: Mapping[str, Any]) -> str:
    formato = _FORMATO.get(str(a.get("formato")), "Arquivo")
    if not a.get("sucesso"):
        return f"{formato}: não deu para ler; um servidor vai conferir"
    metodo = str(a.get("metodo", ""))
    if "ocr" in metodo:
        return f"{formato} digitalizado lido pelo reconhecimento de texto"
    if "stt" in metodo or a.get("formato") == "audio":
        return f"{formato} transcrito"
    return f"{formato} lido"

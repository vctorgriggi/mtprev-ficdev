"""O agente trabalhando no relatório gerencial: uma geração da trilha em passos legíveis.

Uma geração é o que as etapas `relatorio.*` gravaram com a mesma `geracao` no `resumo`: os quadros
calculados, cada redação do modelo, a conferência de cada uma e a versão gravada. Lê só a trilha.
"""

from collections.abc import Sequence
from typing import Any

from plataforma.auditoria.esquemas import ExecucaoDoAgente, PassoDoAgente, TipoPasso
from plataforma.contratos.enums import StatusEvento
from plataforma.persistencia.modelos import EventoAuditoriaModelo

ETAPAS = {"relatorio.calcular", "relatorio.gerar", "relatorio.conferir", "relatorio.gravar"}
# A segunda redação recusada encerra a geração (`relatorios.servico.TENTATIVAS`).
ULTIMA_TENTATIVA = 2


def geracao_de(e: EventoAuditoriaModelo) -> str | None:
    valor = (e.resumo or {}).get("geracao")
    return valor if isinstance(valor, str) else None


def da_geracao(
    eventos: Sequence[EventoAuditoriaModelo], geracao: str | None = None
) -> list[EventoAuditoriaModelo]:
    """Os eventos de uma geração; sem `geracao`, os da mais recente."""
    deles = [e for e in eventos if e.etapa in ETAPAS and geracao_de(e)]
    if geracao is None and deles:
        geracao = geracao_de(max(deles, key=lambda e: (e.inicio, e.id)))
    return sorted((e for e in deles if geracao_de(e) == geracao), key=lambda e: (e.inicio, e.id))


def montar(eventos: Sequence[EventoAuditoriaModelo], *, ao_vivo: bool) -> ExecucaoDoAgente:
    """`eventos`, os de uma geração (`da_geracao`). `ao_vivo`: a geração pode estar rodando, e
    só termina com a versão gravada ou com uma falha que não pede outra redação."""
    recusadas = {
        e.tentativa
        for e in eventos
        if e.etapa == "relatorio.conferir" and (e.resumo or {}).get("problemas")
    }
    terminou = any(e.etapa == "relatorio.gravar" for e in eventos) or any(
        e.status is not StatusEvento.OK
        and not (e.tentativa in recusadas and e.tentativa < ULTIMA_TENTATIVA)
        for e in eventos
    )
    em_andamento = ao_vivo and not terminou
    return ExecucaoDoAgente(
        em_andamento=em_andamento,
        desde=eventos[0].inicio if eventos else None,
        agora=_agora(eventos, recusadas) if em_andamento else None,
        passos=[_passo(e, recusadas) for e in eventos],
    )


def _agora(eventos: Sequence[EventoAuditoriaModelo], recusadas: set[int]) -> str:
    etapas = {(e.etapa, e.tentativa) for e in eventos}
    if not any(etapa == "relatorio.calcular" for etapa, _ in etapas):
        return "Calculando os quadros dos indicadores"
    ultima = max((t for etapa, t in etapas if etapa == "relatorio.conferir"), default=0)
    if ultima in recusadas:
        return "O modelo refaz o relatório com o que a conferência apontou"
    if ultima == 0:
        return "O modelo está redigindo o relatório a partir dos quadros"
    return "Gravando a versão para revisão"


def _passo(e: EventoAuditoriaModelo, recusadas: set[int]) -> PassoDoAgente:
    r = e.resumo or {}
    tipo, titulo, detalhe = _descrever(e, r)
    # A redação recusada pela conferência saiu do modelo: quem conta a recusa é a conferência.
    recusada = e.etapa == "relatorio.gerar" and e.tentativa in recusadas
    if e.status is not StatusEvento.OK and not recusada:
        tipo, titulo, detalhe = "erro", f"{titulo}: falhou", e.erro
    return PassoDoAgente(
        tipo=tipo,
        titulo=titulo,
        detalhe=detalhe,
        fontes=list(r.get("quadros", [])) if e.etapa == "relatorio.calcular" else [],
        inicio=e.inicio,
        fim=e.fim,
        duracao_ms=e.duracao_ms,
        status=StatusEvento.OK if recusada else e.status,
        tentativa=e.tentativa,
        modelo=e.modelo,
    )


def _plural(n: int, um: str, varios: str) -> str:
    return f"{n} {um if n == 1 else varios}"


def _descrever(e: EventoAuditoriaModelo, r: dict[str, Any]) -> tuple[TipoPasso, str, str | None]:
    match e.etapa:
        case "relatorio.calcular":
            n = len(r.get("quadros", []))
            if r.get("reaproveitados"):
                return (
                    "calculo",
                    f"Usou os mesmos {_plural(n, 'quadro', 'quadros')} da versão revisada",
                    "Correção pedida: os números ficam, o modelo recebe a observação do revisor",
                )
            return (
                "calculo",
                f"Calculou {_plural(n, 'quadro', 'quadros')} dos indicadores",
                "Da camada gold, a mesma que o dashboard lê; o modelo recebe só estes números",
            )
        case "relatorio.gerar":
            palavras = r.get("palavras")
            de_novo = e.tentativa > 1
            return (
                "redacao",
                "Redigiu o relatório de novo" if de_novo else "Redigiu o relatório",
                (
                    f"{palavras} palavras, só com os números dos quadros"
                    + (", com o que a conferência apontou" if de_novo else "")
                )
                if palavras
                else None,
            )
        case "relatorio.conferir":
            problemas = [str(p) for p in r.get("problemas", [])]
            conferidos = int(r.get("conferidos", 0))
            if problemas:
                fim = "a geração parou" if e.tentativa >= ULTIMA_TENTATIVA else "o modelo refaz"
                return (
                    "barreira",
                    f"A conferência recusou o texto: há número fora dos quadros; {fim}",
                    "; ".join(problemas),
                )
            causas = int(r.get("causas", 0))
            return (
                "verificacao",
                f"Conferiu {_plural(conferidos, 'número', 'números')} contra os quadros: "
                "todos têm origem",
                (
                    f"{_plural(causas, 'frase atribui', 'frases atribuem')} causa sem base: "
                    "vira alerta para o revisor"
                    if causas
                    else "Nenhuma causa atribuída sem base nos indicadores"
                ),
            )
        case "relatorio.gravar":
            return (
                "encaminhamento",
                f"Gravou a versão {r.get('versao', 1)} para revisão",
                "Daqui em diante só um humano aprova o relatório",
            )
    return "redacao", e.etapa, None

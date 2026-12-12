import json
import math
import random
from datetime import date, timedelta
from typing import Any

from plataforma.contratos.enums import CodigoServico, SituacaoSolicitacao
from plataforma.geradores.parametros import Parametros, ParametrosSolicitacoes
from plataforma.geradores.sorteio import escalar, sortear

S = SituacaoSolicitacao


def _dias_ate_resposta(
    s: ParametrosSolicitacoes, rng: random.Random, servico: CodigoServico
) -> int:
    return max(1, round(rng.lognormvariate(math.log(s.mediana_dias[servico]), s.espalhamento)))


def _registro(
    s: ParametrosSolicitacoes, rng: random.Random, servico: CodigoServico, recebida: date
) -> dict[str, Any]:
    dias = _dias_ate_resposta(s, rng, servico)
    complementacoes = int(rng.random() < s.complementacao.chance)
    reprovacoes = int(rng.random() < s.reprovacao.chance)
    dias += complementacoes * s.complementacao.dias + reprovacoes * s.reprovacao.dias
    concluida = recebida + timedelta(days=dias)
    if concluida <= s.corte:
        situacao, concluida_em = S.RESPONDIDA, concluida.isoformat()
    elif complementacoes and recebida + timedelta(days=dias - s.complementacao.dias) > s.corte:
        # O corte caiu enquanto o pedido esperava o solicitante.
        situacao, concluida_em = S.AGUARDANDO_COMPLEMENTACAO, None
    else:
        situacao, concluida_em = sortear(rng, s.em_aberto), None
    return {
        "servico": servico.value,
        "canal": sortear(rng, s.canal).value,
        "recebida_em": recebida.isoformat(),
        "situacao": situacao.value,
        "concluida_em": concluida_em,
        "complementacoes": complementacoes,
        "reprovacoes": reprovacoes,
    }


def gerar_solicitacoes(p: Parametros, escala: float = 1.0) -> list[str]:
    """Uma linha JSON por solicitação, na ordem do recebimento, pronta para a bronze. Uma fração vem
    com defeito: linha repetida e data da resposta que não bate com a situação."""
    s = p.solicitacoes
    rng = random.Random(p.semente + 2)
    registros: list[dict[str, Any]] = []
    for ano, por_servico in s.por_ano.items():
        primeiro = max(s.inicio, date(ano, 1, 1))
        ultimo = min(s.corte, date(ano, 12, 31))
        if primeiro > ultimo:
            continue
        dias_no_ano = (date(ano, 12, 31) - date(ano, 1, 1)).days + 1
        dias = (ultimo - primeiro).days + 1
        for servico, por_ano in por_servico.items():
            for _ in range(escalar(round(por_ano * dias / dias_no_ano), escala)):
                recebida = primeiro + timedelta(days=rng.randrange(dias))
                registros.append(_registro(s, rng, servico, recebida))
    registros.sort(key=lambda r: r["recebida_em"])
    linhas: list[str] = []
    por_ano_visto: dict[str, int] = {}
    for r in registros:
        ano = r["recebida_em"][:4]
        por_ano_visto[ano] = por_ano_visto.get(ano, 0) + 1
        r = {"protocolo": f"SOL-{ano}-{por_ano_visto[ano]:06d}", **r}
        if rng.random() < s.defeitos.invalido:
            # A data da resposta vai para quem não foi respondido, ou some de quem foi.
            r["concluida_em"] = s.corte.isoformat() if r["concluida_em"] is None else None
        linha = json.dumps({k: v for k, v in r.items() if v is not None}, ensure_ascii=False)
        linhas.append(linha)
        if rng.random() < s.defeitos.duplicado:
            linhas.append(linha)
    return linhas

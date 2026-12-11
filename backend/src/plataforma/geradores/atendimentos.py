import calendar
import json
import random
from datetime import date, timedelta
from typing import Any

from plataforma.contratos.atendimento import Avaliacao, CanalAtendimento
from plataforma.geradores.parametros import Parametros, ParametrosAtendimentos
from plataforma.geradores.sorteio import escalar, sortear

C = CanalAtendimento


def _meses(trimestre: str) -> list[date]:
    ano, numero = (int(x) for x in trimestre.split("-"))
    return [date(ano, 3 * (numero - 1) + k, 1) for k in (1, 2, 3)]


def _avaliacao(a: ParametrosAtendimentos, rng: random.Random, canal: C) -> Avaliacao | None:
    if canal not in a.avaliou or rng.random() >= a.avaliou[canal]:
        return None
    if rng.random() < a.satisfeito[canal]:
        return Avaliacao.OTIMO if rng.random() < a.otimo_entre_satisfeitos else Avaliacao.BOM
    return sortear(rng, a.insatisfeito)


def _registro(a: ParametrosAtendimentos, rng: random.Random, canal: C, dia: date) -> dict[str, Any]:
    # Sem fonte para os assuntos do digital: os do presencial.
    assuntos = a.assunto.get(canal, a.assunto[C.PRESENCIAL])
    resolvido = rng.random() < a.resolvido[canal] if canal in a.resolvido else None
    registro: dict[str, Any] = {
        "data": dia.isoformat(),
        "canal": canal.value,
        "meio_digital": sortear(rng, a.meio_digital).value if canal is C.DIGITAL else None,
        "assunto": sortear(rng, assuntos),
        "resolvido": resolvido,
        "avaliacao": avaliacao.value if (avaliacao := _avaliacao(a, rng, canal)) else None,
    }
    return registro


def gerar_atendimentos(p: Parametros, escala: float = 1.0) -> list[str]:
    """Uma linha JSON por atendimento, na ordem da data, pronta para a bronze. Uma fração vem com
    defeito: linha repetida e canal digital sem meio (ou meio fora do digital)."""
    a = p.atendimentos
    rng = random.Random(p.semente + 1)
    registros: list[dict[str, Any]] = []
    for trimestre, por_canal in a.trimestres.items():
        meses = _meses(trimestre)
        pesos = dict(zip(meses, [a.peso_mes.get(f"{m:%Y-%m}", 1.0) for m in meses], strict=True))
        for canal, n in por_canal.items():
            for _ in range(escalar(n, escala)):
                mes = sortear(rng, pesos)
                dia = mes + timedelta(
                    days=rng.randrange(calendar.monthrange(mes.year, mes.month)[1])
                )
                registros.append(_registro(a, rng, canal, dia))
    registros.sort(key=lambda r: r["data"])
    linhas: list[str] = []
    por_ano: dict[str, int] = {}
    for r in registros:
        ano = r["data"][:4]
        por_ano[ano] = por_ano.get(ano, 0) + 1
        r = {"identificador": f"ATD-{ano}-{por_ano[ano]:06d}", **r}
        if rng.random() < a.defeitos.invalido:
            r["meio_digital"] = None if r["canal"] == C.DIGITAL else "email"
        linha = json.dumps({k: v for k, v in r.items() if v is not None}, ensure_ascii=False)
        linhas.append(linha)
        if rng.random() < a.defeitos.duplicado:
            linhas.append(linha)
    return linhas

"""Simulador de aposentadoria voluntária: em que data cada regra é cumprida e com que provento.

Supõe contribuição sem interrupção desde o ingresso no serviço público e permanência no cargo
atual. Tempo em dias por diferença de datas, ano de 365,25 dias (a convenção dos casos de teste
de docs/pesquisa/regras-previdenciarias-mt.md); idade mínima pelo aniversário. A certidão do
MTPrev conta o tempo dia a dia e pode diferir em um dia.

Onde as fontes divergem, nada é escolhido aqui: cada leitura e cada valor divergente vira um
resultado à parte, e a resposta marca `conflito_de_fontes`."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_CEILING, Decimal
from typing import Literal

from plataforma.contratos.simulacao import (
    Bloco,
    Criterio,
    DatasDasRegras,
    Divergencia,
    DivergenciaDaRegra,
    Duracao,
    Leitura,
    ParametrosAposentadoria,
    PedidoSimulacao,
    PorSexo,
    Provento,
    RegraAposentadoria,
    Requisito,
    ResultadoRegra,
    Sexo,
    Simulacao,
    TipoRequisito,
)

_QUARTOS_POR_ANO = 1461  # 4 × 365,25: comparações em inteiros, sem arredondar o ano

CriterioDoCorte = Literal["mtprev", "filiacao", "dia_anterior"]
_CRITERIOS: tuple[CriterioDoCorte, ...] = ("mtprev", "filiacao", "dia_anterior")


class SimulacaoInvalida(ValueError):
    pass


def _dias(anos: float) -> int:
    """Dias que completam `anos`, para cima: exigência não se cumpre pela metade."""
    return int((Decimal(str(anos)) * _QUARTOS_POR_ANO / 4).to_integral_value(ROUND_CEILING))


def _dias_informados(duracao: Duracao) -> int:
    """Para baixo: tempo que o cidadão informa não se arredonda a favor dele."""
    return (duracao.anos * 12 + duracao.meses) * _QUARTOS_POR_ANO // 48


def _anos(dias: int) -> float:
    return round(dias * 4 / _QUARTOS_POR_ANO, 2)


def _aniversario(nascimento: date, idade: int) -> date:
    try:
        return nascimento.replace(year=nascimento.year + idade)
    except ValueError:  # 29 de fevereiro em ano não bissexto
        return date(nascimento.year + idade, 3, 1)


def _idade_completa(nascimento: date, em: date) -> int:
    return em.year - nascimento.year - ((em.month, em.day) < (nascimento.month, nascimento.day))


def _desde(inicio: date, em: date) -> int:
    return max(0, (em - inicio).days)


def _trocar(valor: PorSexo, sexo: Sexo, novo: float) -> PorSexo:
    return valor.model_copy(update={sexo.value: novo})


@dataclass(frozen=True)
class _Tempos:
    """O tempo que o pedido acumula até uma data, em dias."""

    pedido: PedidoSimulacao

    def contribuicao(self, em: date) -> int:
        p = self.pedido
        return _dias_informados(p.contribuicao_anterior) + _desde(p.ingresso_servico_publico, em)

    def especifico(self, em: date) -> int:
        """Magistério ou atividade policial: o anterior mais o tempo no cargo atual."""
        p = self.pedido
        return _dias_informados(p.tempo_especifico_anterior) + _desde(p.ingresso_cargo, em)

    def da_regra(self, regra: RegraAposentadoria, em: date) -> int:
        return self.especifico(em) if regra.tempo == "magisterio" else self.contribuicao(em)

    def servico_publico(self, em: date) -> int:
        return _desde(self.pedido.ingresso_servico_publico, em)

    def cargo(self, em: date) -> int:
        return _desde(self.pedido.ingresso_cargo, em)

    def idade(self, em: date) -> int:
        return (em - self.pedido.nascimento).days


@dataclass(frozen=True)
class _Exigencias:
    """O que não muda com a data: os tempos pedidos, já com o pedágio, em dias."""

    tempo: int
    pedagio: int | None
    atividade: int | None
    servico_publico: int
    cargo: int


def _exigencias(regra: RegraAposentadoria, sexo: Sexo, t: _Tempos, corte: date) -> _Exigencias:
    tempo = _dias(regra.contribuicao.de(sexo))
    pedagio = None
    if regra.pedagio is not None:
        faltante = max(0, tempo - t.da_regra(regra, corte))
        pedagio = int((Decimal(str(regra.pedagio)) * faltante).to_integral_value(ROUND_CEILING))
    return _Exigencias(
        tempo=tempo,
        pedagio=pedagio,
        atividade=_dias(regra.atividade.de(sexo)) if regra.atividade else None,
        servico_publico=_dias(regra.servico_publico),
        cargo=_dias(regra.cargo),
    )


def _idade_minima(regra: RegraAposentadoria, sexo: Sexo, ano: int) -> int:
    if regra.idade_ate is not None and ano <= regra.idade_ate.ano:
        return int(regra.idade_ate.de(sexo))
    return int(regra.idade.de(sexo))


def _pontos_exigidos(regra: RegraAposentadoria, sexo: Sexo, ano: int) -> int | None:
    if regra.pontos is None:
        return None
    base = regra.pontos.base_2019.de(sexo) + max(0, ano - 2019)
    return int(min(base, regra.pontos.limite.de(sexo)))


@dataclass(frozen=True)
class _Linha:
    tipo: TipoRequisito
    exigido: float
    atual: float
    cumprido: bool
    pedagio: float | None = None


def _linhas(
    regra: RegraAposentadoria, sexo: Sexo, t: _Tempos, ex: _Exigencias, em: date, ano: int
) -> list[_Linha]:
    """Cada requisito da regra em `em`, com as exigências que valem no ano `ano`."""
    idade_minima = _idade_minima(regra, sexo, ano)
    tempo = t.da_regra(regra, em)
    tempo_exigido = ex.tempo + (ex.pedagio or 0)
    linhas = [
        _Linha(
            "idade",
            idade_minima,
            _anos(t.idade(em)),
            _idade_completa(t.pedido.nascimento, em) >= idade_minima,
        ),
        _Linha(
            regra.tempo,
            _anos(tempo_exigido),
            _anos(tempo),
            tempo >= tempo_exigido,
            _anos(ex.pedagio) if ex.pedagio is not None else None,
        ),
    ]
    if ex.atividade is not None:
        atividade = t.especifico(em)
        linhas.append(
            _Linha(
                "atividade_policial",
                _anos(ex.atividade),
                _anos(atividade),
                atividade >= ex.atividade,
            )
        )
    vinculos: tuple[tuple[TipoRequisito, int, int], ...] = (
        ("servico_publico", ex.servico_publico, t.servico_publico(em)),
        ("cargo", ex.cargo, t.cargo(em)),
    )
    for tipo, exigido, atual in vinculos:
        if exigido:
            linhas.append(_Linha(tipo, _anos(exigido), _anos(atual), atual >= exigido))
    pontos = _pontos_exigidos(regra, sexo, ano)
    if pontos is not None:
        quartos = 4 * (t.idade(em) + tempo)
        linhas.append(
            _Linha(
                "pontos",
                pontos,
                round(quartos / _QUARTOS_POR_ANO, 2),
                quartos >= pontos * _QUARTOS_POR_ANO,
            )
        )
    return linhas


def _primeiro_dia(cumpre: Callable[[date], bool], inicio: date, fim: date) -> date | None:
    """Dentro de um ano civil as exigências ficam paradas e os tempos só crescem, então o
    primeiro dia que cumpre sai por bisseção, ano a ano. Na virada a exigência de pontos sobe e
    um dia que cumpria em dezembro pode não cumprir em janeiro: por isso não há bisseção única."""
    for ano in range(inicio.year, fim.year + 1):
        de, ate = max(inicio, date(ano, 1, 1)), min(fim, date(ano, 12, 31))
        if not cumpre(ate):
            continue
        while de < ate:
            meio = de + timedelta(days=(ate - de).days // 2)
            if cumpre(meio):
                ate = meio
            else:
                de = meio + timedelta(days=1)
        return de
    return None


def _cumpre_em(
    regra: RegraAposentadoria, t: _Tempos, datas: DatasDasRegras, fim: date
) -> date | None:
    sexo = t.pedido.sexo
    ex = _exigencias(regra, sexo, t, datas.corte)
    return _primeiro_dia(
        lambda em: all(linha.cumprido for linha in _linhas(regra, sexo, t, ex, em, em.year)),
        datas.corte,
        fim,
    )


def _provento(
    regra: RegraAposentadoria, t: _Tempos, params: ParametrosAposentadoria, em: date
) -> Provento:
    p, pv, c = t.pedido, regra.provento, params.calculo
    antigo = p.ingresso_servico_publico <= params.datas.integralidade
    if (
        pv.integral == "sempre"
        or (pv.integral == "ingresso" and antigo)
        or (
            pv.integral == "ingresso_e_idade"
            and antigo
            and pv.idade_integral is not None
            and _idade_completa(p.nascimento, em) >= pv.idade_integral.de(p.sexo)
        )
    ):
        return Provento(integral=True)
    if pv.percentual == "cem":
        percentual = 100
    else:
        # "Para cada ano": só anos completos contam (Lacuna 9 da pesquisa).
        anos = t.contribuicao(em) * 4 // _QUARTOS_POR_ANO
        percentual = c.percentual_base + c.acrescimo_por_ano * max(0, anos - c.anos_sem_acrescimo)
    return Provento(integral=False, percentual=percentual, media=pv.media)


def _variante(regra: RegraAposentadoria, d: DivergenciaDaRegra, sexo: Sexo) -> RegraAposentadoria:
    mudancas: dict[str, object] = {}
    if d.idade is not None:
        mudancas["idade"] = _trocar(regra.idade, sexo, d.idade)
    if d.pontos_limite is not None and regra.pontos is not None:
        limite = _trocar(regra.pontos.limite, sexo, d.pontos_limite)
        mudancas["pontos"] = regra.pontos.model_copy(update={"limite": limite})
    return regra.model_copy(update=mudancas)


def _resultado(
    regra: RegraAposentadoria,
    t: _Tempos,
    params: ParametrosAposentadoria,
    referencia: date,
    fim: date,
) -> ResultadoRegra:
    sexo = t.pedido.sexo
    cumpre_em = _cumpre_em(regra, t, params.datas, fim)
    hoje = cumpre_em is not None and cumpre_em <= referencia
    # Quem cumpriu num ano anterior guarda o direito: as exigências mostradas são as daquele ano.
    ano = cumpre_em.year if hoje and cumpre_em else referencia.year
    ex = _exigencias(regra, sexo, t, params.datas.corte)
    divergencias = []
    for d in regra.divergencias:
        if d.sexo not in (None, sexo):
            continue
        outra = _cumpre_em(_variante(regra, d, sexo), t, params.datas, fim)
        if outra != cumpre_em:
            divergencias.append(Divergencia(descricao=d.descricao, fonte=d.fonte, cumpre_em=outra))
    return ResultadoRegra(
        codigo=regra.codigo,
        nome=regra.nome,
        fundamento=regra.fundamento,
        cumpre_hoje=hoje,
        cumpre_em=cumpre_em,
        requisitos=[
            Requisito(
                tipo=linha.tipo,
                exigido=linha.exigido,
                pedagio=linha.pedagio,
                atual=linha.atual,
                cumprido=linha.cumprido,
            )
            for linha in _linhas(regra, sexo, t, ex, referencia, ano)
        ],
        provento=_provento(regra, t, params, max(cumpre_em, referencia)) if cumpre_em else None,
        divergencias=divergencias,
    )


def _vantagem(pv: Provento) -> tuple[bool, int, bool]:
    """Integral com paridade vence; depois o maior percentual; empatado, a média das maiores."""
    return (pv.integral, pv.percentual or 0, pv.media == "maiores_80")


Conclusao = tuple[str | None, str | None, date | None]


def _conclusao(
    regras: tuple[RegraAposentadoria, ...],
    datas: list[date | None],
    t: _Tempos,
    params: ParametrosAposentadoria,
    referencia: date,
) -> Conclusao:
    """A melhor regra cumprida hoje; sem nenhuma, a que cumpre primeiro e quando."""
    cumpridas = [r for r, d in zip(regras, datas, strict=True) if d is not None and d <= referencia]
    if cumpridas:
        melhor = max(cumpridas, key=lambda r: _vantagem(_provento(r, t, params, referencia)))
        return melhor.codigo, None, None
    futuras = [(r, d) for r, d in zip(regras, datas, strict=True) if d is not None]
    if not futuras:
        return None, None, None
    regra, data = min(futuras, key=lambda rd: rd[1])
    return None, regra.codigo, data


def _bloco(nome: CriterioDoCorte, p: PedidoSimulacao, datas: DatasDasRegras) -> tuple[Bloco, date]:
    """O bloco de regras pela leitura `nome` e a data de corte que ela usa."""
    ingresso, corte = {
        "mtprev": (p.ingresso_servico_publico, datas.corte),
        "filiacao": (p.ingresso_estado or p.ingresso_servico_publico, datas.corte),
        "dia_anterior": (p.ingresso_servico_publico, datas.corte_dia_anterior),
    }[nome]
    return (Bloco.TRANSICAO if ingresso <= corte else Bloco.GERAL), corte


def _aplicaveis(
    params: ParametrosAposentadoria, p: PedidoSimulacao, bloco: Bloco, corte: date
) -> tuple[RegraAposentadoria, ...]:
    return tuple(
        r
        for r in params.regras
        if r.bloco is bloco
        and p.categoria in r.categorias
        and (not r.carreira_ate_o_corte or p.ingresso_cargo <= corte)
    )


def simular(
    pedido: PedidoSimulacao, params: ParametrosAposentadoria, referencia: date
) -> Simulacao:
    datas = [pedido.nascimento, pedido.ingresso_servico_publico, pedido.ingresso_cargo]
    if pedido.ingresso_estado is not None:
        datas.append(pedido.ingresso_estado)
    if max(datas) > referencia:
        raise SimulacaoInvalida("data depois de hoje")
    t = _Tempos(pedido)
    if _dias_informados(pedido.tempo_especifico_anterior) > t.contribuicao(pedido.ingresso_cargo):
        raise SimulacaoInvalida("tempo específico anterior maior que a contribuição antes do cargo")

    compulsoria = _aniversario(pedido.nascimento, params.compulsoria)
    # Leituras que levam às mesmas regras são uma só, com os critérios juntos.
    grupos: dict[
        tuple[Bloco, tuple[str, ...]], tuple[list[Criterio], tuple[RegraAposentadoria, ...]]
    ] = {}
    for nome in _CRITERIOS:
        bloco, corte = _bloco(nome, pedido, params.datas)
        regras = _aplicaveis(params, pedido, bloco, corte)
        chave = (bloco, tuple(r.codigo for r in regras))
        grupos.setdefault(chave, ([], regras))[0].append(getattr(params.criterios_do_corte, nome))

    leituras = []
    divergem = len(grupos) > 1
    for (bloco, _), (criterios, regras) in grupos.items():
        resultados = [_resultado(r, t, params, referencia, compulsoria) for r in regras]
        melhor, proxima, _ = conclusao = _conclusao(
            regras, [r.cumpre_em for r in resultados], t, params, referencia
        )
        # A outra fonte só pesa quando muda o que a pessoa leva da simulação.
        pela_outra_fonte = [
            r.divergencias[0].cumpre_em if r.divergencias else r.cumpre_em for r in resultados
        ]
        divergem |= _conclusao(regras, pela_outra_fonte, t, params, referencia) != conclusao
        leituras.append(
            Leitura(
                criterios=criterios,
                bloco=bloco,
                regras=resultados,
                melhor_hoje=melhor,
                mais_proxima=proxima,
            )
        )
    return Simulacao(
        referencia=referencia,
        compulsoria_em=compulsoria,
        leituras=leituras,
        conflito_de_fontes=divergem,
    )

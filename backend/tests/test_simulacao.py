"""Casos C1 a C10 de docs/pesquisa/regras-previdenciarias-mt.md, avaliados em 2026-12-08, e as
fronteiras que o simulador decide."""

from datetime import date, timedelta
from typing import Any

import pytest

from plataforma.aplicacao.regras import carregar_regras_aposentadoria
from plataforma.contratos.simulacao import (
    Bloco,
    Leitura,
    ParametrosAposentadoria,
    PedidoSimulacao,
    ResultadoRegra,
    Simulacao,
)
from plataforma.nucleo.simulacao import SimulacaoInvalida, simular

REFERENCIA = date(2026, 12, 8)


def _simular(referencia: date = REFERENCIA, **campos: Any) -> Simulacao:
    campos.setdefault("ingresso_cargo", campos["ingresso_servico_publico"])
    campos.setdefault("contribuicao_anterior", {"anos": 0, "meses": 0})
    pedido = PedidoSimulacao.model_validate(campos)
    return simular(pedido, carregar_regras_aposentadoria(), referencia)


def _regra(leitura: Leitura, codigo: str) -> ResultadoRegra:
    return next(r for r in leitura.regras if r.codigo == codigo)


def test_c1_pedagio_da_integral_e_vence_os_pontos() -> None:
    s = _simular(
        nascimento="1962-03-15",
        sexo="homem",
        categoria="geral",
        ingresso_servico_publico="1990-02-01",
        contribuicao_anterior={"anos": 2, "meses": 2},
    )
    [leitura] = s.leituras
    pontos, pedagio = _regra(leitura, "pontos"), _regra(leitura, "pedagio")
    assert pontos.cumpre_hoje and pontos.provento is not None
    assert (pontos.provento.integral, pontos.provento.percentual) == (False, 98)
    assert pedagio.cumpre_hoje and pedagio.provento is not None and pedagio.provento.integral
    assert leitura.melhor_hoje == "pedagio"
    assert not s.conflito_de_fontes


def test_c2_professora_pelo_pedagio_do_professor() -> None:
    s = _simular(
        nascimento="1971-06-10",
        sexo="mulher",
        categoria="professor",
        ingresso_servico_publico="1998-03-01",
    )
    [leitura] = s.leituras
    assert not _regra(leitura, "pontos_professor").cumpre_hoje
    pedagio = _regra(leitura, "pedagio_professor")
    magisterio = next(q for q in pedagio.requisitos if q.tipo == "magisterio")
    # 923 dias de pedágio: a pesquisa trunca em 2,52 anos; aqui o ano arredonda.
    assert (magisterio.exigido, magisterio.pedagio) == (27.53, 2.53)
    assert leitura.melhor_hoje == "pedagio_professor"


def test_divergencia_que_nao_muda_a_conclusao_aparece_sem_conflito() -> None:
    # C2: pela cartilha (limite de 90 pontos) a regra de pontos chega antes, mas ela já se
    # aposenta hoje pelo pedágio; a divergência fica na regra e não acende o conflito.
    s = _simular(
        nascimento="1971-06-10",
        sexo="mulher",
        categoria="professor",
        ingresso_servico_publico="1998-03-01",
    )
    pontos = _regra(s.leituras[0], "pontos_professor")
    [divergencia] = pontos.divergencias
    assert divergencia.cumpre_em is not None and pontos.cumpre_em is not None
    assert divergencia.cumpre_em < pontos.cumpre_em
    assert not s.conflito_de_fontes


def test_c3_regra_geral_espera_os_dez_anos_de_servico_publico() -> None:
    s = _simular(
        nascimento="1961-01-20",
        sexo="homem",
        categoria="geral",
        ingresso_servico_publico="2022-05-02",
        contribuicao_anterior={"anos": 21, "meses": 5},
    )
    [leitura] = s.leituras
    assert leitura.bloco is Bloco.GERAL
    assert [r.codigo for r in leitura.regras] == ["geral"]
    geral = leitura.regras[0]
    assert geral.cumpre_em == date(2032, 5, 2)
    assert geral.provento is not None and geral.provento.media == "todas"
    assert (leitura.melhor_hoje, leitura.mais_proxima) == (None, "geral")
    assert s.compulsoria_em == date(2036, 1, 20)


def test_c4_quem_veio_de_outro_ente_tem_duas_leituras() -> None:
    s = _simular(
        nascimento="1966-09-01",
        sexo="mulher",
        categoria="geral",
        ingresso_servico_publico="2005-03-01",
        ingresso_estado="2021-02-15",
        ingresso_cargo="2021-02-15",
        contribuicao_anterior={"anos": 12, "meses": 0},
    )
    mtprev, filiacao = s.leituras
    assert mtprev.bloco is Bloco.TRANSICAO and mtprev.melhor_hoje == "pedagio"
    assert filiacao.bloco is Bloco.GERAL and filiacao.mais_proxima == "geral"
    assert _regra(filiacao, "geral").cumpre_em == date(2028, 9, 1)
    assert [c.fonte for c in filiacao.criterios] == ["EC estadual 92/2020, arts. 6º e 9º"]
    assert s.conflito_de_fontes


def test_c5_policial_sem_regra_hoje_ve_a_mais_proxima() -> None:
    s = _simular(
        nascimento="1975-02-10",
        sexo="homem",
        categoria="policial",
        ingresso_servico_publico="2000-07-01",
        contribuicao_anterior={"anos": 4, "meses": 0},
        tempo_especifico_anterior={"anos": 4, "meses": 0},
    )
    [leitura] = s.leituras
    assert leitura.melhor_hoje is None and leitura.mais_proxima == "policial_3"
    regra3 = _regra(leitura, "policial_3")
    assert regra3.cumpre_em is not None and (regra3.cumpre_em.year, regra3.cumpre_em.month) == (
        2029,
        6,
    )
    assert _regra(leitura, "policial_1").cumpre_em == date(2030, 2, 10)


def test_c6_policial_mulher_pela_regra_1_com_o_redutor() -> None:
    s = _simular(
        nascimento="1974-01-15",
        sexo="mulher",
        categoria="policial",
        ingresso_servico_publico="2003-03-01",
        contribuicao_anterior={"anos": 2, "meses": 0},
    )
    [leitura] = s.leituras
    regra1 = _regra(leitura, "policial_1")
    assert regra1.cumpre_hoje and regra1.provento is not None and regra1.provento.integral
    assert not _regra(leitura, "policial_3").cumpre_hoje
    # Os 49 anos da cartilha não mudam a regra 2: o pedágio é que falta.
    assert _regra(leitura, "policial_2").divergencias == []
    assert leitura.melhor_hoje == "policial_1"


def test_c10_pontos_com_integral_e_pedagio_ainda_nao() -> None:
    s = _simular(
        nascimento="1963-10-20",
        sexo="mulher",
        categoria="geral",
        ingresso_servico_publico="1999-05-03",
        contribuicao_anterior={"anos": 5, "meses": 5},
    )
    [leitura] = s.leituras
    pontos = _regra(leitura, "pontos")
    assert pontos.cumpre_hoje and pontos.provento is not None and pontos.provento.integral
    assert not _regra(leitura, "pedagio").cumpre_hoje
    assert leitura.melhor_hoje == "pontos"


def test_quem_cumpriu_os_pontos_em_dezembro_guarda_o_direito_na_virada() -> None:
    # Em 2026 a exigência sobe de 92 para 93 pontos: quem somou 92 em dezembro de 2025 segue
    # cumprindo em janeiro, e a linha mostra a exigência do ano em que cumpriu.
    pedido: dict[str, Any] = {
        "nascimento": "1965-12-01",
        "sexo": "mulher",
        "categoria": "geral",
        "ingresso_servico_publico": "1993-12-01",
    }
    em_janeiro = _simular(date(2026, 1, 2), **pedido)
    pontos = _regra(em_janeiro.leituras[0], "pontos")
    assert pontos.cumpre_em is not None and pontos.cumpre_em.year == 2025
    linha = next(q for q in pontos.requisitos if q.tipo == "pontos")
    assert linha.atual < 93
    assert (linha.exigido, linha.cumprido, pontos.cumpre_hoje) == (92, True, True)


@pytest.mark.parametrize(
    ("nascimento", "ingresso"),
    [("1966-03-01", "1996-03-01"), ("1970-01-01", "1995-12-31"), ("1972-07-15", "2001-02-10")],
)
def test_cumpre_em_e_o_primeiro_dia_que_cumpre(nascimento: str, ingresso: str) -> None:
    pedido: dict[str, Any] = {
        "nascimento": nascimento,
        "sexo": "mulher",
        "categoria": "geral",
        "ingresso_servico_publico": ingresso,
    }
    for codigo in ("pontos", "pedagio"):
        cumpre_em = _regra(_simular(**pedido).leituras[0], codigo).cumpre_em
        assert cumpre_em is not None
        no_dia = _regra(_simular(cumpre_em, **pedido).leituras[0], codigo)
        vespera = _regra(_simular(cumpre_em - timedelta(days=1), **pedido).leituras[0], codigo)
        assert no_dia.cumpre_hoje and all(q.cumprido for q in no_dia.requisitos)
        assert not vespera.cumpre_hoje


def test_ingresso_no_dia_do_corte_separa_a_leitura_do_dia_anterior() -> None:
    s = _simular(
        nascimento="1970-05-05",
        sexo="homem",
        categoria="geral",
        ingresso_servico_publico="2020-08-21",
    )
    mtprev, dia_anterior = s.leituras
    assert mtprev.bloco is Bloco.TRANSICAO
    assert dia_anterior.bloco is Bloco.GERAL
    assert s.conflito_de_fontes


def test_regra_3_do_policial_exige_a_carreira_ate_o_corte() -> None:
    s = _simular(
        nascimento="1980-01-01",
        sexo="homem",
        categoria="policial",
        ingresso_servico_publico="2005-01-01",
        ingresso_cargo="2021-01-01",
    )
    assert "policial_3" not in [r.codigo for r in s.leituras[0].regras]


def test_sem_regra_antes_dos_75_anos_nao_ha_data() -> None:
    s = _simular(
        nascimento="1960-01-01",
        sexo="homem",
        categoria="geral",
        ingresso_servico_publico="2026-01-05",
    )
    [leitura] = s.leituras
    assert s.compulsoria_em == date(2035, 1, 1)
    assert leitura.regras[0].cumpre_em is None
    assert (leitura.melhor_hoje, leitura.mais_proxima) == (None, None)


def test_data_no_futuro_e_recusada() -> None:
    with pytest.raises(SimulacaoInvalida):
        _simular(
            nascimento="1980-01-01",
            sexo="homem",
            categoria="geral",
            ingresso_servico_publico="2027-01-01",
        )


def test_tempo_especifico_maior_que_a_contribuicao_e_recusado() -> None:
    with pytest.raises(SimulacaoInvalida):
        _simular(
            nascimento="1980-01-01",
            sexo="mulher",
            categoria="professor",
            ingresso_servico_publico="2010-01-01",
            tempo_especifico_anterior={"anos": 3, "meses": 0},
        )


def test_regras_do_dominio_carregam_e_cobrem_as_tres_categorias() -> None:
    params = carregar_regras_aposentadoria()
    assert isinstance(params, ParametrosAposentadoria)
    for bloco in Bloco:
        cobertas = {c for r in params.regras if r.bloco is bloco for c in r.categorias}
        assert len(cobertas) == 3, bloco

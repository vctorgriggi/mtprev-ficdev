"""Conjunto público real (CADPREV): contrato, coletor sem rede e bronze → silver → gold no Postgres
de teste. As linhas imitam o formato da API, com números inventados."""

import json
from typing import Any

import httpx
import pytest
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.camadas import bronze, coleta, silver
from plataforma.camadas.conjuntos import CONJUNTOS
from plataforma.contratos.rpps_segurados import (
    GrupoSegurados,
    MassaRpps,
    PlanoRpps,
    RegistroRppsSegurados,
)
from plataforma.indicadores import consultas

RPPS = CONJUNTOS["rpps_segurados"]


def _linha(**muda: Any) -> dict[str, Any]:
    """Uma linha como a API entrega (campos e formatos reais, contagens inventadas)."""
    base: dict[str, Any] = {
        "nr_cnpj_entidade": "03507415000144",
        "sg_uf": "MT",
        "no_ente": "Governo do Estado do Mato Grosso",
        "dt_exercicio": 2025,
        "dt_envio": "2025-03-25 15:23:00.997",
        "te_situacao": "Documentos Digitalizados",
        "tp_plano": "Previdenciário",
        "tp_massa": "Civil",
        "cnpj_orgao": "03507415000144",
        "no_orgao": "SECRETARIA DE ESTADO DE PLANEJAMENTO E GESTÃO",
        "cd_populacao": 1410100,
        "tp_populacao": "Servidores",
        "no_cat_populacao": "DEMAIS SERVIDORES",
        "no_regra_enquadramento": "Sem critério diferenciado para aposentadoria",
        "no_criterio_aposentadoria": None,
        "qt_grupo_masc": 100,
        "vl_medio_base_calculo_masc": 5000.5,
        "qt_grupo_fem": 150,
        "vl_medio_base_calculo_fem": 4800.25,
    }
    return base | muda


def _jsonl(*linhas: dict[str, Any]) -> bytes:
    return "".join(json.dumps(linha, ensure_ascii=False) + "\n" for linha in linhas).encode()


def test_contrato_traduz_a_linha_da_api() -> None:
    r = RegistroRppsSegurados.model_validate(_linha())
    assert (r.exercicio, r.plano, r.massa, r.grupo) == (
        2025,
        PlanoRpps.PREVIDENCIARIO,
        MassaRpps.CIVIL,
        GrupoSegurados.ATIVOS,
    )
    assert str(r.enviado_em) == "2025-03-25"
    assert (r.quantidade_masculina, r.quantidade_feminina) == (100, 150)
    assert len(r.identificador) == 24


def test_militar_tem_o_grupo_na_categoria_e_sexo_vazio_conta_zero() -> None:
    r = RegistroRppsSegurados.model_validate(
        _linha(
            tp_massa="Militar",
            tp_plano="Mantidos pelo Tesouro",
            tp_populacao="Militares",
            no_cat_populacao="MILITARES - PENSIONISTAS",
            qt_grupo_fem=None,
        )
    )
    assert (r.plano, r.grupo, r.quantidade_feminina) == (
        PlanoRpps.MANTIDOS_PELO_TESOURO,
        GrupoSegurados.PENSIONISTAS,
        0,
    )


def test_identificador_so_repete_na_linha_identica() -> None:
    a = RegistroRppsSegurados.model_validate(_linha())
    assert RegistroRppsSegurados.model_validate(_linha()).identificador == a.identificador
    # Mesma chave aparente, outro grupo: a API não tem chave própria, a contagem distingue.
    outra = RegistroRppsSegurados.model_validate(_linha(qt_grupo_masc=3))
    assert outra.identificador != a.identificador
    # O andamento do envio muda depois; a massa é a mesma.
    andou = RegistroRppsSegurados.model_validate(_linha(te_situacao="Aguardando envio"))
    assert andou.identificador == a.identificador


@pytest.mark.parametrize(
    ("muda", "trecho"),
    [
        ({"tp_populacao": "Estagiários"}, "fora da lista conhecida"),
        ({"tp_massa": "Outra"}, "massa"),
        ({"qt_grupo_masc": -1}, "quantidade_masculina"),
        ({"dt_exercicio": 1990}, "exercicio"),
        ({"cnpj_orgao": "123"}, "orgao_cnpj"),
    ],
)
def test_contrato_recusa_com_motivo(muda: dict[str, Any], trecho: str) -> None:
    with pytest.raises(ValidationError, match=trecho):
        RegistroRppsSegurados.model_validate(_linha(**muda))


def _api(paginas: list[list[dict[str, Any]]], vistos: list[str]) -> httpx.MockTransport:
    def responder(pedido: httpx.Request) -> httpx.Response:
        vistos.append(str(pedido.url))
        offset = int(pedido.url.params["offset"])
        dados = paginas[offset // coleta.POR_PAGINA]
        corpo = {"success": True, "data": dados, "count": len(dados)}
        # Como a API: o corpo inteiro em latin-1.
        return httpx.Response(200, content=json.dumps(corpo, ensure_ascii=False).encode("latin-1"))

    return httpx.MockTransport(responder)


async def _sem_espera(_s: float) -> None:
    return None


async def test_coletor_pagina_corrige_o_texto_misto_e_sai_em_ordem_fixa(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(coleta, "POR_PAGINA", 2)
    # A API mistura: "Previdenciário" em latin-1 e "PÚBLICO" em UTF-8 dentro do latin-1.
    misto = "MAGISTRADOS, MEMBROS DO MIN. PÚBLICO".encode().decode("latin-1")
    paginas = [
        [_linha(qt_grupo_masc=2), _linha(no_cat_populacao=misto)],
        [_linha(qt_grupo_masc=1)],
    ]
    vistos: list[str] = []
    async with httpx.AsyncClient(transport=_api(paginas, vistos)) as cliente:
        primeira = await coleta.coletar_rpps_segurados(cliente, _sem_espera)
    assert [v.split("offset=")[1] for v in vistos] == ["0", "2"]
    assert primeira.registros == 3
    linhas = [json.loads(t) for t in primeira.conteudo.decode().splitlines()]
    categorias = {linha["no_cat_populacao"] for linha in linhas}
    assert "MAGISTRADOS, MEMBROS DO MIN. PÚBLICO" in categorias
    assert {linha["tp_plano"] for linha in linhas} == {"Previdenciário"}
    assert "Governo+do+Estado" in primeira.origem and "offset=0" in primeira.origem

    # A mesma resposta em outra ordem dá o mesmo arquivo: a bronze não ganha lote novo.
    paginas[0].reverse()
    async with httpx.AsyncClient(transport=_api(paginas, [])) as cliente:
        segunda = await coleta.coletar_rpps_segurados(cliente, _sem_espera)
    assert segunda.conteudo == primeira.conteudo


@pytest.mark.parametrize(
    "resposta",
    [
        httpx.Response(503),
        httpx.Response(200, content=b"<html>Human Verification</html>"),
        httpx.Response(200, json={"success": False, "error": "query"}),
        httpx.Response(200, json={"success": True, "data": []}),
    ],
)
async def test_coletor_falha_sem_devolver_nada(resposta: httpx.Response) -> None:
    transporte = httpx.MockTransport(lambda _p: resposta)
    async with httpx.AsyncClient(transport=transporte) as cliente:
        with pytest.raises(coleta.ErroColeta):
            await coleta.coletar_rpps_segurados(cliente, _sem_espera)


async def test_da_bronze_ao_quadro(sessao: AsyncSession) -> None:
    militar = {"tp_massa": "Militar", "tp_populacao": "Militares"}
    conteudo = _jsonl(
        # 2025, civis: 250 ativos (previdenciário) + 30 aposentados (financeiro).
        _linha(),
        _linha(
            tp_plano="Financeiro",
            tp_populacao="Aposentados",
            no_cat_populacao="DEMAIS SERVIDORES",
            qt_grupo_masc=10,
            qt_grupo_fem=20,
        ),
        # A mesma linha de novo: duplicada, vai para os rejeitados.
        _linha(),
        # Militares de 2025 repetidos em dois planos: contam uma vez, os do Tesouro.
        _linha(**militar, tp_plano="Mantidos pelo Tesouro", no_cat_populacao="MILITARES - ATIVOS"),
        _linha(**militar, tp_plano="Previdenciário", no_cat_populacao="MILITARES - ATIVOS"),
        # 2024 enviado duas vezes: só o último envio conta.
        _linha(dt_exercicio=2024, dt_envio="2024-03-01 10:00:00.000", qt_grupo_masc=999),
        _linha(dt_exercicio=2024, dt_envio="2024-03-25 21:24:57.113", qt_grupo_masc=7),
        # Fora do contrato: rejeitado com motivo.
        _linha(tp_populacao="Estagiários"),
    )
    carga = await bronze.carregar(sessao, RPPS, coleta.endereco(), conteudo)
    assert carga.novo
    assert await silver.refinar(sessao, RPPS) == silver.Refino(aceitos=6, rejeitados=2)
    motivos = (await sessao.scalars(text("SELECT motivo FROM silver.rejeitados"))).all()
    assert sorted(m.split(":")[0] for m in motivos) == ["duplicado", "registro"]

    quadro = await consultas.calcular(sessao, "rpps_segurados")
    linhas = {(r["exercicio"], r["massa"]): r for r in quadro.linhas}
    assert set(linhas) == {("2024", "civil"), ("2025", "civil"), ("2025", "militar")}
    assert linhas[("2024", "civil")]["ativos"] == 7 + 150
    assert linhas[("2025", "civil")] | {"coletado_em": None} == {
        "exercicio": "2025",
        "massa": "civil",
        "ativos": 250,
        "aposentados": 30,
        "pensionistas": 0,
        "total": 280,
        "enviado_em": "25/03/2025",
        "coletado_em": None,
    }
    assert linhas[("2025", "militar")]["ativos"] == 250
    assert linhas[("2025", "civil")]["coletado_em"] is not None
    assert quadro.versao_dados.startswith("rpps_segurados: 1 lote(s)")

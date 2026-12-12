from datetime import date

import httpx
import pytest

from api import Cliente, Falha, FalhaDaApi, Filtros


def _cliente(responder: httpx.MockTransport, token: str | None = "tk") -> Cliente:
    return Cliente("http://api", token, transporte=responder)


def test_vai_com_o_token_e_so_os_filtros_preenchidos() -> None:
    pedidos: list[httpx.Request] = []

    def responder(r: httpx.Request) -> httpx.Response:
        pedidos.append(r)
        return httpx.Response(200, json={"nome": "satisfacao_mensal", "linhas": []})

    filtros = Filtros(de=date(2026, 7, 15), categoria="ctc")
    _cliente(httpx.MockTransport(responder)).quadro("satisfacao_mensal", filtros)

    [pedido] = pedidos
    assert pedido.url.path == "/indicadores/satisfacao_mensal"
    assert dict(pedido.url.params) == {"de": "2026-07-15", "categoria": "ctc"}
    assert pedido.headers["authorization"] == "Bearer tk"


def test_sem_cookie_nem_chama_a_api() -> None:
    def responder(r: httpx.Request) -> httpx.Response:
        raise AssertionError("não devia chamar")

    with pytest.raises(FalhaDaApi) as e:
        _cliente(httpx.MockTransport(responder), token=None).catalogo()
    assert e.value.falha is Falha.SEM_SESSAO


@pytest.mark.parametrize(
    ("status", "falha"),
    [
        (401, Falha.SEM_SESSAO),
        (403, Falha.SEM_PERMISSAO),
        (428, Falha.TROCA_DE_SENHA),
        (422, Falha.INDISPONIVEL),
        (500, Falha.INDISPONIVEL),
    ],
)
def test_resposta_da_api_vira_a_falha_que_a_tela_explica(status: int, falha: Falha) -> None:
    transporte = httpx.MockTransport(lambda r: httpx.Response(status, json={"detail": "x"}))
    with pytest.raises(FalhaDaApi) as e:
        _cliente(transporte).catalogo()
    assert e.value.falha is falha


def test_api_fora_do_ar_e_indisponivel() -> None:
    def responder(r: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("recusada", request=r)

    with pytest.raises(FalhaDaApi) as e:
        _cliente(httpx.MockTransport(responder)).catalogo()
    assert e.value.falha is Falha.INDISPONIVEL

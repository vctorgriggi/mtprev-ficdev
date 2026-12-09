"""Complementação: o solicitante responde às pendências com protocolo e código, e o pedido volta
ao agente numa rodada nova. Dados fictícios."""

from collections.abc import Awaitable, Callable
from typing import Any

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.agente.processar import escrito_pelo_solicitante, montar_entrada
from plataforma.aplicacao import solicitacoes
from plataforma.contratos.enums import Perfil, SituacaoSolicitacao, TipoAtor
from plataforma.persistencia.modelos import ArquivoModelo, ComplementacaoModelo
from tests.conftest import FilaFalsa
from tests.test_anexos import CSV, PDF, _arquivos
from tests.test_revisao import _aguardando_revisao, _revisar

EntrarComo = Callable[[Perfil], Awaitable[dict[str, str]]]
PENDENCIAS = ("Certidão de óbito", "Documento que comprove o vínculo")


async def _aguardando_complementacao(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> dict[str, Any]:
    criada = await _aguardando_revisao(cliente, sessao, pendencias=PENDENCIAS)
    atendente = await entrar_como(Perfil.ATENDENTE)
    situacao = await _revisar(
        cliente,
        atendente,
        criada["protocolo"],
        decisao="aguardando_complementacao",
        justificativa="Faltam documentos.",
        pendencias=list(PENDENCIAS),
    )
    assert situacao == 204
    return criada


def _credenciais(criada: dict[str, Any]) -> dict[str, str]:
    return {"protocolo": criada["protocolo"], "codigo": criada["codigo_acompanhamento"]}


async def _contar(sessao: AsyncSession, modelo: Any) -> int:
    return int(await sessao.scalar(select(func.count()).select_from(modelo)) or 0)


async def test_complementacao_volta_ao_agente_com_texto_e_anexos(
    cliente: AsyncClient, sessao: AsyncSession, fila: FilaFalsa, entrar_como: EntrarComo
) -> None:
    criada = await _aguardando_complementacao(cliente, sessao, entrar_como)
    r = await cliente.post(
        "/solicitacoes/complementacao",
        data={**_credenciais(criada), "texto": "Sou cônjuge desde 2010."},
        files=_arquivos(("certidao.pdf", PDF), ("vinculo.csv", CSV)),
    )
    assert r.status_code == 204, r.text
    # A complementação é um job novo, não o mesmo id da abertura.
    assert fila.rodadas == [1, 3]

    sessao.expire_all()
    solicitacao = await solicitacoes.buscar(sessao, criada["protocolo"])
    assert solicitacao is not None
    assert solicitacao.situacao is SituacaoSolicitacao.EM_PROCESSAMENTO
    ultima = solicitacao.historico[-1]
    assert (ultima.de, ultima.ator_tipo) == (
        SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO,
        TipoAtor.SOLICITANTE,
    )
    [complementacao] = solicitacao.complementacoes
    assert complementacao.texto == "Sou cônjuge desde 2010."
    assert complementacao.pendencias == list(PENDENCIAS)
    assert [a.nome_original for a in complementacao.arquivos] == ["certidao.pdf", "vinculo.csv"]

    entrada = montar_entrada(solicitacao)
    assert [c.model_dump() for c in entrada.complementacoes] == [
        {
            "pendencias_pedidas": list(PENDENCIAS),
            "texto": "Sou cônjuge desde 2010.",
            "arquivos_enviados": 2,
        }
    ]
    # O ano que o solicitante escreveu na complementação pode entrar na minuta.
    assert "2010" in escrito_pelo_solicitante(solicitacao)


async def test_painel_ve_a_complementacao_e_de_onde_veio_cada_anexo(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    criada = await _aguardando_complementacao(cliente, sessao, entrar_como)
    await cliente.post(
        "/solicitacoes/complementacao",
        data=_credenciais(criada),
        files=_arquivos(("certidao.pdf", PDF)),
    )
    atendente = await entrar_como(Perfil.ATENDENTE)
    ficha = (await cliente.get(f"/solicitacoes/{criada['protocolo']}", headers=atendente)).json()
    [complementacao] = ficha["complementacoes"]
    assert (complementacao["texto"], complementacao["pendencias"]) == ("", list(PENDENCIAS))
    assert [(a["nome_original"], a["complementacao_id"]) for a in ficha["arquivos"]] == [
        ("certidao.pdf", complementacao["id"])
    ]


async def test_arquivo_ja_enviado_nao_entra_de_novo(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    criada = await _aguardando_complementacao(cliente, sessao, entrar_como)
    solicitacao = await solicitacoes.buscar(sessao, criada["protocolo"])
    assert solicitacao is not None
    r = await cliente.post(
        "/solicitacoes/complementacao",
        data=_credenciais(criada),
        files=_arquivos(("certidao.pdf", PDF), ("copia.pdf", PDF)),
    )
    assert r.status_code == 204
    assert await _contar(sessao, ArquivoModelo) == 1


async def test_sem_texto_nem_arquivo_e_recusado(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    criada = await _aguardando_complementacao(cliente, sessao, entrar_como)
    r = await cliente.post(
        "/solicitacoes/complementacao",
        data={**_credenciais(criada), "texto": "   "},
        files=_arquivos(),
    )
    assert r.status_code == 422
    assert "envie um texto ou um arquivo" in r.json()["detail"][0]["msg"]
    assert await _contar(sessao, ComplementacaoModelo) == 0


async def test_anexo_recusado_nao_move_o_pedido(
    cliente: AsyncClient, sessao: AsyncSession, fila: FilaFalsa, entrar_como: EntrarComo
) -> None:
    criada = await _aguardando_complementacao(cliente, sessao, entrar_como)
    r = await cliente.post(
        "/solicitacoes/complementacao",
        data={**_credenciais(criada), "texto": "Segue."},
        files=_arquivos(("foto.pdf", b"\xff\xd8\xff" + bytes(64))),
    )
    assert r.status_code == 422
    assert r.json()["detail"]["arquivos"][0]["motivo"] == "extensao_nao_confere"
    assert await _contar(sessao, ComplementacaoModelo) == 0
    assert fila.rodadas == [1]


async def test_codigo_errado_nao_complementa(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    criada = await _aguardando_complementacao(cliente, sessao, entrar_como)
    r = await cliente.post(
        "/solicitacoes/complementacao",
        data={"protocolo": criada["protocolo"], "codigo": "AAAA-AAAA", "texto": "Segue."},
    )
    assert r.status_code == 404
    assert await _contar(sessao, ComplementacaoModelo) == 0


async def test_pedido_que_nao_espera_o_solicitante_recusa(
    cliente: AsyncClient, sessao: AsyncSession, fila: FilaFalsa, entrar_como: EntrarComo
) -> None:
    criada = await _aguardando_complementacao(cliente, sessao, entrar_como)
    primeira = await cliente.post(
        "/solicitacoes/complementacao", data={**_credenciais(criada), "texto": "Segue."}
    )
    assert primeira.status_code == 204
    segunda = await cliente.post(
        "/solicitacoes/complementacao", data={**_credenciais(criada), "texto": "De novo."}
    )
    assert segunda.status_code == 409
    assert await _contar(sessao, ComplementacaoModelo) == 1
    assert fila.rodadas == [1, 3]

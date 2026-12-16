from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.agente.processar import montar_entrada
from plataforma.aplicacao import revisao, solicitacoes
from plataforma.auditoria import consultas
from plataforma.contratos.dicionario import DicionarioResposta, Pendencia, Verificacao
from plataforma.contratos.enums import Perfil, SituacaoSolicitacao, TipoAtor
from plataforma.nucleo.barreira import REGRA
from plataforma.persistencia.modelos import DicionarioRespostaModelo, UsuarioModelo
from plataforma.persistencia.sessao import fabrica_sessoes
from plataforma.worker import entregar_resposta, iniciar_processamento
from tests.conftest import FilaFalsa

EntrarComo = Callable[..., Awaitable[dict[str, str]]]

NOVA = {"servico": "MTP03", "texto": "Quais documentos para pensão por morte?"}
MINUTA = "Para a pensão por morte, apresente a certidão de óbito e os documentos do dependente."


async def _aguardando_revisao(
    cliente: AsyncClient,
    sessao: AsyncSession,
    minuta: str | None = MINUTA,
    pendencias: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Abre pelo portal e faz o papel do agente até a revisão."""
    criada = (await cliente.post("/solicitacoes", data=NOVA)).json()
    await propor_revisao(sessao, criada["protocolo"], minuta, pendencias)
    return dict(criada)


async def propor_revisao(
    sessao: AsyncSession,
    protocolo: str,
    minuta: str | None = MINUTA,
    pendencias: tuple[str, ...] = (),
) -> None:
    """Faz o papel do agente: grava o dicionário e propõe a revisão."""
    await iniciar_processamento({}, protocolo)
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    await revisao.gravar_dicionario(
        sessao,
        solicitacao,
        DicionarioResposta(
            protocolo=protocolo,
            categoria="MTP03",
            fontes=[
                {
                    "documento_id": "MTPREV-DOC-03",
                    "titulo": "Solicitar Benefício de Pensão por Morte",
                    "pagina": 2,
                    "trecho": "certidão de óbito",
                }
            ],
            minuta_resposta=minuta,
            pendencias=[Pendencia(descricao=d) for d in pendencias],
            verificacoes=[Verificacao(regra=REGRA, resultado="ok")],
            situacao=SituacaoSolicitacao.AGUARDANDO_REVISAO,
        ),
    )
    await solicitacoes.transicionar(
        sessao, solicitacao, SituacaoSolicitacao.AGUARDANDO_REVISAO, ator=TipoAtor.AGENTE
    )


async def _revisar(
    cliente: AsyncClient,
    cabecalho: dict[str, str],
    protocolo: str,
    versao: int = 1,
    **corpo: Any,
) -> int:
    r = await cliente.post(
        f"/solicitacoes/{protocolo}/revisao",
        json={**corpo, "versao": versao},
        headers=cabecalho,
    )
    return r.status_code


async def _editar(
    cliente: AsyncClient, cabecalho: dict[str, str], protocolo: str, versao: int, texto: str
) -> int:
    r = await cliente.put(
        f"/solicitacoes/{protocolo}/minuta",
        json={"versao": versao, "texto": texto},
        headers=cabecalho,
    )
    return r.status_code


async def _andamento(cliente: AsyncClient, criada: dict[str, Any]) -> dict[str, Any]:
    r = await cliente.post(
        "/solicitacoes/andamento",
        json={"protocolo": criada["protocolo"], "codigo": criada["codigo_acompanhamento"]},
    )
    assert r.status_code == 200, r.text
    return dict(r.json())


async def test_ficha_traz_o_dicionario(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    atendente = await entrar_como(Perfil.ATENDENTE)
    ficha = (await cliente.get(f"/solicitacoes/{protocolo}", headers=atendente)).json()
    assert ficha["dicionario"]["minuta_resposta"] == MINUTA
    assert ficha["dicionario"]["versao"] == 1


async def test_analista_aprova_e_o_worker_entrega(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo, fila: FilaFalsa
) -> None:
    criada = await _aguardando_revisao(cliente, sessao)
    protocolo = criada["protocolo"]
    assert (await _andamento(cliente, criada))["resposta"] is None

    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert await _revisar(cliente, analista, protocolo, decisao="aprovada") == 204
    assert fila.entregas == [protocolo]
    # Aprovada e ainda não entregue: para o cidadão, segue em análise e sem resposta.
    andamento = await _andamento(cliente, criada)
    assert (andamento["etapa"], andamento["resposta"]) == ("em_analise", None)

    assert await entregar_resposta({}, protocolo) == "respondida"
    assert (await entregar_resposta({}, protocolo)).startswith("ignorado")
    entregas = [
        e
        for e in await consultas.trilha(sessao, protocolo=protocolo)
        if e.etapa == "worker.entregar"
    ]
    assert [e.status for e in entregas] == ["ok"]
    andamento = await _andamento(cliente, criada)
    assert andamento["etapa"] == "respondido"
    assert andamento["resposta"] == MINUTA
    assert andamento["fontes"] == ["Solicitar Benefício de Pensão por Morte"]

    ficha = (await cliente.get(f"/solicitacoes/{protocolo}", headers=analista)).json()
    assert ficha["dicionario"]["revisao"]["responsavel_id"] == "analista_beneficios"
    assert ficha["dicionario"]["situacao"] == "respondida"
    assert ficha["historico"][-2]["perfil"] == "analista_beneficios"


@pytest.mark.parametrize("decisao", ["reprovada", "em_correcao"])
async def test_atendente_so_pede_complementacao(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo, decisao: str
) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    atendente = await entrar_como(Perfil.ATENDENTE)
    assert await _revisar(cliente, atendente, protocolo, decisao="aprovada") == 403
    assert await _revisar(cliente, atendente, protocolo, decisao=decisao, justificativa="x") == 403
    assert (
        await _revisar(
            cliente,
            atendente,
            protocolo,
            decisao="aguardando_complementacao",
            justificativa="Falta a certidão de óbito.",
            pendencias=["Certidão de óbito"],
        )
        == 204
    )


async def test_cidadao_ve_as_pendencias_que_o_revisor_confirmou(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    criada = await _aguardando_revisao(cliente, sessao, pendencias=("Certidão de óbito",))
    # Em revisão, a lista é proposta do agente: ninguém a conferiu ainda.
    assert (await _andamento(cliente, criada))["pendencias"] == []

    atendente = await entrar_como(Perfil.ATENDENTE)
    assert (
        await _revisar(
            cliente,
            atendente,
            criada["protocolo"],
            decisao="aguardando_complementacao",
            justificativa="O agente não pediu a prova do vínculo.",
            pendencias=["Certidão de óbito", "  Certidão de casamento  ", " "],
        )
        == 204
    )
    andamento = await _andamento(cliente, criada)
    assert andamento["etapa"] == "aguardando_complementacao"
    assert andamento["pendencias"] == ["Certidão de óbito", "Certidão de casamento"]


@pytest.mark.parametrize(
    ("decisao", "pendencias"),
    [
        ("aguardando_complementacao", []),
        ("aguardando_complementacao", [" "]),
        ("em_correcao", ["x"]),
    ],
)
async def test_pendencias_so_no_pedido_de_complementacao_e_nunca_vazias(
    cliente: AsyncClient,
    sessao: AsyncSession,
    entrar_como: EntrarComo,
    decisao: str,
    pendencias: list[str],
) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    corpo: dict[str, Any] = {"decisao": decisao, "justificativa": "x", "pendencias": pendencias}
    assert await _revisar(cliente, analista, protocolo, **corpo) == 422


@pytest.mark.parametrize("perfil", [Perfil.AUDITOR, Perfil.GESTOR, Perfil.ADMIN])
async def test_outros_perfis_nao_revisam(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo, perfil: Perfil
) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    cabecalho = await entrar_como(perfil)
    assert await _revisar(cliente, cabecalho, protocolo, decisao="aprovada") == 403


async def test_reprovar_descarta_a_minuta_e_devolve_ao_analista(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo, fila: FilaFalsa
) -> None:
    criada = await _aguardando_revisao(cliente, sessao)
    protocolo = criada["protocolo"]
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert await _revisar(cliente, analista, protocolo, decisao="reprovada") == 422
    assert (
        await _revisar(
            cliente, analista, protocolo, decisao="reprovada", justificativa="Fonte errada."
        )
        == 204
    )
    assert fila.entregas == []
    andamento = await _andamento(cliente, criada)
    assert (andamento["etapa"], andamento["resposta"]) == ("em_analise", None)

    ficha = (await cliente.get(f"/solicitacoes/{protocolo}", headers=analista)).json()
    assert ficha["situacao"] == "aguardando_revisao"
    assert [(h["para"], h["ator_tipo"]) for h in ficha["historico"][-2:]] == [
        ("reprovada", "humano"),
        ("aguardando_revisao", "sistema"),
    ]
    assert ficha["dicionario"]["versao"] == 2
    assert ficha["dicionario"]["minuta_resposta"] is None
    assert ficha["dicionario"]["revisao"] is None
    [barreira] = [v for v in ficha["dicionario"]["verificacoes"] if v["regra"] == REGRA]
    assert barreira["resultado"] == "inconclusivo"

    # A reprovada fica como estava, com a decisão; o analista escreve a resposta na versão nova.
    sessao.expire_all()
    anterior = await sessao.scalar(
        select(DicionarioRespostaModelo.conteudo).where(DicionarioRespostaModelo.versao == 1)
    )
    assert anterior is not None
    assert (anterior["minuta_resposta"], anterior["revisao"]["decisao"]) == (MINUTA, "reprovada")
    assert await _editar(cliente, analista, protocolo, 2, "Resposta do analista.") == 204
    # A resposta escrita à mão também espera outra pessoa.
    assert await _revisar(cliente, analista, protocolo, versao=3, decisao="aprovada") == 409
    outro = await entrar_como(Perfil.ANALISTA_BENEFICIOS, "outro.analista")
    assert await _revisar(cliente, outro, protocolo, versao=3, decisao="aprovada") == 204


async def test_correcao_volta_ao_agente_com_o_pedido_do_revisor(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo, fila: FilaFalsa
) -> None:
    criada = await _aguardando_revisao(cliente, sessao)
    protocolo = criada["protocolo"]
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    corpo: dict[str, Any] = {"decisao": "em_correcao", "justificativa": "Cite o prazo de 30 dias."}
    assert await _revisar(cliente, analista, protocolo, **corpo) == 204
    # A abertura foi uma rodada; a correção é outra, com outro id de job.
    assert len(set(fila.rodadas)) == 2

    assert await iniciar_processamento({}, protocolo) == "em_processamento"
    sessao.expire_all()
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    assert solicitacao.situacao is SituacaoSolicitacao.EM_PROCESSAMENTO
    assert solicitacao.historico[-1].de is SituacaoSolicitacao.EM_CORRECAO
    entrada = montar_entrada(solicitacao, await revisao.ultimo_dicionario(sessao, solicitacao))
    assert entrada.correcao is not None
    assert entrada.correcao.model_dump() == {
        "minuta_anterior": MINUTA,
        "pedido_do_revisor": "Cite o prazo de 30 dias.",
    }


async def test_sem_correcao_pedida_a_entrada_nao_traz_correcao(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    criada = await _aguardando_revisao(cliente, sessao)
    solicitacao = await solicitacoes.buscar(sessao, criada["protocolo"])
    assert solicitacao is not None
    anterior = await revisao.ultimo_dicionario(sessao, solicitacao)
    assert montar_entrada(solicitacao, anterior).correcao is None


async def test_so_revisa_o_que_aguarda_revisao(
    cliente: AsyncClient, entrar_como: EntrarComo
) -> None:
    protocolo = (await cliente.post("/solicitacoes", data=NOVA)).json()["protocolo"]
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert await _revisar(cliente, analista, protocolo, decisao="aprovada") == 409
    assert await _revisar(cliente, analista, "MTP-2026-999999", decisao="aprovada") == 404


async def test_sem_minuta_nao_aprova(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao, minuta=None))["protocolo"]
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert await _revisar(cliente, analista, protocolo, decisao="aprovada") == 409


async def test_nova_versao_preserva_a_anterior(cliente: AsyncClient, sessao: AsyncSession) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    atual = await revisao.ultimo_dicionario(sessao, solicitacao)
    assert atual is not None
    nova = await revisao.gravar_dicionario(
        sessao, solicitacao, atual.model_copy(update={"minuta_resposta": "Outra redação."})
    )
    assert nova.versao == 2
    ultimo = await revisao.ultimo_dicionario(sessao, solicitacao)
    assert ultimo is not None and ultimo.minuta_resposta == "Outra redação."


async def test_editar_gera_versao_que_precisa_de_nova_aprovacao(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo, fila: FilaFalsa
) -> None:
    criada = await _aguardando_revisao(cliente, sessao)
    protocolo = criada["protocolo"]
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)

    assert await _editar(cliente, analista, protocolo, 1, "  Texto revisado.  ") == 204
    ficha = (await cliente.get(f"/solicitacoes/{protocolo}", headers=analista)).json()
    d = ficha["dicionario"]
    assert d["versao"] == 2 and d["minuta_resposta"] == "Texto revisado."
    assert d["edicao"]["responsavel_id"] == "analista_beneficios"
    barreira = next(v for v in d["verificacoes"] if v["regra"] == REGRA)
    assert barreira["resultado"] == "inconclusivo"
    assert d["fontes"][0]["documento_id"] == "MTPREV-DOC-03"
    assert ficha["situacao"] == "aguardando_revisao"

    # A decisão sobre a versão que o revisor leu antes da edição não vale mais.
    assert ficha["autores_da_minuta"] == ["analista_beneficios"]
    outro = await entrar_como(Perfil.ANALISTA_BENEFICIOS, "outro.analista")
    assert await _revisar(cliente, outro, protocolo, versao=1, decisao="aprovada") == 409
    assert await _revisar(cliente, outro, protocolo, versao=2, decisao="aprovada") == 204
    await entregar_resposta({}, protocolo)
    assert (await _andamento(cliente, criada))["resposta"] == "Texto revisado."

    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    await sessao.refresh(solicitacao)
    anterior = await sessao.scalar(
        select(DicionarioRespostaModelo.conteudo).where(
            DicionarioRespostaModelo.solicitacao_id == solicitacao.id,
            DicionarioRespostaModelo.versao == 1,
        )
    )
    assert anterior is not None and anterior["minuta_resposta"] == MINUTA


@pytest.mark.parametrize("perfil", [Perfil.ANALISTA_BENEFICIOS, Perfil.CORINGA])
async def test_quem_escreveu_a_minuta_nao_a_aprova(
    cliente: AsyncClient,
    sessao: AsyncSession,
    entrar_como: EntrarComo,
    fila: FilaFalsa,
    perfil: Perfil,
) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    ana = await entrar_como(perfil, "ana")
    bia = await entrar_como(Perfil.ANALISTA_BENEFICIOS, "bia")
    caio = await entrar_como(Perfil.ANALISTA_BENEFICIOS, "caio")

    assert await _editar(cliente, ana, protocolo, 1, "Texto da Ana.") == 204
    assert await _revisar(cliente, ana, protocolo, versao=2, decisao="aprovada") == 409
    # A edição de outra pessoa por cima não devolve a aprovação à Ana: o texto dela está ali.
    assert await _editar(cliente, bia, protocolo, 2, "Texto da Ana, com ajuste.") == 204
    for autora in (ana, bia):
        assert await _revisar(cliente, autora, protocolo, versao=3, decisao="aprovada") == 409
    assert fila.entregas == []

    ficha = (await cliente.get(f"/solicitacoes/{protocolo}", headers=caio)).json()
    assert ficha["situacao"] == "aguardando_revisao"
    assert ficha["autores_da_minuta"] == ["ana", "bia"]
    assert await _revisar(cliente, caio, protocolo, versao=3, decisao="aprovada") == 204
    assert fila.entregas == [protocolo]


async def test_autor_devolve_e_volta_a_aprovar_o_que_o_agente_refez(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    ana = await entrar_como(Perfil.ANALISTA_BENEFICIOS, "ana")
    assert await _editar(cliente, ana, protocolo, 1, "Texto da Ana.") == 204
    corpo: dict[str, Any] = {"decisao": "em_correcao", "justificativa": "Refaça com o prazo."}
    assert await _revisar(cliente, ana, protocolo, versao=2, **corpo) == 204
    sessao.expire_all()
    await propor_revisao(sessao, protocolo)

    ficha = (await cliente.get(f"/solicitacoes/{protocolo}", headers=ana)).json()
    assert (ficha["dicionario"]["versao"], ficha["autores_da_minuta"]) == (3, [])
    assert await _revisar(cliente, ana, protocolo, versao=3, decisao="aprovada") == 204


async def test_editar_versao_antiga_e_recusado(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert await _editar(cliente, analista, protocolo, 1, "Primeira edição.") == 204
    assert await _editar(cliente, analista, protocolo, 1, "Edição concorrente.") == 409


async def test_so_analista_edita_e_so_em_revisao(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    atendente = await entrar_como(Perfil.ATENDENTE)
    assert await _editar(cliente, atendente, protocolo, 1, "Texto.") == 403
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert await _editar(cliente, analista, protocolo, 1, "   ") == 422
    novo = (await cliente.post("/solicitacoes", data=NOVA)).json()["protocolo"]
    assert await _editar(cliente, analista, novo, 1, "Texto.") == 409


@pytest.mark.parametrize("leu_antes", [True, False])
async def test_edicao_que_cruza_com_a_aprovacao_nao_fica_por_cima(
    cliente: AsyncClient,
    sessao: AsyncSession,
    entrar_como: EntrarComo,
    monkeypatch: pytest.MonkeyPatch,
    leu_antes: bool,
) -> None:
    """Dois analistas com a mesma ficha aberta: um aprova a v1 enquanto o outro salva a v2.
    `leu_antes`: a edição leu a v1 antes de a aprovação confirmar, e confirma depois."""
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    async with fabrica_sessoes()() as quem_edita, fabrica_sessoes()() as quem_aprova:
        editando = await solicitacoes.buscar(quem_edita, protocolo)
        aprovando = await solicitacoes.buscar(quem_aprova, protocolo)
        assert editando is not None and aprovando is not None
        lida = await revisao.ultimo_dicionario(quem_edita, editando)
        analista = await quem_aprova.scalar(
            select(UsuarioModelo).where(UsuarioModelo.login == "analista_beneficios")
        )
        assert analista is not None
        await revisao.revisar(quem_aprova, aprovando, analista, "aprovada", None, versao=1)
        if leu_antes:

            async def a_que_leu(*_: object) -> DicionarioResposta | None:
                return lida

            monkeypatch.setattr(revisao, "ultimo_dicionario", a_que_leu)
        with pytest.raises(revisao.VersaoDesatualizada):
            await revisao.editar_minuta(
                quem_edita, editando, analista, versao=1, texto="Texto que ninguém aprovou."
            )

    monkeypatch.undo()
    sessao.expire_all()
    versoes = await sessao.scalars(
        select(DicionarioRespostaModelo.versao).order_by(DicionarioRespostaModelo.versao)
    )
    assert list(versoes) == [1]
    assert await entregar_resposta({}, protocolo) == "respondida"


async def test_decisoes_do_servidor_entram_na_trilha_com_quem_decidiu(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    criada = await _aguardando_revisao(cliente, sessao)
    protocolo = criada["protocolo"]
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert await _editar(cliente, analista, protocolo, 1, "Texto revisado.") == 204
    # Versão já decidida não ganha uma segunda anotação: a 409 não grava nada.
    assert await _revisar(cliente, analista, protocolo, versao=1, decisao="aprovada") == 409
    outro = await entrar_como(Perfil.ANALISTA_BENEFICIOS, "outro.analista")
    assert await _revisar(cliente, outro, protocolo, versao=2, decisao="aprovada") == 204

    humanas = [
        (e.etapa, e.ferramenta, e.responsavel)
        for e in await consultas.trilha(sessao, protocolo=protocolo)
        if e.ator is TipoAtor.HUMANO
    ]
    assert humanas == [
        ("revisao.editar", "versão 2", "analista_beneficios"),
        ("revisao.decidir", "aprovada", "outro.analista"),
    ]

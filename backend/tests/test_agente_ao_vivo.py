"""O agente trabalhando na ficha: os passos gravados na trilha e a rota que os lê."""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.agente.contratos import ChamadaFerramenta
from plataforma.agente.modelo import ferramentas
from plataforma.auditoria import consultas, passos
from plataforma.auditoria.registro import chamadas_ao_vivo
from plataforma.contratos.enums import Perfil, SituacaoSolicitacao, StatusEvento
from plataforma.nucleo.barreira import Evidencia
from plataforma.persistencia.modelos import EventoAuditoriaModelo
from tests.test_agente import PEDIDO, Falso, _proposta, _rodar

S = SituacaoSolicitacao
INICIO = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


def _evento(
    etapa: str,
    segundos: float,
    *,
    ferramenta: str | None = None,
    resumo: dict[str, Any] | None = None,
    duracao: float = 1,
    status: StatusEvento = StatusEvento.OK,
    erro: str | None = None,
) -> EventoAuditoriaModelo:
    inicio = INICIO + timedelta(seconds=segundos)
    return EventoAuditoriaModelo(
        id=int(segundos * 10),
        etapa=etapa,
        ferramenta=ferramenta,
        fontes=[],
        inicio=inicio,
        fim=inicio + timedelta(seconds=duracao),
        duracao_ms=int(duracao * 1000),
        tentativa=1,
        status=status,
        erro=erro,
        resumo=resumo,
    )


def _montar(
    situacao: SituacaoSolicitacao, eventos: list[EventoAuditoriaModelo], **extra: Any
) -> Any:
    return passos.montar(
        situacao,
        desde=extra.get("desde", INICIO),
        eventos=eventos,
        tem_anexos=extra.get("tem_anexos", False),
        servicos={"MTP03": "Pensão por morte"},
    )


def test_passos_saem_em_palavras_na_ordem_em_que_terminaram() -> None:
    # A proposta começa antes das ferramentas que o modelo chama e termina depois delas.
    eventos = [
        _evento(
            "agente.propor",
            1,
            duracao=8,
            resumo={"minuta": True, "fontes": 2, "pendencias": 1, "rodadas": 1},
        ),
        _evento(
            "ingestao.extrair",
            0,
            duracao=0.5,
            resumo={
                "anexos": [
                    {
                        "formato": "pdf",
                        "metodo": "ocr:tesseract",
                        "sucesso": True,
                        "trechos": 14,
                        "tabelas": 0,
                    }
                ]
            },
        ),
        _evento("agente.ferramenta", 2, ferramenta="consultar_servico", resumo={"codigo": "mtp03"}),
        _evento(
            "agente.ferramenta",
            3,
            ferramenta="buscar_acervo",
            resumo={"pergunta": "documentos da pensão"},
        ),
        _evento(
            "agente.verificar",
            9.5,
            resumo={
                "verificacoes": [
                    {"regra": "Barreira: todo dado da minuta tem origem", "resultado": "ok"}
                ]
            },
        ),
        _evento("agente.encaminhar", 11),
    ]
    execucao = _montar(S.AGUARDANDO_REVISAO, eventos)

    assert not execucao.em_andamento and execucao.agora is None
    assert [(p.tipo, p.titulo) for p in execucao.passos] == [
        ("leitura", "Leu 1 anexo"),
        ("ficha", "Consultou a ficha do serviço MTP03"),
        ("busca", "Buscou no acervo"),
        ("redacao", "Redigiu a minuta"),
        ("verificacao", "Conferiu a minuta: todo dado tem origem"),
        ("encaminhamento", "Encaminhou ao analista de benefícios"),
    ]
    leitura, ficha, busca, redacao, *_ = execucao.passos
    assert leitura.detalhe == "PDF lido por OCR, 14 trechos"
    assert ficha.detalhe == "Pensão por morte"
    assert busca.detalhe == "“documentos da pensão”"
    assert redacao.detalhe == "2 trechos citados, 1 pendência"


def test_barreira_e_abstencao_aparecem_como_tais() -> None:
    eventos = [
        _evento(
            "agente.barreira",
            1,
            ferramenta="barreira",
            resumo={"problemas": ['"45 dias": nenhum trecho citado traz esse número']},
        ),
        _evento("agente.propor", 0, duracao=5, resumo={"minuta": False, "rodadas": 2}),
        _evento(
            "agente.verificar",
            6,
            resumo={
                "verificacoes": [
                    {"regra": "Barreira: todo dado da minuta tem origem", "resultado": "falhou"}
                ]
            },
        ),
    ]
    barreira, proposta, verificacao = _montar(S.AGUARDANDO_REVISAO, eventos).passos
    assert barreira.tipo == "barreira" and "45 dias" in (barreira.detalhe or "")
    assert proposta.titulo == "Não achou base para responder"
    assert (verificacao.tipo, verificacao.titulo) == (
        "barreira",
        "A barreira retirou a minuta: há dado sem origem",
    )


def test_so_entra_a_ultima_rodada_e_etapa_sem_resumo_mostra_so_o_nome() -> None:
    antiga = _evento("agente.encaminhar", -600)
    decisao = _evento("revisao.decidir", 5)
    sem_resumo = _evento("agente.propor", 1)
    [passo] = _montar(S.AGUARDANDO_REVISAO, [antiga, decisao, sem_resumo]).passos
    assert (passo.titulo, passo.detalhe) == ("O agente analisou o pedido", None)


def test_etapa_que_falhou_traz_o_erro() -> None:
    falha = _evento(
        "agente.propor", 0, status=StatusEvento.ERRO, erro="FalhaDoModelo: saída fora do esquema"
    )
    [passo] = _montar(S.EM_PROCESSAMENTO, [falha]).passos
    assert passo.tipo == "erro" and passo.detalhe == "FalhaDoModelo: saída fora do esquema"


def test_o_que_o_agente_faz_agora() -> None:
    leitura = _evento("ingestao.extrair", 0, resumo={"anexos": []})
    proposta = _evento("agente.propor", 1)
    assert _montar(S.RECEBIDA, []).agora == "Na fila do agente"
    assert _montar(S.EM_PROCESSAMENTO, [], tem_anexos=True).agora == "Lendo os anexos"
    assert _montar(S.EM_PROCESSAMENTO, [leitura], tem_anexos=True).agora == (
        "O agente está analisando o pedido"
    )
    assert _montar(S.EM_PROCESSAMENTO, [leitura, proposta]).agora == "Conferindo a minuta"


def test_na_fila_a_rodada_anterior_nao_aparece() -> None:
    # Devolvida para correção, a rodada velha fica na trilha; a ficha espera a nova.
    antiga = [_evento("agente.propor", 1), _evento("agente.encaminhar", 3)]
    execucao = _montar(S.EM_CORRECAO, antiga)
    assert execucao.em_andamento and execucao.passos == []
    assert execucao.agora == "O agente vai refazer a minuta com a observação do analista"


async def test_chamada_de_ferramenta_e_gravada_enquanto_o_agente_roda(
    sessao: AsyncSession,
) -> None:
    evidencias: list[Evidencia] = []
    chamadas: list[ChamadaFerramenta] = []
    [consultar] = ferramentas(evidencias, None, chamadas)
    async with chamadas_ao_vivo(protocolo="MTP-2026-999999") as gravadas:
        # O Agno roda a ferramenta síncrona em outra thread.
        await asyncio.to_thread(consultar, "MTP03")
        await asyncio.sleep(0.2)
        [gravada] = await consultas.trilha(sessao, protocolo="MTP-2026-999999")
        assert (gravada.etapa, gravada.ferramenta) == ("agente.ferramenta", "consultar_servico")
        assert gravada.resumo == {"codigo": "MTP03"}
    assert gravadas.faltam(chamadas) == []


async def test_busca_do_modelo_fica_gravada_mascarada(sessao: AsyncSession) -> None:
    async def buscador(pergunta: str) -> list[Any]:
        return []

    chamadas: list[ChamadaFerramenta] = []
    _, buscar = ferramentas([], buscador, chamadas)
    async with chamadas_ao_vivo(protocolo="MTP-2026-999998"):
        await buscar("pensão do CPF 123.456.789-09")
    [gravada] = await consultas.trilha(sessao, protocolo="MTP-2026-999998")
    assert gravada.resumo == {"pergunta": "pensão do CPF [CPF]"}


async def test_rota_mostra_o_agente_na_ficha(
    cliente: AsyncClient,
    sessao: AsyncSession,
    entrar_como: Callable[[Perfil], Awaitable[dict[str, str]]],
) -> None:
    falso = Falso(_proposta(minuta="O prazo é de 45 dias."), depois=_proposta())
    _, s = await _rodar(cliente, sessao, falso, PEDIDO)
    cabecalho = await entrar_como(Perfil.ATENDENTE)

    r = await cliente.get(f"/solicitacoes/{s.protocolo}/agente", headers=cabecalho)
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["em_andamento"] is False
    # A primeira rodada consultou a ficha, a barreira pediu a segunda chance, e o modelo refez.
    assert [p["tipo"] for p in corpo["passos"]] == [
        "ficha",
        "barreira",
        "ficha",
        "redacao",
        "verificacao",
        "encaminhamento",
    ]
    redacao = corpo["passos"][3]
    assert redacao["detalhe"].endswith("na segunda tentativa")


async def test_rota_do_agente_exige_perfil_da_fila(
    cliente: AsyncClient,
    sessao: AsyncSession,
    entrar_como: Callable[[Perfil], Awaitable[dict[str, str]]],
) -> None:
    _, s = await _rodar(cliente, sessao, Falso(), PEDIDO)
    gestor = await entrar_como(Perfil.GESTOR)
    r = await cliente.get(f"/solicitacoes/{s.protocolo}/agente", headers=gestor)
    assert r.status_code == 403

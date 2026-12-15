"""O agente sem modelo: um proponente falso no lugar do Agno, e o resto de verdade."""

import asyncio
from datetime import UTC, datetime
from typing import Any

import pytest
from arq import Retry
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.acervo.indice import TrechoEncontrado
from plataforma.agente.contratos import (
    CampoInformado,
    ChamadaFerramenta,
    Entrada,
    Proposicao,
    Proposta,
    TrechoCitado,
)
from plataforma.agente.ferramentas import consultar_servico
from plataforma.agente.modelo import ferramentas
from plataforma.aplicacao import revisao, solicitacoes
from plataforma.auditoria import consultas
from plataforma.contratos.enums import CodigoServico
from plataforma.nucleo.barreira import REGRA, Evidencia
from plataforma.worker import iniciar_processamento

PEDIDO = {"servico": "MTP03", "texto": "Meu marido faleceu. Quais documentos levo para a pensão?"}
MINUTA = "Sinto muito pela sua perda. O prazo de análise é de até 30 dias corridos."


def _proposta(**mudancas: Any) -> Proposta:
    base = Proposta(
        categoria=CodigoServico.MTP03,
        tipo_pedido="informacao",
        campos=[CampoInformado(nome="vinculo", valor="cônjuge", trecho="Meu marido faleceu")],
        pendencias=[],
        conclusao="Informa o prazo da pensão.",
        fundamentos=["Prazo da ficha MTP03"],
        fontes=[TrechoCitado(documento_id="MTPREV-DOC-03", trecho="- Até 30 dias corridos")],
        minuta=MINUTA,
    )
    return base.model_copy(update=mudancas)


class Falso:
    """`depois`: o que o modelo propõe da segunda chamada em diante (a da segunda chance)."""

    def __init__(
        self, proposta: Proposta | None = None, erro: bool = False, depois: Proposta | None = None
    ) -> None:
        self.proposta = proposta or _proposta()
        self.depois = depois or self.proposta
        self.erro = erro
        self.entradas: list[Entrada] = []

    async def __call__(self, entrada: Entrada) -> Proposicao:
        self.entradas.append(entrada)
        if self.erro:
            raise RuntimeError("modelo fora do ar")
        agora = datetime.now(UTC)
        # Toda rodada consulta a ficha, como o modelo costuma fazer.
        chamada = ChamadaFerramenta(
            "consultar_servico", {"codigo": "MTP03"}, agora, agora, ["MTPREV-DOC-03"]
        )
        return Proposicao(
            proposta=self.depois if len(self.entradas) > 1 else self.proposta, chamadas=[chamada]
        )


async def _rodar(
    cliente: AsyncClient,
    sessao: AsyncSession,
    falso: Falso,
    pedido: dict[str, str] = PEDIDO,
) -> tuple[str, Any]:
    protocolo = (await cliente.post("/solicitacoes", data=pedido)).json()["protocolo"]
    resultado = await iniciar_processamento({"proponente": falso, "job_try": 1}, protocolo)
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    await sessao.refresh(solicitacao)
    return resultado, solicitacao


async def test_minuta_com_fonte_vai_para_revisao(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    falso = Falso()
    resultado, s = await _rodar(cliente, sessao, falso)
    assert resultado == "aguardando_revisao"
    assert s.situacao == "aguardando_revisao"
    assert s.historico[-1].ator_tipo == "agente"

    d = await revisao.ultimo_dicionario(sessao, s)
    assert d is not None and d.minuta_resposta == MINUTA
    assert d.fontes[0].titulo == "Solicitar Benefício de Pensão por Morte (ficha PDF)"
    assert d.fontes[0].trecho == "Até 30 dias corridos"
    assert d.dados_extraidos["vinculo"].origem.trecho == "Meu marido faleceu"
    barreira = next(v for v in d.verificacoes if v.regra == REGRA)
    assert barreira.resultado == "ok"

    propor, ferramenta, verificar, encaminhar = await consultas.trilha(
        sessao, protocolo=s.protocolo
    )
    assert (propor.etapa, propor.ator, propor.status) == ("agente.propor", "agente", "ok")
    assert propor.fontes == ["MTPREV-DOC-03"]
    assert propor.hash_entrada and propor.hash_saida
    assert (ferramenta.etapa, ferramenta.ferramenta, ferramenta.ator) == (
        "agente.ferramenta",
        "consultar_servico",
        "agente",
    )
    assert ferramenta.fontes == ["MTPREV-DOC-03"] and ferramenta.hash_entrada
    assert (verificar.etapa, verificar.ferramenta, verificar.ator) == (
        "agente.verificar",
        "verificar_documentacao, barreira",
        "sistema",
    )
    assert (encaminhar.etapa, encaminhar.ferramenta, encaminhar.status) == (
        "agente.encaminhar",
        "revisao.propor_minuta",
        "ok",
    )


async def test_trecho_da_ficha_diz_que_vem_da_ficha(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    # A ficha junta linhas de vários documentos: o revisor não pode ler a linha como se estivesse,
    # literalmente, no documento citado.
    _, s = await _rodar(cliente, sessao, Falso())
    d = await revisao.ultimo_dicionario(sessao, s)
    assert d is not None
    assert (d.fontes[0].documento_id, d.fontes[0].secao) == (
        "MTPREV-DOC-03",
        "Ficha do serviço MTP03, no catálogo",
    )


async def test_entrada_do_modelo_e_minimizada(cliente: AsyncClient, sessao: AsyncSession) -> None:
    falso = Falso()
    await _rodar(cliente, sessao, falso, {**PEDIDO, "cpf": "12345678909"})
    entrada = falso.entradas[0].model_dump_json()
    assert "12345678909" not in entrada
    ficha = consultar_servico(CodigoServico.MTP03)
    assert ficha is not None and falso.entradas[0].ficha_do_servico == ficha.texto


async def test_texto_livre_chega_ao_modelo_sem_dado_pessoal(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    falso = Falso()
    texto = "Meu marido faleceu. CPF 123.456.789-00, telefone (65) 99999-0000, fulana@exemplo.com"
    await _rodar(cliente, sessao, falso, {**PEDIDO, "texto": texto})
    entrada = falso.entradas[0].texto_do_solicitante
    assert entrada == "Meu marido faleceu. CPF [CPF], telefone [telefone], [e-mail]"


async def test_dado_inventado_tira_a_minuta(cliente: AsyncClient, sessao: AsyncSession) -> None:
    falso = Falso(_proposta(minuta="O prazo é de 45 dias."))
    _, s = await _rodar(cliente, sessao, falso)
    assert len(falso.entradas) == 2  # a segunda chance repetiu o erro
    d = await revisao.ultimo_dicionario(sessao, s)
    assert d is not None and d.minuta_resposta is None
    barreira = next(v for v in d.verificacoes if v.regra == REGRA)
    assert barreira.resultado == "falhou" and "45" in barreira.detalhe
    assert s.situacao == "aguardando_revisao"


async def test_minuta_barrada_tem_uma_segunda_chance_com_o_que_a_barreira_achou(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    falso = Falso(_proposta(minuta="O prazo é de 45 dias."), depois=_proposta())
    _, s = await _rodar(cliente, sessao, falso)

    primeira, segunda = falso.entradas
    assert primeira.revisar == []
    assert any("45" in p for p in segunda.revisar)
    d = await revisao.ultimo_dicionario(sessao, s)
    assert d is not None and d.minuta_resposta == MINUTA
    assert next(v for v in d.verificacoes if v.regra == REGRA).resultado == "ok"
    eventos = await consultas.trilha(sessao, protocolo=s.protocolo)
    assert [e.etapa for e in eventos].count("agente.ferramenta") == 2  # uma por rodada


async def test_abstencao_nao_tem_segunda_chance(cliente: AsyncClient, sessao: AsyncSession) -> None:
    falso = Falso(_proposta(minuta=None, fontes=[]))
    await _rodar(cliente, sessao, falso)
    assert len(falso.entradas) == 1


async def test_fonte_fora_do_manifesto_tira_a_minuta(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    falso = Falso(_proposta(fontes=[TrechoCitado(documento_id="MTPREV-DOC-99", trecho="Prazo")]))
    _, s = await _rodar(cliente, sessao, falso)
    d = await revisao.ultimo_dicionario(sessao, s)
    assert d is not None and d.minuta_resposta is None and d.fontes == []


async def test_abstencao_e_servico_divergente_ficam_para_o_revisor(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    falso = Falso(
        _proposta(minuta=None, categoria=CodigoServico.MTP01, fontes=[], conclusao="Sem base.")
    )
    _, s = await _rodar(cliente, sessao, falso)
    d = await revisao.ultimo_dicionario(sessao, s)
    assert d is not None and d.minuta_resposta is None
    regras = {v.regra: v.resultado for v in d.verificacoes}
    assert regras["Base para responder"] == "falhou"
    assert regras["Serviço escolhido pelo solicitante"] == "inconclusivo"


async def test_falha_do_modelo_tenta_de_novo_e_depois_vira_erro(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    protocolo = (await cliente.post("/solicitacoes", data=PEDIDO)).json()["protocolo"]
    falso = Falso(erro=True)
    with pytest.raises(Retry):
        await iniciar_processamento({"proponente": falso, "job_try": 1}, protocolo)
    assert await iniciar_processamento({"proponente": falso, "job_try": 3}, protocolo) == (
        "erro_processamento"
    )
    s = await solicitacoes.buscar(sessao, protocolo)
    assert s is not None and s.situacao == "erro_processamento"
    assert [h.para for h in s.historico] == [
        "recebida",
        "em_processamento",
        "erro_processamento",
    ]
    eventos = await consultas.trilha(sessao, protocolo=protocolo)
    assert [(e.etapa, e.status, e.tentativa) for e in eventos] == [
        ("agente.propor", "erro", 1),
        ("agente.propor", "erro", 3),
    ]
    assert eventos[0].erro == "RuntimeError: modelo fora do ar"


def test_conferencia_de_anexos_concorda_em_numero() -> None:
    from plataforma.agente.ferramentas import verificar_documentacao
    from plataforma.contratos.enums import CodigoServico

    [um] = verificar_documentacao(CodigoServico.MTP03, 1)
    [dois] = verificar_documentacao(CodigoServico.MTP03, 2)
    assert um.detalhe.startswith("1 anexo recebido;")
    assert dois.detalhe.startswith("2 anexos recebidos;")


def test_ferramenta_do_modelo_anota_a_chamada_com_as_fontes() -> None:
    evidencias: list[Evidencia] = []
    chamadas: list[ChamadaFerramenta] = []
    [consultar] = ferramentas(evidencias, None, chamadas)
    consultar("mtp03")
    consultar("MTP99")

    achou, nao_achou = chamadas
    assert (achou.nome, achou.argumentos, achou.erro) == (
        "consultar_servico",
        {"codigo": "mtp03"},
        None,
    )
    assert "MTPREV-DOC-03" in achou.fontes
    assert achou.inicio <= achou.fim
    assert (nao_achou.argumentos, nao_achou.fontes) == ({"codigo": "MTP99"}, [])


async def test_chamadas_em_paralelo_levam_so_as_proprias_fontes() -> None:
    # O modelo pede as duas de uma vez: a ficha entra nas evidências enquanto a busca espera.
    buscando = asyncio.Event()

    async def buscador(pergunta: str) -> list[TrechoEncontrado]:
        buscando.set()
        await asyncio.sleep(0.05)
        return [TrechoEncontrado("MTPREV-DOC-99", "Cartilha", "v1", 3, None, "trecho", 0.1)]

    evidencias: list[Evidencia] = []
    chamadas: list[ChamadaFerramenta] = []
    consultar, buscar = ferramentas(evidencias, buscador, chamadas)

    async def consultar_durante_a_busca() -> None:
        await buscando.wait()
        await asyncio.to_thread(consultar, "MTP03")

    await asyncio.gather(buscar("documentos da pensão"), consultar_durante_a_busca())
    busca, ficha = sorted(chamadas, key=lambda c: c.nome)
    assert busca.fontes == ["MTPREV-DOC-99"]
    assert "MTPREV-DOC-99" not in ficha.fontes and "MTPREV-DOC-03" in ficha.fontes
    # A barreira continua vendo tudo o que as duas devolveram.
    assert {d for e in evidencias for d in e.documentos} == {*ficha.fontes, "MTPREV-DOC-99"}


async def test_ferramenta_que_falha_fica_anotada_com_o_erro() -> None:
    async def buscador_fora_do_ar(pergunta: str) -> Any:
        raise ConnectionError("banco fora do ar")

    chamadas: list[ChamadaFerramenta] = []
    _, buscar = ferramentas([], buscador_fora_do_ar, chamadas)
    with pytest.raises(ConnectionError):
        await buscar("prazo da pensão")
    [chamada] = chamadas
    assert (chamada.nome, chamada.erro) == ("buscar_acervo", "ConnectionError: banco fora do ar")

"""Relatório gerencial (RF08, RF09) com um redator falso: nenhuma chamada paga. Os indicadores
vêm dos mesmos atendimentos de `test_indicadores`, carregados pela bronze."""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import date
from decimal import Decimal

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.agente.contratos import Metricas
from plataforma.aplicacao.autenticacao import gravar_usuario
from plataforma.auditoria import consultas as auditoria
from plataforma.auditoria import passos_relatorio
from plataforma.camadas import bronze, silver
from plataforma.camadas.conjuntos import CONJUNTOS
from plataforma.contratos.enums import (
    DecisaoRelatorio,
    Perfil,
    SituacaoRelatorio,
    StatusEvento,
    TipoAtor,
)
from plataforma.indicadores import consultas
from plataforma.indicadores.esquemas import Filtros
from plataforma.indicadores.quadros import QUADROS_DO_RELATORIO
from plataforma.persistencia.modelos import RelatorioModelo, UsuarioModelo
from plataforma.relatorios import estados, servico
from plataforma.relatorios.minuta import EntradaMinuta, Minuta, Redigida
from plataforma.relatorios.rotas import obter_redator
from plataforma.relatorios.verificacao import verificar
from tests.test_indicadores import LINHAS

S = SituacaoRelatorio
D = DecisaoRelatorio

# Só números dos quadros: 3 de julho e 2 de agosto (satisfacao_mensal), 66,7% de resolução em
# ctc (0,6667) entre os 3 com desfecho informado, 50% de satisfação (0,5).
BOM = (
    "## Escopo\nDe julho a agosto de 2026.\n"
    "## Volume e canais\nForam 3 atendimentos em julho e 2 em agosto.\n"
    "## Assuntos mais procurados\nctc teve resolução de 66,7% entre os 3 com desfecho informado.\n"
    "## Satisfação\nSatisfação de 50% entre os 2 que avaliaram, nos dois meses."
)
INVENTADO = "Foram 42 atendimentos, alta de 83% sobre o mês anterior."


class RedatorFalso:
    def __init__(self, *textos: str, modelo: str = "modelo-falso") -> None:
        self.textos = list(textos)
        self.modelo = modelo
        self.entradas: list[EntradaMinuta] = []

    async def __call__(self, entrada: EntradaMinuta) -> Redigida:
        self.entradas.append(entrada)
        metricas = Metricas(
            modelo=self.modelo, esforco=None, duracao_s=0.1, tokens_entrada=100,
            tokens_cache=0, tokens_saida=50, tokens_raciocinio=0, versao_prompt="abc123",
        )  # fmt: skip
        return Redigida(minuta=Minuta(texto=self.textos.pop(0)), metricas=metricas)


@pytest.fixture
async def carregados(sessao: AsyncSession) -> None:
    await bronze.carregar(sessao, CONJUNTOS["atendimentos"], "a.jsonl", "\n".join(LINHAS).encode())
    await silver.refinar(sessao, CONJUNTOS["atendimentos"])


@pytest.fixture
async def analista(sessao: AsyncSession) -> UsuarioModelo:
    return await gravar_usuario(
        sessao, login="ana.gestao", nome="Ana Gestão", perfil=Perfil.ANALISTA_GESTAO, senha="x" * 12
    )


@pytest.fixture
async def revisora(sessao: AsyncSession) -> UsuarioModelo:
    return await gravar_usuario(
        sessao, login="bia.gestao", nome="Bia Gestão", perfil=Perfil.ANALISTA_GESTAO, senha="x" * 12
    )


async def _quadros(sessao: AsyncSession) -> tuple[list, str]:  # type: ignore[type-arg]
    return [
        await consultas.calcular(sessao, n) for n in QUADROS_DO_RELATORIO
    ], await consultas.versao_dos_dados(sessao)


# --- regra pura -------------------------------------------------------------------------------


@pytest.mark.usefixtures("carregados")
async def test_verificacao_aceita_os_numeros_dos_quadros_em_qualquer_forma(
    sessao: AsyncSession,
) -> None:
    quadros, versao = await _quadros(sessao)
    filtros = Filtros(de=date(2026, 7, 1), ate=date(2026, 8, 31))
    assert verificar(BOM, quadros, filtros, versao).alertas == []
    # 0,6667 também como 67%, 66,67% e 0,67; 0,625 (aceitos de 8 recebidos... 5/8) como 62,5%.
    variantes = (
        "67%, 66,67%, 0,67, 62,5% e 0,625. Período de 01/07/2026 a 31/08/2026, "
        "ou de 2026-07-01 a 2026-08-31, como nos filtros."
    )
    assert verificar(variantes, quadros, filtros, versao).numeros_sem_origem == []
    # Só as datas do recorte: outra data ISO continua sem origem.
    fora = verificar("Desde 2025-03-15.", quadros, filtros, versao)
    assert fora.numeros_sem_origem == ["20250315"]


@pytest.mark.usefixtures("carregados")
async def test_verificacao_pega_numero_inventado_e_causa(sessao: AsyncSession) -> None:
    quadros, versao = await _quadros(sessao)
    v = verificar(INVENTADO, quadros, Filtros(), versao)
    assert v.numeros_sem_origem == ["42", "83%"]

    causal = "A satisfação caiu devido à fila. Houve 2 atendimentos porque o sistema parou."
    v = verificar(causal, quadros, Filtros(), versao)
    assert v.numeros_sem_origem == []
    assert v.causas == [
        "A satisfação caiu devido à fila.",
        "Houve 2 atendimentos porque o sistema parou.",
    ]

    # A ressalva que o prompt pede não é afirmação de causa.
    ressalvas = (
        "Os dados não permitem afirmar o que explica essa variação. "
        "Não há base para dizer o que provocou a queda."
    )
    assert verificar(ressalvas, quadros, Filtros(), versao).causas == []
    assert len(v.alertas) == 2 and v.problemas == []


def test_estados_aprovado_e_final_e_reprovado_so_volta_a_revisao() -> None:
    assert estados.TRANSICOES[S.APROVADO] == frozenset()
    assert estados.TRANSICOES[S.REPROVADO] == {S.EM_REVISAO}
    with pytest.raises(estados.TransicaoInvalida):
        estados.validar(S.REPROVADO, S.APROVADO)
    # Toda decisão leva a um destino que a revisão alcança.
    for destino in estados.DESTINO_DA_DECISAO.values():
        estados.validar(S.EM_REVISAO, destino)


# --- serviço ----------------------------------------------------------------------------------


@pytest.mark.usefixtures("carregados")
async def test_gerar_congela_os_quadros_e_audita(
    sessao: AsyncSession, analista: UsuarioModelo
) -> None:
    redator = RedatorFalso(BOM)
    r = await servico.gerar(sessao, redator, analista, Filtros(categoria="ctc"))

    assert r.situacao is S.EM_REVISAO
    assert [q["nome"] for q in r.indicadores] == list(QUADROS_DO_RELATORIO)
    assert r.filtros["categoria"] == "ctc"
    assert r.versao_dados.startswith("atendimentos: 1 lote(s)")
    [v] = r.versoes
    assert (v.numero, v.autor, v.modelo, v.alertas) == (1, TipoAtor.AGENTE, "modelo-falso", [])
    # O modelo recebeu os mesmos quadros que ficaram gravados.
    assert [q.model_dump(mode="json") for q in redator.entradas[0].quadros] == r.indicadores

    trilha = await auditoria.trilha(sessao, relatorio_id=r.id)
    # Os passos da geração, que a ficha do relatório mostra, na ordem em que começaram.
    assert [e.etapa for e in trilha] == [
        "relatorio.calcular",
        "relatorio.gerar",
        "relatorio.conferir",
        "relatorio.gravar",
    ]
    [evento] = [e for e in trilha if e.etapa == "relatorio.gerar"]
    assert (evento.status, evento.tokens_saida) == (StatusEvento.OK, 50)


@pytest.mark.usefixtures("carregados")
async def test_numero_inventado_ganha_uma_segunda_chance(
    sessao: AsyncSession, analista: UsuarioModelo
) -> None:
    redator = RedatorFalso(INVENTADO, BOM)
    r = await servico.gerar(sessao, redator, analista, Filtros())

    assert r.versoes[0].texto == BOM
    assert redator.entradas[1].revisar == [
        "Número que não está nos indicadores: 42",
        "Número que não está nos indicadores: 83%",
    ]
    eventos = await auditoria.trilha(sessao, relatorio_id=r.id)
    assert [(e.tentativa, e.status) for e in eventos if e.etapa == "relatorio.gerar"] == [
        (1, StatusEvento.ERRO),
        (2, StatusEvento.OK),
    ]


@pytest.mark.usefixtures("carregados")
async def test_inventado_duas_vezes_nao_cria_relatorio(
    sessao: AsyncSession, analista: UsuarioModelo
) -> None:
    with pytest.raises(servico.MinutaRecusada):
        await servico.gerar(sessao, RedatorFalso(INVENTADO, INVENTADO), analista, Filtros())

    assert await sessao.scalar(select(func.count()).select_from(RelatorioModelo)) == 0
    eventos = await auditoria.do_dia(sessao, date.today())
    redacoes = [e.status for e in eventos if e.etapa == "relatorio.gerar"]
    assert redacoes == [StatusEvento.ERRO, StatusEvento.ERRO]
    # A conferência recusou as duas, e nenhuma versão foi gravada.
    assert "relatorio.gravar" not in {e.etapa for e in eventos}


@pytest.mark.usefixtures("carregados")
async def test_reprovar_pede_justificativa_esconde_do_gestor_e_regera(
    sessao: AsyncSession, analista: UsuarioModelo, revisora: UsuarioModelo
) -> None:
    redator = RedatorFalso(BOM, BOM)
    r = await servico.gerar(sessao, redator, analista, Filtros())

    with pytest.raises(servico.JustificativaObrigatoria):
        await servico.decidir(sessao, r, analista, D.REPROVAR, "  ")
    r = await servico.decidir(sessao, r, analista, D.REPROVAR, "Falta falar da qualidade.")
    assert r.situacao is S.REPROVADO
    assert await servico.listar(sessao, Perfil.GESTOR) == []
    with pytest.raises(servico.RelatorioInexistente):
        await servico.obter(sessao, r.id, Perfil.GESTOR)
    # Reprovado não publica nem se aprova direto.
    with pytest.raises(estados.TransicaoInvalida):
        await servico.decidir(sessao, r, analista, D.APROVAR, None)

    r = await servico.regerar(sessao, redator, r)
    assert (r.situacao, [v.numero for v in r.versoes]) == (S.EM_REVISAO, [1, 2])
    assert redator.entradas[1].observacao_do_revisor == "Falta falar da qualidade."

    r = await servico.decidir(sessao, r, revisora, D.APROVAR, None)
    assert r.situacao is S.APROVADO
    assert [x.id for x in await servico.listar(sessao, Perfil.GESTOR)] == [r.id]
    assert [(rv.versao, rv.decisao) for rv in r.revisoes] == [(1, D.REPROVAR), (2, D.APROVAR)]
    assert r.revisoes[0].revisor.nome == "Ana Gestão"

    # Aprovado é final.
    with pytest.raises(estados.TransicaoInvalida):
        await servico.editar(sessao, r, analista, BOM)


@pytest.mark.usefixtures("carregados")
async def test_correcao_editada_a_mao_volta_a_revisao_com_alertas(
    sessao: AsyncSession, analista: UsuarioModelo
) -> None:
    r = await servico.gerar(sessao, RedatorFalso(BOM), analista, Filtros())
    r = await servico.decidir(sessao, r, analista, D.SOLICITAR_CORRECAO, "Cite a satisfação.")
    assert r.situacao is S.EM_CORRECAO

    # Humano não é bloqueado: o que a barreira acharia vira alerta gravado na versão.
    texto = BOM + "\nA queda de 83% aconteceu devido às férias."
    r = await servico.editar(sessao, r, analista, texto)
    assert r.situacao is S.EM_REVISAO
    v = r.versoes[-1]
    assert (v.numero, v.autor, v.usuario and v.usuario.nome) == (2, TipoAtor.HUMANO, "Ana Gestão")
    assert v.alertas == [
        "Número que não está nos indicadores: 83%",
        "Atribui uma causa que os indicadores não mostram: “A queda de 83% aconteceu devido às "
        "férias.”",
    ]


@pytest.mark.usefixtures("carregados")
async def test_quem_gerou_ou_escreveu_o_relatorio_nao_o_aprova(
    sessao: AsyncSession, analista: UsuarioModelo, revisora: UsuarioModelo
) -> None:
    r = await servico.gerar(sessao, RedatorFalso(BOM), analista, Filtros())
    assert servico.autores(r) == ["ana.gestao"]
    with pytest.raises(servico.AutorNaoAprova):
        await servico.decidir(sessao, r, analista, D.APROVAR, None)
    assert (r.situacao, r.revisoes) == (S.EM_REVISAO, [])

    # Quem revisava e passou a escrever também vira autora, mesmo que outra pessoa edite depois.
    r = await servico.editar(sessao, r, revisora, BOM + "\nNota da Bia.")
    r = await servico.editar(sessao, r, analista, BOM + "\nNota da Bia, ajustada.")
    assert servico.autores(r) == ["ana.gestao", "bia.gestao"]
    with pytest.raises(servico.AutorNaoAprova):
        await servico.decidir(sessao, r, revisora, D.APROVAR, None)

    # Pedir correção continua aberto a elas. Regerado, o texto volta a ser do modelo.
    r = await servico.decidir(sessao, r, revisora, D.SOLICITAR_CORRECAO, "Refaça sem a nota.")
    r = await servico.regerar(sessao, RedatorFalso(BOM), r)
    assert servico.autores(r) == ["ana.gestao"]
    r = await servico.decidir(sessao, r, revisora, D.APROVAR, None)
    assert r.situacao is S.APROVADO


# --- rota -------------------------------------------------------------------------------------


@pytest.mark.usefixtures("carregados")
async def test_rota_por_perfil_do_pedido_a_publicacao(
    app: FastAPI,
    cliente: AsyncClient,
    entrar_como: Callable[..., Awaitable[dict[str, str]]],
) -> None:
    analista = await entrar_como(Perfil.ANALISTA_GESTAO)
    revisora = await entrar_como(Perfil.ANALISTA_GESTAO, "bia.gestao")
    gestor = await entrar_como(Perfil.GESTOR)

    # Sem modelo configurado (o app de teste sobe sem ciclo de vida): 503, nada gravado.
    assert (await cliente.post("/relatorios", json={}, headers=analista)).status_code == 503

    app.dependency_overrides[obter_redator] = lambda: RedatorFalso(BOM)
    assert (await cliente.post("/relatorios", json={}, headers=gestor)).status_code == 403
    r = await cliente.post("/relatorios", json={"categoria": "ctc"}, headers=analista)
    assert r.status_code == 201, r.text
    corpo = r.json()
    assert (corpo["situacao"], corpo["versao_atual"], corpo["criado_por"]) == (
        "em_revisao", 1, "Teste analista_gestao",
    )  # fmt: skip
    assert len(corpo["quadros"]) == len(QUADROS_DO_RELATORIO) and corpo["texto"] == BOM
    caminho = f"/relatorios/{corpo['id']}"

    assert (await cliente.get("/relatorios", headers=gestor)).json() == []
    assert (await cliente.get(caminho, headers=gestor)).status_code == 404

    sem_motivo = {"decisao": "reprovar"}
    r = await cliente.post(f"{caminho}/decisao", json=sem_motivo, headers=analista)
    assert r.status_code == 422
    r = await cliente.post(f"{caminho}/decisao", json={"decisao": "aprovar"}, headers=analista)
    assert r.status_code == 409 and corpo["autores"] == ["analista_gestao"]
    r = await cliente.post(f"{caminho}/decisao", json={"decisao": "aprovar"}, headers=revisora)
    assert r.json()["situacao"] == "aprovado"
    r = await cliente.put(f"{caminho}/texto", json={"texto": "outro"}, headers=analista)
    assert r.status_code == 409

    r = await cliente.get(caminho, headers=gestor)
    assert r.status_code == 200 and r.json()["revisoes"][0]["decisao"] == "aprovar"
    assert [x["id"] for x in (await cliente.get("/relatorios", headers=gestor)).json()] == [
        corpo["id"]
    ]
    atendente = await entrar_como(Perfil.ATENDENTE)
    assert (await cliente.get("/relatorios", headers=atendente)).status_code == 403
    assert (await cliente.get("/relatorios/999999", headers=analista)).status_code == 404


def test_versao_dos_dados_libera_o_hash_mas_nao_os_algarismos_dele() -> None:
    versao = "atendimentos: 3 lote(s), último 4f27a90c31"
    citada = verificar("Dados: 3 lote(s), último 4f27a90c31.", [], Filtros(), versao)
    assert citada.numeros_sem_origem == []
    # 27 e 90 só aparecem dentro do hash: como contagem, não têm origem.
    inventada = verificar("Foram 27 atendimentos e 90 avaliações.", [], Filtros(), versao)
    assert inventada.numeros_sem_origem == ["27", "90"]


class RedatorLento(RedatorFalso):
    async def __call__(self, entrada: EntradaMinuta) -> Redigida:
        await asyncio.sleep(0.2)
        return await super().__call__(entrada)


@pytest.mark.usefixtures("carregados")
async def test_regerar_duas_vezes_ao_mesmo_tempo_grava_uma_versao(
    app: FastAPI,
    cliente: AsyncClient,
    entrar_como: Callable[[Perfil], Awaitable[dict[str, str]]],
) -> None:
    analista = await entrar_como(Perfil.ANALISTA_GESTAO)
    app.dependency_overrides[obter_redator] = lambda: RedatorLento(BOM, BOM, BOM)
    corpo = (await cliente.post("/relatorios", json={}, headers=analista)).json()
    caminho = f"/relatorios/{corpo['id']}"
    correcao = {"decisao": "solicitar_correcao", "justificativa": "Fale da qualidade."}
    assert (await cliente.post(f"{caminho}/decisao", json=correcao, headers=analista)).is_success

    # Duplo clique em "regerar": um processa, o outro encontra o relatório já em revisão.
    respostas = await asyncio.gather(
        cliente.post(f"{caminho}/regerar", headers=analista),
        cliente.post(f"{caminho}/regerar", headers=analista),
    )
    assert sorted(r.status_code for r in respostas) == [200, 409]
    final = (await cliente.get(caminho, headers=analista)).json()
    assert (final["situacao"], [v["numero"] for v in final["versoes"]]) == ("em_revisao", [1, 2])


@pytest.mark.usefixtures("carregados")
async def test_regerar_recusado_nao_troca_os_indicadores_do_reprovado(
    sessao: AsyncSession, analista: UsuarioModelo, monkeypatch: pytest.MonkeyPatch
) -> None:
    r = await servico.gerar(sessao, RedatorFalso(BOM), analista, Filtros())
    r = await servico.decidir(sessao, r, analista, D.REPROVAR, "Refaça.")
    antes = (r.versao_dados, r.indicadores)

    async def recalculado(*_: object) -> tuple[list, str]:  # type: ignore[type-arg]
        return [], "dados-de-outro-dia"

    monkeypatch.setattr(servico, "_calcular", recalculado)
    with pytest.raises(servico.MinutaRecusada):
        await servico.regerar(sessao, RedatorFalso(*[INVENTADO] * servico.TENTATIVAS), r)
    # Quem segue com a mesma sessão (a carga de demonstração) e grava outra coisa não leva junto
    # os números da tentativa que falhou: o reprovado fica com os que o revisor viu.
    await sessao.commit()
    await sessao.refresh(r)
    assert (r.versao_dados, r.indicadores) == antes
    assert r.situacao is S.REPROVADO


@pytest.mark.usefixtures("carregados")
async def test_trilha_do_relatorio_traz_o_custo_da_chamada(
    sessao: AsyncSession, analista: UsuarioModelo
) -> None:
    r = await servico.gerar(sessao, RedatorFalso(BOM, modelo="gpt-6-luna"), analista, Filtros())
    [evento] = [
        e for e in await auditoria.trilha(sessao, relatorio_id=r.id) if e.etapa == "relatorio.gerar"
    ]
    # 100 tokens de entrada a US$ 0,10/1M e 50 de saída a US$ 0,50/1M.
    assert evento.custo_usd == Decimal("0.000035")


@pytest.mark.usefixtures("carregados")
async def test_decisoes_do_relatorio_entram_na_trilha_com_quem_decidiu(
    sessao: AsyncSession, analista: UsuarioModelo, revisora: UsuarioModelo
) -> None:
    r = await servico.gerar(sessao, RedatorFalso(BOM), analista, Filtros())
    r = await servico.decidir(sessao, r, analista, D.SOLICITAR_CORRECAO, "Cite a satisfação.")
    r = await servico.editar(sessao, r, analista, BOM)
    r = await servico.decidir(sessao, r, revisora, D.APROVAR, None)
    humanas = [
        (e.etapa, e.ferramenta, e.responsavel)
        for e in await auditoria.trilha(sessao, relatorio_id=r.id)
        if e.ator is TipoAtor.HUMANO
    ]
    assert humanas == [
        ("relatorio.decidir", "solicitar_correcao", "ana.gestao"),
        ("relatorio.editar", "versão 2", "ana.gestao"),
        ("relatorio.decidir", "aprovar", "bia.gestao"),
    ]


# O agente trabalhando no relatório: os passos de uma geração e a rota que os acompanha.

GERACAO = "0123456789abcdef0123456789abcdef"


@pytest.mark.usefixtures("carregados")
async def test_geracao_vira_passos_com_a_segunda_chance(
    sessao: AsyncSession, analista: UsuarioModelo
) -> None:
    r = await servico.gerar(sessao, RedatorFalso(INVENTADO, BOM), analista, Filtros(), GERACAO)
    eventos = passos_relatorio.da_geracao(await auditoria.trilha(sessao, relatorio_id=r.id))
    execucao = passos_relatorio.montar(eventos, ao_vivo=False)

    assert not execucao.em_andamento
    assert [p.tipo for p in execucao.passos] == [
        "calculo",
        "redacao",
        "barreira",
        "redacao",
        "verificacao",
        "encaminhamento",
    ]
    calculo, _, barreira, de_novo, conferencia, gravada = execucao.passos
    assert calculo.titulo == f"Calculou {len(QUADROS_DO_RELATORIO)} quadros dos indicadores"
    assert len(calculo.fontes) == len(QUADROS_DO_RELATORIO)
    assert barreira.titulo.endswith("o modelo refaz") and "83%" in (barreira.detalhe or "")
    assert de_novo.titulo == "Redigiu o relatório de novo"
    assert conferencia.titulo.startswith("Conferiu ") and "todos têm origem" in conferencia.titulo
    assert gravada.titulo == "Gravou a versão 1 para revisão"
    # A redação recusada saiu do modelo: não aparece como falha.
    assert all(p.status == "ok" for p in execucao.passos)


@pytest.mark.usefixtures("carregados")
async def test_a_ficha_mostra_so_a_ultima_geracao(
    sessao: AsyncSession, analista: UsuarioModelo
) -> None:
    redator = RedatorFalso(BOM, BOM)
    r = await servico.gerar(sessao, redator, analista, Filtros())
    await servico.decidir(sessao, r, analista, DecisaoRelatorio.REPROVAR, "Refaça.")
    reprovado = await servico.obter(sessao, r.id, Perfil.ANALISTA_GESTAO, para_gravar=True)
    r = await servico.regerar(sessao, redator, reprovado)
    eventos = passos_relatorio.da_geracao(await auditoria.trilha(sessao, relatorio_id=r.id))
    passos = passos_relatorio.montar(eventos, ao_vivo=False).passos
    # A reprovação recalcula os quadros; a geração anterior fica na trilha, fora da ficha.
    assert passos[-1].titulo == "Gravou a versão 2 para revisão"
    assert [p.tipo for p in passos].count("calculo") == 1


class RedatorEsperando(RedatorFalso):
    """Segura a redação até o teste olhar a geração no meio."""

    def __init__(self, *textos: str) -> None:
        super().__init__(*textos)
        self.redigindo, self.pode_seguir = asyncio.Event(), asyncio.Event()

    async def __call__(self, entrada: EntradaMinuta) -> Redigida:
        self.redigindo.set()
        await self.pode_seguir.wait()
        return await super().__call__(entrada)


@pytest.mark.usefixtures("carregados")
async def test_rota_acompanha_a_geracao_enquanto_o_modelo_redige(
    app: FastAPI, cliente: AsyncClient, entrar_como: Callable[[Perfil], Awaitable[dict[str, str]]]
) -> None:
    quem_gera = await entrar_como(Perfil.ANALISTA_GESTAO)
    redator = RedatorEsperando(BOM)
    app.dependency_overrides[obter_redator] = lambda: redator
    acompanhar = f"/relatorios/geracoes/{GERACAO}/agente"

    antes = (await cliente.get(acompanhar, headers=quem_gera)).json()
    assert antes["em_andamento"] and antes["agora"] == "Calculando os quadros dos indicadores"

    gerando = asyncio.create_task(
        cliente.post(f"/relatorios?geracao={GERACAO}", json={}, headers=quem_gera)
    )
    await asyncio.wait_for(redator.redigindo.wait(), 5)
    meio = (await cliente.get(acompanhar, headers=quem_gera)).json()
    assert meio["em_andamento"]
    assert meio["agora"] == "O modelo está redigindo o relatório a partir dos quadros"
    assert [p["tipo"] for p in meio["passos"]] == ["calculo"]

    redator.pode_seguir.set()
    criado = await gerando
    assert criado.status_code == 201, criado.text
    fim = (await cliente.get(acompanhar, headers=quem_gera)).json()
    assert not fim["em_andamento"] and fim["passos"][-1]["tipo"] == "encaminhamento"

    ficha = await cliente.get(f"/relatorios/{criado.json()['id']}/agente", headers=quem_gera)
    assert ficha.json()["passos"] == fim["passos"]


async def test_acompanhar_exige_perfil_e_chave_bem_formada(
    app: FastAPI, cliente: AsyncClient, entrar_como: Callable[[Perfil], Awaitable[dict[str, str]]]
) -> None:
    gestor = await entrar_como(Perfil.GESTOR)
    quem_gera = await entrar_como(Perfil.ANALISTA_GESTAO)
    app.dependency_overrides[obter_redator] = lambda: RedatorFalso(BOM)
    acompanhar = f"/relatorios/geracoes/{GERACAO}/agente"
    assert (await cliente.get(acompanhar, headers=gestor)).status_code == 403
    malformada = await cliente.get("/relatorios/geracoes/nada/agente", headers=quem_gera)
    assert malformada.status_code == 422
    gerar = await cliente.post("/relatorios?geracao=nada", json={}, headers=quem_gera)
    assert gerar.status_code == 422


@pytest.mark.usefixtures("carregados")
async def test_correcao_comeca_pelos_quadros_reaproveitados(
    sessao: AsyncSession, analista: UsuarioModelo
) -> None:
    redator = RedatorFalso(BOM, BOM)
    r = await servico.gerar(sessao, redator, analista, Filtros())
    await servico.decidir(sessao, r, analista, D.SOLICITAR_CORRECAO, "Fale da qualidade.")
    pedida = await servico.obter(sessao, r.id, Perfil.ANALISTA_GESTAO, para_gravar=True)
    await servico.regerar(sessao, redator, pedida, GERACAO)

    eventos = passos_relatorio.da_geracao(await auditoria.trilha(sessao, relatorio_id=r.id))
    primeiro, *_ = passos_relatorio.montar(eventos, ao_vivo=False).passos
    assert (
        primeiro.titulo == f"Usou os mesmos {len(QUADROS_DO_RELATORIO)} quadros da versão revisada"
    )

"""Área do segurado: entrar com CPF e senha e ver só os próprios pedidos. Segurados fictícios,
com CPF de dígito verificador inválido."""

from collections.abc import Awaitable, Callable
from datetime import date

from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.api.dependencias import obter_locutor
from plataforma.aplicacao.contas_segurado import gravar_conta
from plataforma.contratos.enums import Canal, Perfil, Plano, SituacaoSegurado
from plataforma.persistencia.modelos import SeguradoModelo, SolicitacaoModelo
from plataforma.worker import entregar_resposta
from tests.conftest import SENHA_TESTE, CotaFalsa, FilaFalsa
from tests.test_revisao import MINUTA, _revisar, propor_revisao

EntrarComo = Callable[[Perfil], Awaitable[dict[str, str]]]
ANA, BETO = "00000000101", "00000000201"
NOVA = {"servico": "MTP03", "texto": "Quais documentos para pensão por morte?"}


async def _segurado(sessao: AsyncSession, cpf: str, nome: str) -> SeguradoModelo:
    segurado = SeguradoModelo(
        matricula=f"T-{cpf[-4:]}",
        nome=nome,
        cpf=cpf,
        data_nascimento=date(1970, 1, 1),
        sexo="F",
        plano=Plano.FINANCEIRO,
        situacao=SituacaoSegurado.ATIVO,
        orgao_sigla="SEDUC",
        cargo=None,
        municipio="Cuiabá",
    )
    sessao.add(segurado)
    await sessao.flush()
    await gravar_conta(sessao, segurado, SENHA_TESTE)
    return segurado


async def _entrar(cliente: AsyncClient, sessao: AsyncSession, cpf: str) -> dict[str, str]:
    await _segurado(sessao, cpf, f"Teste {cpf[-3:]}")
    r = await cliente.post("/segurado/entrar", json={"cpf": cpf, "senha": SENHA_TESTE})
    assert r.status_code == 200, r.text
    return {"authorization": f"Bearer {r.json()['token']}"}


async def test_entra_com_cpf_e_senha_sem_dizer_qual_errou(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    await _segurado(sessao, ANA, "Segurada de teste")
    certo = await cliente.post("/segurado/entrar", json={"cpf": ANA, "senha": SENHA_TESTE})
    assert certo.json()["segurado"] == {"nome": "Segurada de teste"}
    cabecalho = {"authorization": f"Bearer {certo.json()['token']}"}
    assert (await cliente.get("/segurado/eu", headers=cabecalho)).json()["nome"]

    senha_errada = await cliente.post("/segurado/entrar", json={"cpf": ANA, "senha": "outra"})
    sem_conta = await cliente.post("/segurado/entrar", json={"cpf": BETO, "senha": SENHA_TESTE})
    assert senha_errada.status_code == sem_conta.status_code == 401
    assert senha_errada.json() == sem_conta.json()


async def test_cpf_trava_depois_de_cinco_erros(cliente: AsyncClient, sessao: AsyncSession) -> None:
    await _segurado(sessao, ANA, "Segurada de teste")
    for _ in range(5):
        r = await cliente.post("/segurado/entrar", json={"cpf": ANA, "senha": "errada"})
        assert r.status_code == 401
    r = await cliente.post("/segurado/entrar", json={"cpf": ANA, "senha": SENHA_TESTE})
    assert r.status_code == 429


async def test_token_do_painel_e_do_segurado_nao_se_cruzam(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    painel = await entrar_como(Perfil.ATENDENTE)
    segurado = await _entrar(cliente, sessao, ANA)
    assert (await cliente.get("/segurado/eu", headers=painel)).status_code == 401
    assert (await cliente.get("/segurado/solicitacoes", headers=painel)).status_code == 401
    assert (await cliente.get("/autenticacao/eu", headers=segurado)).status_code == 401
    assert (await cliente.get("/solicitacoes", headers=segurado)).status_code == 401


async def test_sair_encerra_a_sessao(cliente: AsyncClient, sessao: AsyncSession) -> None:
    cabecalho = await _entrar(cliente, sessao, ANA)
    assert (await cliente.post("/segurado/sair", headers=cabecalho)).status_code == 204
    assert (await cliente.get("/segurado/eu", headers=cabecalho)).status_code == 401


async def test_nova_senha_encerra_as_sessoes_abertas(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    cabecalho = await _entrar(cliente, sessao, ANA)
    segurado = (
        await sessao.execute(select(SeguradoModelo).where(SeguradoModelo.cpf == ANA))
    ).scalar_one()
    await gravar_conta(sessao, segurado, "outra-senha-de-teste")
    assert (await cliente.get("/segurado/eu", headers=cabecalho)).status_code == 401


async def test_pedido_da_area_vem_vinculado_e_so_o_dono_ve(
    cliente: AsyncClient, sessao: AsyncSession, fila: FilaFalsa, entrar_como: EntrarComo
) -> None:
    ana = await _entrar(cliente, sessao, ANA)
    beto = await _entrar(cliente, sessao, BETO)
    r = await cliente.post("/segurado/solicitacoes", data=NOVA, headers=ana)
    assert r.status_code == 201, r.text
    protocolo = r.json()["protocolo"]
    assert fila.protocolos == [protocolo]

    gravada = (
        await sessao.execute(
            select(SolicitacaoModelo).where(SolicitacaoModelo.protocolo == protocolo)
        )
    ).scalar_one()
    dona = (
        await sessao.execute(select(SeguradoModelo).where(SeguradoModelo.cpf == ANA))
    ).scalar_one()
    assert (gravada.segurado_id, gravada.canal) == (dona.id, Canal.AREA_SEGURADO)

    lista = (await cliente.get("/segurado/solicitacoes", headers=ana)).json()
    assert [(s["protocolo"], s["etapa"]) for s in lista] == [(protocolo, "protocolado")]
    ficha = (await cliente.get(f"/segurado/solicitacoes/{protocolo}", headers=ana)).json()
    assert ficha["etapas"][0]["etapa"] == "protocolado"

    assert (await cliente.get("/segurado/solicitacoes", headers=beto)).json() == []
    alheia = await cliente.get(f"/segurado/solicitacoes/{protocolo}", headers=beto)
    assert alheia.status_code == 404

    atendente = await entrar_como(Perfil.ATENDENTE)
    no_painel = (await cliente.get(f"/solicitacoes/{protocolo}", headers=atendente)).json()
    assert no_painel["solicitante"] == {
        "cpf": ANA,
        "verificado": True,
        "cadastro": {"matricula": "T-0101", "nome": "Teste 101"},
    }


async def test_cpf_digitado_no_portal_nao_poe_o_pedido_na_area(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    """Qualquer um digita o CPF de outra pessoa no portal: o pedido não vira dela."""
    ana = await _entrar(cliente, sessao, ANA)
    criada = (await cliente.post("/solicitacoes", data={**NOVA, "cpf": ANA})).json()
    assert (await cliente.get("/segurado/solicitacoes", headers=ana)).json() == []
    alheia = await cliente.get(f"/segurado/solicitacoes/{criada['protocolo']}", headers=ana)
    assert alheia.status_code == 404

    gravada = (
        await sessao.execute(
            select(SolicitacaoModelo).where(SolicitacaoModelo.protocolo == criada["protocolo"])
        )
    ).scalar_one()
    assert (gravada.segurado_id, gravada.cpf_informado) == (None, ANA)

    # No painel, o servidor vê o CPF como declarado e o cadastro que bate com ele.
    atendente = await entrar_como(Perfil.ATENDENTE)
    ficha = (await cliente.get(f"/solicitacoes/{criada['protocolo']}", headers=atendente)).json()
    assert ficha["solicitante"] == {
        "cpf": ANA,
        "verificado": False,
        "cadastro": {"matricula": "T-0101", "nome": "Teste 101"},
    }
    sem_cpf = (await cliente.post("/solicitacoes", data=NOVA)).json()
    ficha = (await cliente.get(f"/solicitacoes/{sem_cpf['protocolo']}", headers=atendente)).json()
    assert ficha["solicitante"] is None


async def test_portal_nao_escolhe_o_canal(cliente: AsyncClient) -> None:
    """Sem login, ninguém abre um pedido que o painel mostraria como vindo da área."""
    r = await cliente.post("/solicitacoes", data={**NOVA, "canal": "area_segurado"})
    assert r.status_code == 422


async def test_complementa_pela_area_sem_o_codigo(
    cliente: AsyncClient, sessao: AsyncSession, fila: FilaFalsa, entrar_como: EntrarComo
) -> None:
    ana = await _entrar(cliente, sessao, ANA)
    beto = await _entrar(cliente, sessao, BETO)
    protocolo = (await cliente.post("/segurado/solicitacoes", data=NOVA, headers=ana)).json()[
        "protocolo"
    ]
    caminho = f"/segurado/solicitacoes/{protocolo}/complementacao"
    corpo = {"texto": "Sou cônjuge desde 2010."}
    # Ainda não pediram nada: complementar agora é conflito.
    assert (await cliente.post(caminho, data=corpo, headers=ana)).status_code == 409

    await propor_revisao(sessao, protocolo, pendencias=("Certidão de óbito",))
    atendente = await entrar_como(Perfil.ATENDENTE)
    situacao = await _revisar(
        cliente,
        atendente,
        protocolo,
        decisao="aguardando_complementacao",
        justificativa="Falta a certidão.",
        pendencias=["Certidão de óbito"],
    )
    assert situacao == 204
    ficha = (await cliente.get(f"/segurado/solicitacoes/{protocolo}", headers=ana)).json()
    assert (ficha["etapa"], ficha["pendencias"]) == (
        "aguardando_complementacao",
        ["Certidão de óbito"],
    )

    assert (await cliente.post(caminho, data=corpo, headers=beto)).status_code == 404
    assert (await cliente.post(caminho, data=corpo, headers=ana)).status_code == 204
    assert fila.protocolos[-1] == protocolo


class LocutorFalso:
    identidade = "falso|voz|instrucoes"

    def __init__(self) -> None:
        self.lidos: list[str] = []

    async def __call__(self, texto: str) -> bytes:
        self.lidos.append(texto)
        return b"ID3-audio-de-" + texto.encode()


class LocutorForaDoAr(LocutorFalso):
    async def __call__(self, texto: str) -> bytes:
        raise RuntimeError("voz fora do ar")


async def test_ouve_a_resposta_entregue_e_reaproveita_o_audio(
    cliente: AsyncClient, sessao: AsyncSession, app: FastAPI, entrar_como: EntrarComo
) -> None:
    locutor = LocutorFalso()
    app.dependency_overrides[obter_locutor] = lambda: locutor
    ana = await _entrar(cliente, sessao, ANA)
    beto = await _entrar(cliente, sessao, BETO)
    protocolo = (await cliente.post("/segurado/solicitacoes", data=NOVA, headers=ana)).json()[
        "protocolo"
    ]
    caminho = f"/segurado/solicitacoes/{protocolo}/resposta/audio"
    await propor_revisao(sessao, protocolo)
    # Aprovada ainda não é do cidadão: só a resposta entregue vira áudio.
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert await _revisar(cliente, analista, protocolo, decisao="aprovada") == 204
    assert (await cliente.get(caminho, headers=ana)).status_code == 404
    assert await entregar_resposta({}, protocolo) == "respondida"

    for _ in range(2):
        r = await cliente.get(caminho, headers=ana)
        assert (r.status_code, r.headers["content-type"]) == (200, "audio/mpeg")
        assert r.content == b"ID3-audio-de-" + MINUTA.encode()
    assert locutor.lidos == [MINUTA]
    assert (await cliente.get(caminho, headers=beto)).status_code == 404


async def test_sem_chave_da_openai_o_audio_responde_503(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    ana = await _entrar(cliente, sessao, ANA)
    protocolo = (await cliente.post("/segurado/solicitacoes", data=NOVA, headers=ana)).json()[
        "protocolo"
    ]
    r = await cliente.get(f"/segurado/solicitacoes/{protocolo}/resposta/audio", headers=ana)
    assert r.status_code == 503


async def test_falha_da_voz_responde_503(
    cliente: AsyncClient, sessao: AsyncSession, app: FastAPI, entrar_como: EntrarComo
) -> None:
    app.dependency_overrides[obter_locutor] = lambda: LocutorForaDoAr()
    ana = await _entrar(cliente, sessao, ANA)
    protocolo = await _respondida(cliente, sessao, entrar_como, ana)
    assert await entregar_resposta({}, protocolo) == "respondida"
    r = await cliente.get(f"/segurado/solicitacoes/{protocolo}/resposta/audio", headers=ana)
    assert r.status_code == 503


async def _respondida(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo, cabecalho: dict[str, str]
) -> str:
    protocolo: str = (
        await cliente.post("/segurado/solicitacoes", data=NOVA, headers=cabecalho)
    ).json()["protocolo"]
    await propor_revisao(sessao, protocolo)
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert await _revisar(cliente, analista, protocolo, decisao="aprovada") == 204
    return protocolo


async def test_avalia_uma_vez_depois_da_resposta_entregue(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    ana = await _entrar(cliente, sessao, ANA)
    beto = await _entrar(cliente, sessao, BETO)
    protocolo = await _respondida(cliente, sessao, entrar_como, ana)
    ficha = f"/segurado/solicitacoes/{protocolo}"
    caminho = f"{ficha}/avaliacao"
    corpo = {"nota": "bom", "comentario": "  Resposta clara.  "}
    # Aprovada ainda não chegou ao cidadão: não há atendimento completo para avaliar.
    assert (await cliente.post(caminho, json=corpo, headers=ana)).status_code == 409
    assert await entregar_resposta({}, protocolo) == "respondida"
    assert (await cliente.get(ficha, headers=ana)).json()["avaliacao"] is None

    assert (await cliente.post(caminho, json=corpo, headers=beto)).status_code == 404
    r = await cliente.post(caminho, json=corpo, headers=ana)
    assert r.status_code == 201, r.text
    assert (r.json()["nota"], r.json()["comentario"]) == ("bom", "Resposta clara.")
    assert (await cliente.get(ficha, headers=ana)).json()["avaliacao"]["nota"] == "bom"

    outra = await cliente.post(caminho, json={"nota": "pessimo"}, headers=ana)
    assert outra.status_code == 409
    assert (await cliente.get(ficha, headers=ana)).json()["avaliacao"]["nota"] == "bom"


async def test_avaliacao_recusa_nota_fora_da_escala(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    ana = await _entrar(cliente, sessao, ANA)
    protocolo = (await cliente.post("/segurado/solicitacoes", data=NOVA, headers=ana)).json()[
        "protocolo"
    ]
    r = await cliente.post(
        f"/segurado/solicitacoes/{protocolo}/avaliacao", json={"nota": "10"}, headers=ana
    )
    assert r.status_code == 422


async def test_pedidos_demais_do_mesmo_segurado_nao_abrem_nem_rodam_o_agente(
    cliente: AsyncClient, sessao: AsyncSession, fila: FilaFalsa, cota_de_pedidos: CotaFalsa
) -> None:
    ana = await _entrar(cliente, sessao, ANA)
    cota_de_pedidos.livre = False
    r = await cliente.post("/segurado/solicitacoes", data=NOVA, headers=ana)
    assert r.status_code == 429
    dona = (
        await sessao.execute(select(SeguradoModelo).where(SeguradoModelo.cpf == ANA))
    ).scalar_one()
    assert cota_de_pedidos.clientes == [f"segurado:{dona.id}"]
    assert fila.protocolos == []
    assert (await cliente.get("/segurado/solicitacoes", headers=ana)).json() == []

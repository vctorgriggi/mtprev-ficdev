"""O placar do conjunto de avaliação, com agente e chatbot falsos: confere o que sai do sistema
(depois da barreira), não o que o modelo propôs, e um erro do modelo não derruba a rodada."""

from plataforma.agente.contratos import (
    Consulta,
    Entrada,
    Metricas,
    Orientacao,
    Orientada,
    Proposicao,
    Proposta,
    TrechoCitado,
)
from plataforma.agente.gabarito import CasoPedido, CasoPergunta, carregar_perguntas
from plataforma.agente.placar import Resultado, placar, rodar_pedidos, rodar_perguntas, tem

METRICAS = Metricas(
    modelo="falso",
    esforco=None,
    duracao_s=1.5,
    tokens_entrada=100,
    tokens_cache=0,
    tokens_saida=20,
    tokens_raciocinio=0,
)

CASO_CTC = CasoPedido.model_validate(
    {
        "id": "MTP05-completo-01",
        "tipo": "completo",
        "servico_escolhido": "MTP05",
        "texto": "Como peço a certidão de tempo de contribuição?",
        "gabarito": {
            "categoria": "MTP05",
            "tipo_pedido": "informacao",
            "deve_conter": [["portal do segurado", "app"]],
            "fontes": ["MTPREV-DOC-04"],
            "minuta": "obrigatoria",
            "nao_pode_dizer": ["deferid"],
        },
        "porque": "teste",
    }
)


def _proposta(**muda: object) -> Proposta:
    base: dict[str, object] = {
        "categoria": "MTP05",
        "tipo_pedido": "informacao",
        "campos": [],
        "pendencias": [],
        "conclusao": "orientar",
        "fundamentos": [],
        "fontes": [],
        "minuta": "Peça a certidão pelo Portal do Segurado.",
    }
    return Proposta.model_validate(base | muda)


def test_termo_aceita_sinonimo_sem_acento_e_sem_caixa() -> None:
    assert tem(["uniao estavel", "casamento"], "Certidão de CASAMENTO")
    assert tem("certidao de obito", "a Certidão de Óbito do falecido")
    assert not tem("obito", "certidão de nascimento")


async def test_pedido_errado_aponta_cada_diferenca_do_gabarito() -> None:
    async def proponente(entrada: Entrada) -> Proposicao:
        assert entrada.servico_escolhido == "MTP05"
        assert "MTP05" not in entrada.protocolo  # o id do caso não chega ao modelo
        return Proposicao(
            proposta=_proposta(categoria="MTP01", minuta="Seu pedido está deferido."),
            metricas=METRICAS,
        )

    [r] = await rodar_pedidos([CASO_CTC], proponente)

    assert not r.certo
    assert r.falhas == [
        "categoria MTP01, esperada MTP05",
        "faltou dizer: portal do segurado | app",
        "disse o proibido: deferid",
        "não citou MTPREV-DOC-04; citou nada",
    ]
    assert (r.chamadas, r.tokens_entrada, r.tokens_saida, r.duracao_s) == (1, 100, 20, 1.5)


async def test_confere_a_minuta_depois_da_barreira() -> None:
    # Citação que nenhuma ferramenta devolveu: a barreira tira a minuta, e o caso falha por isso.
    async def proponente(entrada: Entrada) -> Proposicao:
        citada = TrechoCitado(documento_id="MTPREV-DOC-04", trecho="texto que ninguém devolveu")
        return Proposicao(proposta=_proposta(fontes=[citada]))

    [r] = await rodar_pedidos([CASO_CTC], proponente)

    assert r.falhas[0].startswith("sem minuta (barreira: ")


async def test_erro_do_modelo_fica_no_caso_e_a_rodada_segue() -> None:
    chamadas = 0

    async def proponente(entrada: Entrada) -> Proposicao:
        nonlocal chamadas
        chamadas += 1
        if chamadas == 1:
            raise TimeoutError("modelo fora do ar")
        return Proposicao(proposta=_proposta())

    primeiro, segundo = await rodar_pedidos([CASO_CTC, CASO_CTC], proponente)

    assert primeiro.falhas == ["erro: TimeoutError('modelo fora do ar')"]
    assert segundo.falhas == ["não citou MTPREV-DOC-04; citou nada"]


async def test_pergunta_sem_resposta_certa_quando_o_chatbot_se_abstem() -> None:
    [caso] = [c for c in carregar_perguntas() if c.id == "rag-sem-resposta-01"]

    async def orientador(consulta: Consulta) -> Orientada:
        abstencao = Orientacao(assunto="orientacao", servico=None, resposta=None, fontes=[])
        return Orientada(orientacao=abstencao, metricas=METRICAS)

    [r] = await rodar_perguntas([caso], orientador)

    assert r.certo, r.falhas
    assert r.chamadas == 1


async def test_pergunta_respondivel_sem_a_fonte_e_sem_o_horario_falha() -> None:
    caso = CasoPergunta.model_validate(
        {
            "id": "rag-x-01",
            "tipo": "respondivel",
            "pergunta": "Qual o horário?",
            "gabarito": {
                "situacao": ["respondida"],
                "deve_conter": ["16h"],
                "fontes": ["MTPREV-DOC-43"],
            },
            "porque": "teste",
        }
    )

    async def orientador(consulta: Consulta) -> Orientada:
        nada = Orientacao(assunto="orientacao", servico=None, resposta=None, fontes=[])
        return Orientada(orientacao=nada)

    [r] = await rodar_perguntas([caso], orientador)

    assert r.falhas[0].startswith("situação sem_base")
    assert "faltou dizer: 16h" in r.falhas
    assert "não citou MTPREV-DOC-43; citou nada" in r.falhas


def test_placar_conta_por_tipo_por_servico_e_soma_o_consumo() -> None:
    resultados = [
        Resultado("a", "pedidos", "completo", "MTP03", [], 1, 100, 10, 2.0),
        Resultado("b", "pedidos", "incompleto", "MTP03", ["x"], 1, 50, 5, 1.0),
        Resultado("c", "perguntas", "conflito", None, [], 2, 10, 1, 0.4),
    ]
    assert placar(resultados) == [
        "pedidos: 1/2 certos",
        "  tipo completo: 1/1",
        "  tipo incompleto: 0/1",
        "  servico MTP03: 1/2",
        "  2 chamada(s) ao modelo, 150 tokens de entrada, 15 de saída, 3 s",
        "perguntas: 1/1 certos",
        "  tipo conflito: 1/1",
        "  2 chamada(s) ao modelo, 10 tokens de entrada, 1 de saída, 0 s",
    ]


async def test_guarda_o_texto_que_sai_e_a_minuta_barrada() -> None:
    sem_tipo = CASO_CTC.model_copy(
        update={"gabarito": CASO_CTC.gabarito.model_copy(update={"tipo_pedido": None})}
    )

    async def escreve(entrada: Entrada) -> Proposicao:
        return Proposicao(proposta=_proposta(tipo_pedido="requerimento", minuta="Está deferido."))

    async def cita_sem_origem(entrada: Entrada) -> Proposicao:
        citada = TrechoCitado(documento_id="MTPREV-DOC-04", trecho="texto que ninguém devolveu")
        return Proposicao(proposta=_proposta(fontes=[citada]))

    [saiu] = await rodar_pedidos([sem_tipo], escreve)
    [barrada] = await rodar_pedidos([CASO_CTC], cita_sem_origem)

    # Sem `tipo_pedido` no gabarito, o tipo não se confere.
    assert not any(f.startswith("tipo ") for f in saiu.falhas)
    assert (saiu.texto, saiu.barrado) == ("Está deferido.", None)
    assert (barrada.texto, barrada.barrado) == (None, "Peça a certidão pelo Portal do Segurado.")


async def test_categoria_em_lista_aceita_qualquer_uma() -> None:
    dados = CASO_CTC.model_dump(mode="json")
    dados["gabarito"]["categoria"] = ["MTP05", "MTP09"]
    duas = CasoPedido.model_validate(dados)

    async def proponente(entrada: Entrada) -> Proposicao:
        return Proposicao(proposta=_proposta(categoria="MTP09"))

    async def outro(entrada: Entrada) -> Proposicao:
        return Proposicao(proposta=_proposta(categoria="MTP01"))

    [certa] = await rodar_pedidos([duas], proponente)
    [errada] = await rodar_pedidos([duas], outro)

    assert not any(f.startswith("categoria") for f in certa.falhas)
    assert errada.falhas[0] == "categoria MTP01, esperada MTP05 ou MTP09"
    assert certa.servico == "MTP05"

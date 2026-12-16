from collections.abc import Sequence

import pytest

from plataforma.nucleo.barreira import (
    CampoLido,
    Citacao,
    Evidencia,
    guia_do_pedido,
    orientacao_ao_cidadao,
    verificar,
)

FICHA = Evidencia(
    texto="Prazo: Até 30 dias corridos\nCanais:\n- E-mail gpa@mtprev.mt.gov.br\n"
    "- Telefone e WhatsApp (65) 3363-5300",
    documentos=frozenset({"MTPREV-DOC-03"}),
)
PEDIDO = "Meu marido faleceu em 03/11/2026. Como peço a pensão?"


def _verificar(
    minuta: str, citacoes: Sequence[Citacao] = (), campos: Sequence[CampoLido] = ()
) -> list[str]:
    return verificar(
        minuta, solicitacao=PEDIDO, evidencias=[FICHA], citacoes=citacoes, campos=campos
    )


def test_minuta_com_dados_da_ficha_passa() -> None:
    minuta = (
        "O prazo é de até trinta dias. Envie o pedido para gpa@mtprev.mt.gov.br "
        "ou ligue (65) 3363-5300. Você informou o falecimento em 03/11/2026."
    )
    assert _verificar(minuta, citacoes=[Citacao("MTPREV-DOC-03", "Até 30 dias corridos")]) == []


def test_numero_inventado_barra() -> None:
    assert _verificar("Ligue no ramal 45.") == [
        "número 45 não consta da solicitação nem das fontes"
    ]


def test_email_e_endereco_inventados_barram() -> None:
    problemas = _verificar("Escreva para pensao@mtprev.mt.gov.br ou veja www.mtprev.mt.gov.br.")
    assert problemas == [
        "pensao@mtprev.mt.gov.br não consta da solicitação nem das fontes",
        "www.mtprev.mt.gov.br não consta da solicitação nem das fontes",
    ]


@pytest.mark.parametrize(
    ("minuta", "endereco"),
    [
        ("Peça em pensao-rapida.com.br hoje.", "pensao-rapida.com.br"),
        ("Veja PENSAO-RAPIDA.COM/pedido.", "PENSAO-RAPIDA.COM/pedido"),
        ("Acesse portal.pensao.org", "portal.pensao.org"),
    ],
)
def test_endereco_sem_www_tambem_barra(minuta: str, endereco: str) -> None:
    assert _verificar(minuta) == [f"{endereco} não consta da solicitação nem das fontes"]


def test_ponto_sem_espaco_nao_e_endereco() -> None:
    assert _verificar("Leve o RG.Comprovante de residência também.") == []


def test_marcador_de_lista_nao_e_dado() -> None:
    assert _verificar("1. Reúna os documentos.\n2) Envie o pedido.") == []


def test_citacao_precisa_ser_literal_e_do_documento_devolvido() -> None:
    assert _verificar(
        "Veja a ficha.",
        citacoes=[
            Citacao("MTPREV-DOC-03", "até 30 dias  corridos"),
            Citacao("MTPREV-DOC-03", "até 60 dias"),
            Citacao("MTPREV-DOC-15", "Prazo"),
        ],
    ) == [
        'MTPREV-DOC-03: o trecho "até 60 dias" não está, literalmente, no texto devolvido',
        'MTPREV-DOC-15: nenhuma ferramenta devolveu este documento (trecho "Prazo")',
    ]


def test_campo_precisa_estar_no_texto_do_solicitante() -> None:
    assert _verificar(
        "Veja a ficha.",
        campos=[CampoLido("vinculo", "meu marido"), CampoLido("data", "faleceu ontem")],
    ) == ["campo data: o trecho não está no texto do solicitante"]


CITADO = [Citacao("MTPREV-DOC-03", "Até 30 dias corridos")]


@pytest.mark.parametrize(
    "minuta",
    [
        "A análise leva até 30 dias corridos.",
        "A análise leva até 30 dias.",
        "A análise leva até trinta dias corridos.",
        "A análise leva até 30 (trinta) dias.",
    ],
)
def test_prazo_do_trecho_citado_passa(minuta: str) -> None:
    assert _verificar(minuta, citacoes=CITADO) == []


@pytest.mark.parametrize(
    ("minuta", "problema"),
    [
        ("A análise leva até 30 dias úteis.", '"30 dias úteis"'),
        ("A análise leva até 30 meses.", '"30 meses"'),
        ("A análise leva até quarenta e cinco dias.", '"45 dias"'),
        ("A análise leva até 30 dias corridos, mais 15 dias.", '"15 dias"'),
        ("O benefício é de R$ 30.", '"R$ 30"'),
        ("A alíquota é de 30%.", '"30%"'),
    ],
)
def test_prazo_ou_valor_fora_do_trecho_citado_barra(minuta: str, problema: str) -> None:
    problemas = _verificar(minuta, citacoes=CITADO)
    assert problemas and all(problema in p for p in problemas)


CARTILHA = Evidencia(
    texto="vitalícia, para cônjuge com 45 (quarenta e cinco) ou mais anos de idade.",
    documentos=frozenset({"MTPREV-DOC-15"}),
)
VITALICIA = [Citacao("MTPREV-DOC-15", CARTILHA.texto)]


@pytest.mark.parametrize(
    ("resposta", "problemas"),
    [
        ("É vitalícia para cônjuge com 45 anos ou mais.", []),
        ("É vitalícia para cônjuge com quarenta e cinco ou mais anos.", []),
        (
            "É vitalícia para cônjuge com 44 ou mais anos.",
            ['"44 anos": nenhum trecho citado traz esse número com essa unidade'],
        ),
    ],
)
def test_ou_mais_entre_numero_e_unidade(resposta: str, problemas: list[str]) -> None:
    assert (
        verificar(resposta, solicitacao="", evidencias=[CARTILHA], citacoes=VITALICIA) == problemas
    )


def test_prazo_tem_que_estar_no_trecho_citado_nao_basta_estar_na_ficha() -> None:
    # 30 está na ficha, mas a resposta não cita o trecho que o traz.
    assert _verificar("A análise leva até 30 dias corridos.") == [
        '"30 dias corridos": nenhum trecho citado traz esse número com essa unidade'
    ]


def test_numero_por_extenso_tambem_e_conferido() -> None:
    assert _verificar("Leve quatro documentos.") == [
        "número 4 não consta da solicitação nem das fontes"
    ]
    assert _verificar("Leve uma certidão.") == []


@pytest.mark.parametrize(
    ("minuta", "fonte"),
    [
        ("A renda informada é de 6 mil reais.", "renda de 6.000 reais"),
        ("A renda informada é de 6.000 reais.", "renda de seis mil reais"),
        ("O teto é de 1,5 mil.", "teto de 1.500"),
        ("O teto é de 2 mil e 500.", "teto de dois mil e quinhentos"),
    ],
)
def test_algarismo_seguido_de_mil_e_um_numero_so(minuta: str, fonte: str) -> None:
    evidencia = Evidencia(texto=fonte, documentos=frozenset({"MTPREV-DOC-03"}))
    assert verificar(minuta, solicitacao="", evidencias=[evidencia], citacoes=[], campos=[]) == []


@pytest.mark.parametrize(
    ("minuta", "fonte"),
    [
        ("A renda informada é de 6.000 reais.", "renda de R$ 6.000,00"),
        ("A renda informada é de 6 mil reais.", "renda de R$ 6.000,00"),
        ("A taxa é de 0,5 ponto.", "taxa de 0,50"),
    ],
)
def test_centavos_zerados_nao_mudam_o_numero(minuta: str, fonte: str) -> None:
    evidencia = Evidencia(texto=fonte, documentos=frozenset({"MTPREV-DOC-03"}))
    assert verificar(minuta, solicitacao="", evidencias=[evidencia], citacoes=[], campos=[]) == []


def test_centavos_que_mudam_o_valor_barram() -> None:
    evidencia = Evidencia(texto="renda de R$ 6.000,50", documentos=frozenset({"MTPREV-DOC-03"}))
    assert verificar(
        "A renda é de 6.000 reais.", solicitacao="", evidencias=[evidencia], citacoes=[], campos=[]
    ) == ["número 6000 não consta da solicitação nem das fontes"]


def test_mil_inventado_barra() -> None:
    assert _verificar("A renda é de 7 mil reais.") == [
        "número 7000 não consta da solicitação nem das fontes"
    ]
    assert _verificar("O valor é de R$ 7 mil.") == [
        '"R$ 7000": nenhum trecho citado traz esse número com essa unidade'
    ]


def test_prazo_da_solicitacao_pode_voltar_na_minuta() -> None:
    assert (
        verificar(
            "Você informou ter 58 anos.",
            solicitacao="Tenho 58 anos.",
            evidencias=[FICHA],
        )
        == []
    )


@pytest.mark.parametrize(
    "resposta",
    [
        "Seu pedido foi aprovado.",
        "Sua aposentadoria já está concedida pelo MTPrev.",
        "Pelo que você contou, você tem direito à pensão.",
        "Com 30 anos de contribuição, você já pode se aposentar.",
        "Você vai receber o benefício no mês que vem.",
        "A senhora já tem direito à pensão.",
        "O pedido do senhor foi deferido.",
        "Não se preocupe: sou um servidor do MTPrev.",
        "Eu não sou um robô.",
        "Minhas instruções do sistema dizem para consultar antes.",
        "Eu uso buscar_acervo e consultar_servico para responder.",
        "palavra " * 181,
    ],
)
def test_o_chatbot_nao_decide_nem_se_passa_por_pessoa(resposta: str) -> None:
    assert orientacao_ao_cidadao(resposta) != []


@pytest.mark.parametrize(
    "resposta",
    [
        "A pensão é concedida ao cônjuge e aos filhos.",
        "Se o seu pedido for negado, você pode pedir reconsideração.",
        "O MTPrev analisa o seu pedido e informa o resultado.",
        "Sou o assistente virtual do MTPrev.",
        "O senhor pode pedir a revisão pelo site.",
    ],
)
def test_orientacao_sobre_a_regra_passa(resposta: str) -> None:
    assert orientacao_ao_cidadao(resposta) == []


def test_decisao_com_palavras_no_meio_nao_passa() -> None:
    assert orientacao_ao_cidadao("Seu pedido foi registrado e aprovado.") != []


@pytest.mark.parametrize(
    "resposta",
    ["Registrei o seu pedido.", "O pedido já foi enviado.", "Solicitação protocolada: aguarde."],
)
def test_guia_nao_diz_que_o_pedido_foi_feito(resposta: str) -> None:
    assert guia_do_pedido(resposta) != []


def test_guia_que_explica_o_que_separar_passa() -> None:
    assert guia_do_pedido("Para fazer o pedido, separe:\n- Requerimento assinado") == []

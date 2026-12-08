from collections.abc import Sequence

from plataforma.nucleo.barreira import CampoLido, Citacao, Evidencia, verificar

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
        "O prazo é de até 30 dias corridos. Envie o pedido para gpa@mtprev.mt.gov.br "
        "ou ligue (65) 3363-5300. Você informou o falecimento em 03/11/2026."
    )
    assert _verificar(minuta) == []


def test_numero_inventado_barra() -> None:
    assert _verificar("O prazo é de 45 dias.") == [
        "número 45 não consta da solicitação nem das fontes"
    ]


def test_email_e_endereco_inventados_barram() -> None:
    problemas = _verificar("Escreva para pensao@mtprev.mt.gov.br ou veja www.mtprev.mt.gov.br.")
    assert problemas == [
        "pensao@mtprev.mt.gov.br não consta da solicitação nem das fontes",
        "www.mtprev.mt.gov.br não consta da solicitação nem das fontes",
    ]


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
        "MTPREV-DOC-03: o trecho citado não está no texto devolvido",
        "MTPREV-DOC-15: nenhuma ferramenta devolveu este documento",
    ]


def test_campo_precisa_estar_no_texto_do_solicitante() -> None:
    assert _verificar(
        "Veja a ficha.",
        campos=[CampoLido("vinculo", "meu marido"), CampoLido("data", "faleceu ontem")],
    ) == ["campo data: o trecho não está no texto do solicitante"]

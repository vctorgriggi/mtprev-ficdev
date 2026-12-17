import pytest

from plataforma.agente.ferramentas import consultar_servico
from plataforma.aplicacao.catalogo import carregar_catalogo
from plataforma.contratos.enums import CodigoServico


def test_catalogo_cobre_mtp01_a_mtp10_uma_vez_cada() -> None:
    codigos = [s.codigo for s in carregar_catalogo().servicos]
    esperados = [c for c in CodigoServico if c is not CodigoServico.OUTROS]
    assert sorted(codigos) == sorted(esperados)


def test_servico_parcial_declara_lacuna() -> None:
    for servico in carregar_catalogo().servicos:
        if servico.cobertura == "parcial":
            assert servico.lacunas, servico.codigo


def test_todo_servico_aponta_documento_do_acervo() -> None:
    # A barreira só aceita trecho da ficha citado com um documento que a ficha declara: sem
    # nenhum, a minuta tirada só da ficha é recusada sempre.
    for servico in carregar_catalogo().servicos:
        assert servico.documentos_acervo, servico.codigo


def test_ficha_leva_ao_modelo_as_divergencias_conhecidas() -> None:
    # O prompt do orientador manda se abster quando a pergunta toca uma delas; fora da ficha,
    # o modelo só veria o lado que a busca trouxe.
    com_divergencia = [s for s in carregar_catalogo().servicos if s.divergencias]
    assert com_divergencia
    for servico in com_divergencia:
        ficha = consultar_servico(servico.codigo)
        assert ficha is not None
        assert "Divergências entre fontes oficiais" in ficha.texto
        for divergencia in servico.divergencias:
            assert f"- {divergencia}" in ficha.texto


def test_ficha_da_aposentadoria_da_o_prazo_de_cada_caso() -> None:
    # Só com os 120 dias da voluntária, o chatbot deu esse prazo à pessoa com deficiência.
    ficha = consultar_servico(CodigoServico.MTP01)
    assert ficha is not None
    assert "Prazo: 120 dias corridos" in ficha.texto
    pcd = "- Aposentadoria especial de pessoa com deficiência (PcD): até 90 (noventa) dias"
    assert pcd in ficha.texto


@pytest.mark.parametrize(
    ("codigo", "caso"),
    [
        (
            CodigoServico.MTP03,
            "- Reversão de cota de pensão por morte: aproximadamente de 30 a 60 dias",
        ),
        (
            CodigoServico.MTP09,
            "- Declaração de Tempo de Contribuição para o INSS: 60 dias corridos",
        ),
    ],
)
def test_ficha_separa_o_prazo_de_servico_que_junta_casos(codigo: CodigoServico, caso: str) -> None:
    ficha = consultar_servico(codigo)
    assert ficha is not None
    assert caso in ficha.texto


def test_ficha_da_ctc_aponta_a_declaracao_para_o_inss() -> None:
    # Nome parecido: o chatbot respondia com o prazo da CTC a quem pedia a declaração.
    ficha = consultar_servico(CodigoServico.MTP05)
    assert ficha is not None
    assert "MTP09" in ficha.texto

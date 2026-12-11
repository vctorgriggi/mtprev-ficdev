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

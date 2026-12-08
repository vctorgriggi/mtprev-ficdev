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

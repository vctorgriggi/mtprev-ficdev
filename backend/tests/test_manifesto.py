from plataforma.acervo.manifesto import carregar_manifesto
from plataforma.aplicacao.catalogo import carregar_catalogo


def test_manifesto_tem_os_53_documentos_em_ordem() -> None:
    ids = [d.identificador for d in carregar_manifesto().documentos]
    assert ids == [f"MTPREV-DOC-{i:02d}" for i in range(1, 54)]


def test_documentos_do_catalogo_estao_no_manifesto() -> None:
    manifesto = carregar_manifesto()
    citados = {d for s in carregar_catalogo().servicos for d in s.documentos_acervo}
    assert {d for d in citados if manifesto.por_id(d) is None} == set()

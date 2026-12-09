"""Corte da resposta em trechos que o endpoint de fala aceita. Sem rede."""

from plataforma.aplicacao.voz import LIMITE_POR_TRECHO, partir_para_fala


def test_texto_curto_vai_inteiro() -> None:
    assert partir_para_fala("  Olá. Tudo certo com o seu pedido.  ") == [
        "Olá. Tudo certo com o seu pedido."
    ]


def test_texto_longo_corta_em_frase_sem_perder_palavra() -> None:
    frases = [f"Frase número {i} da resposta aprovada pelo analista." for i in range(200)]
    texto = " ".join(frases)
    trechos = partir_para_fala(texto)
    assert len(trechos) > 1
    assert all(len(t) <= LIMITE_POR_TRECHO for t in trechos)
    assert all(t.endswith(".") for t in trechos)
    assert " ".join(trechos) == texto


def test_frase_maior_que_o_limite_corta_no_espaco() -> None:
    texto = "palavra " * 30
    trechos = partir_para_fala(texto, limite=50)
    assert all(len(t) <= 50 for t in trechos)
    assert " ".join(trechos).split() == texto.split()

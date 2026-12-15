import pytest

from plataforma.contratos.enums import Perfil, SituacaoSolicitacao, TipoAtor
from plataforma.nucleo.estados import TRANSICOES, TransicaoInvalida, proximas, validar_transicao

S = SituacaoSolicitacao


def test_caminho_feliz_do_final_9() -> None:
    validar_transicao(S.RECEBIDA, S.EM_PROCESSAMENTO, TipoAtor.SISTEMA)
    validar_transicao(S.EM_PROCESSAMENTO, S.AGUARDANDO_REVISAO, TipoAtor.AGENTE)
    validar_transicao(S.AGUARDANDO_REVISAO, S.APROVADA, TipoAtor.HUMANO, Perfil.ANALISTA_BENEFICIOS)
    validar_transicao(S.APROVADA, S.RESPONDIDA, TipoAtor.SISTEMA)


@pytest.mark.parametrize("ator", [TipoAtor.AGENTE, TipoAtor.SISTEMA, TipoAtor.SOLICITANTE])
def test_so_humano_aprova(ator: TipoAtor) -> None:
    with pytest.raises(TransicaoInvalida):
        validar_transicao(S.AGUARDANDO_REVISAO, S.APROVADA, ator)


# O coringa aprova por exceção (tests/test_coringa.py).
@pytest.mark.parametrize(
    "perfil", [p for p in Perfil if p not in {Perfil.ANALISTA_BENEFICIOS, Perfil.CORINGA}]
)
def test_so_analista_de_beneficios_aprova(perfil: Perfil) -> None:
    with pytest.raises(TransicaoInvalida):
        validar_transicao(S.AGUARDANDO_REVISAO, S.APROVADA, TipoAtor.HUMANO, perfil)


def test_humano_sem_perfil_nao_transiciona() -> None:
    with pytest.raises(TransicaoInvalida):
        validar_transicao(S.AGUARDANDO_REVISAO, S.APROVADA, TipoAtor.HUMANO, None)


@pytest.mark.parametrize("para", [S.REPROVADA, S.EM_CORRECAO, S.AGUARDANDO_COMPLEMENTACAO])
@pytest.mark.parametrize("justificativa", [None, "", "   "])
def test_devolucao_exige_justificativa(para: S, justificativa: str | None) -> None:
    with pytest.raises(TransicaoInvalida, match="justificativa"):
        validar_transicao(
            S.AGUARDANDO_REVISAO, para, TipoAtor.HUMANO, Perfil.ANALISTA_BENEFICIOS, justificativa
        )


def test_entrega_so_depois_de_aprovada() -> None:
    origens = {de for (de, para) in TRANSICOES if para is S.RESPONDIDA}
    assert origens == {S.APROVADA}


def test_respondida_e_terminal() -> None:
    assert proximas(S.RESPONDIDA) == []


def test_complementacao_e_correcao_voltam_ao_processamento() -> None:
    assert S.EM_PROCESSAMENTO in proximas(S.AGUARDANDO_COMPLEMENTACAO)
    assert S.EM_PROCESSAMENTO in proximas(S.EM_CORRECAO)
    assert S.EM_PROCESSAMENTO in proximas(S.ERRO_PROCESSAMENTO)


def test_aprovada_so_segue_para_a_entrega() -> None:
    # A aprovação libera a entrega na hora: não há edição depois dela (RF10 se cumpre antes, com
    # nova versão e nova aprovação a cada edição).
    assert proximas(S.APROVADA) == [S.RESPONDIDA]


def test_reprovada_volta_a_revisao_para_o_analista_escrever() -> None:
    assert proximas(S.REPROVADA) == [S.AGUARDANDO_REVISAO]


def test_toda_situacao_tem_saida_ou_e_respondida() -> None:
    for situacao in S:
        assert proximas(situacao) or situacao is S.RESPONDIDA, situacao


def test_transicao_inexistente() -> None:
    with pytest.raises(TransicaoInvalida, match="não existe"):
        validar_transicao(S.RECEBIDA, S.APROVADA, TipoAtor.SISTEMA)

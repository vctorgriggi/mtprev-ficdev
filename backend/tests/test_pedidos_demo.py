from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma import pedidos_demo, segurados_demo
from plataforma.aplicacao import avaliacoes, revisao, solicitacoes
from plataforma.aplicacao.autenticacao import gravar_usuario
from plataforma.contratos.enums import Canal, Perfil, SituacaoSolicitacao
from plataforma.nucleo.barreira import REGRA
from plataforma.persistencia.modelos import SolicitacaoModelo

S = SituacaoSolicitacao
SENHA = "senha-de-teste-longa"
ESPERADO = {
    "vitrine-01": S.AGUARDANDO_REVISAO,
    "vitrine-02": S.AGUARDANDO_REVISAO,
    "vitrine-03": S.AGUARDANDO_REVISAO,
    "vitrine-04": S.AGUARDANDO_COMPLEMENTACAO,
    "vitrine-05": S.AGUARDANDO_REVISAO,
    "vitrine-06": S.RESPONDIDA,
    "vitrine-07": S.RESPONDIDA,
    "vitrine-08": S.ERRO_PROCESSAMENTO,
    "vitrine-09": S.AGUARDANDO_REVISAO,
}


async def _por_chave(sessao: AsyncSession, chave: str) -> SolicitacaoModelo:
    protocolo = await sessao.scalar(
        select(SolicitacaoModelo.protocolo).where(SolicitacaoModelo.chave_idempotencia == chave)
    )
    assert protocolo is not None
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    return solicitacao


async def test_vitrine_passa_pelo_fluxo_e_nao_duplica(sessao: AsyncSession) -> None:
    for perfil in (Perfil.ATENDENTE, Perfil.ANALISTA_BENEFICIOS):
        await gravar_usuario(sessao, login=perfil.value, nome="Teste", perfil=perfil, senha=SENHA)
    await segurados_demo.semear(SENHA)

    linhas = await pedidos_demo.semear()
    assert [linha.split(":")[0] for linha in linhas] == list(ESPERADO)

    for chave, situacao in ESPERADO.items():
        solicitacao = await _por_chave(sessao, chave)
        assert solicitacao.situacao is situacao, chave
        dicionario = await revisao.ultimo_dicionario(sessao, solicitacao)
        if situacao is S.ERRO_PROCESSAMENTO:
            assert dicionario is None
            continue
        assert dicionario is not None
        assert dicionario.resultado_proposto is not None
        assert dicionario.resultado_proposto.conclusao.endswith(pedidos_demo.AVISO)
        barreira = next(v for v in dicionario.verificacoes if v.regra == REGRA)
        if chave == "vitrine-09":
            # O prazo inventado não passa: a minuta fica de fora e o analista vê por quê.
            assert dicionario.minuta_resposta is None
            assert barreira.resultado == "falhou"
            assert "45" in barreira.detalhe
        elif chave == "vitrine-06":
            # O analista reescreveu antes de aprovar: a barreira conferiu a versão do agente.
            assert barreira.resultado == "inconclusivo"
            assert "reescrita" in barreira.detalhe
        elif chave != "vitrine-04":
            # As minutas escritas à mão citam só o que a ficha traz: a barreira as libera.
            assert barreira.resultado == "ok", (chave, barreira.detalhe)
            assert dicionario.minuta_resposta

    correcao = await _por_chave(sessao, "vitrine-03")
    assert [h.para for h in correcao.historico].count(S.EM_CORRECAO) == 1
    complementada = await _por_chave(sessao, "vitrine-05")
    assert len(complementada.complementacoes) == 1
    avaliada = await _por_chave(sessao, "vitrine-06")
    assert await avaliacoes.avaliacao_de(sessao, avaliada) is not None
    portal = await _por_chave(sessao, "vitrine-07")
    assert (portal.canal, portal.segurado_id, portal.cpf_informado) == (
        Canal.PORTAL,
        None,
        "00000000101",
    )

    # De novo: nada novo, e nenhum pedido mudou de situação.
    assert all(linha.endswith("já existe") for linha in await pedidos_demo.semear())
    total = await sessao.scalar(select(func.count()).select_from(SolicitacaoModelo))
    assert total == len(ESPERADO)

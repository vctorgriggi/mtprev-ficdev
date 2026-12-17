"""Quem lê e grava o relatório gerencial: gerar, editar, decidir e regerar (RF08, RF09).

Toda mudança de situação passa por `estados.validar`; só o perfil `analista_gestao` chega aqui
para gravar (a rota impõe). Aprovar um relatório não toca em solicitação nenhuma.
"""

from collections.abc import Sequence
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.agente.precos import custo_usd
from plataforma.auditoria.registro import anotar_decisao, auditar, registrar_passo
from plataforma.config import configuracao
from plataforma.contratos.enums import (
    DecisaoRelatorio,
    Perfil,
    SituacaoRelatorio,
    TipoAtor,
)
from plataforma.indicadores import consultas
from plataforma.indicadores.esquemas import Filtros, Quadro
from plataforma.indicadores.quadros import QUADROS_DO_RELATORIO
from plataforma.persistencia.modelos import (
    RelatorioModelo,
    RelatorioRevisaoModelo,
    RelatorioVersaoModelo,
    UsuarioModelo,
)
from plataforma.relatorios import estados
from plataforma.relatorios.minuta import EntradaMinuta, Redator
from plataforma.relatorios.verificacao import Verificacao, verificar

S = SituacaoRelatorio
TENTATIVAS = 2


class RelatorioInexistente(LookupError):
    pass


class JustificativaObrigatoria(ValueError):
    pass


class AutorNaoAprova(Exception):
    """Quem gerou o relatório ou escreveu o texto não o aprova."""


class MinutaRecusada(Exception):
    """O modelo citou, duas vezes, número que não está nos indicadores."""

    def __init__(self, problemas: list[str]) -> None:
        super().__init__("; ".join(problemas))
        self.problemas = problemas


def quadros_de(relatorio: RelatorioModelo) -> list[Quadro]:
    return [Quadro.model_validate(q) for q in relatorio.indicadores]


def filtros_de(relatorio: RelatorioModelo) -> Filtros:
    return Filtros.model_validate(relatorio.filtros)


def versao_atual(relatorio: RelatorioModelo) -> RelatorioVersaoModelo:
    return relatorio.versoes[-1]


def autores(relatorio: RelatorioModelo) -> list[str]:
    """Os logins de quem não aprova: quem gerou, e quem escreveu a versão atual ou uma edição de
    que ela partiu. Regerar joga fora o texto humano, e essas edições deixam de contar."""
    logins = {relatorio.criado_por.login}
    for versao in reversed(relatorio.versoes):
        if versao.usuario is None:
            break
        logins.add(versao.usuario.login)
    return sorted(logins)


async def _calcular(
    sessao: AsyncSession, filtros: Filtros, relatorio_id: int, geracao: str
) -> tuple[list[Quadro], str]:
    async with auditar("relatorio.calcular", relatorio_id=relatorio_id) as execucao:
        quadros = [await consultas.calcular(sessao, nome, filtros) for nome in QUADROS_DO_RELATORIO]
        versao = await consultas.versao_dos_dados(
            sessao, consultas.conjuntos_usados(QUADROS_DO_RELATORIO, filtros)
        )
        execucao.resumo = {
            "geracao": geracao,
            "quadros": [q.titulo for q in quadros],
            "versao_dados": versao,
        }
    return quadros, versao


def nova_geracao(geracao: str | None) -> str:
    """A chave que junta os passos de uma geração na trilha. A tela manda a sua, para acompanhar
    a geração enquanto ela roda; quem não manda ganha uma."""
    return geracao or uuid4().hex


class _Recusada(Exception):
    pass


async def _redigir(
    redator: Redator, relatorio_id: int, entrada: EntradaMinuta, geracao: str
) -> tuple[str, Verificacao, str | None, str | None]:
    """Duas tentativas: a segunda recebe o que a barreira recusou na primeira. Cada uma fica na
    auditoria; a recusada, como erro com o motivo."""
    for tentativa in range(1, TENTATIVAS + 1):
        try:
            async with auditar(
                "relatorio.gerar",
                ator=TipoAtor.AGENTE,
                relatorio_id=relatorio_id,
                tentativa=tentativa,
                timeout_s=configuracao().tempo_limite_modelo_s,
            ) as execucao:
                redigida = await redator(entrada)
                m = redigida.metricas
                execucao.modelo, execucao.versao_prompt = m.modelo, m.versao_prompt
                execucao.tokens_entrada, execucao.tokens_saida = m.tokens_entrada, m.tokens_saida
                execucao.custo_usd = custo_usd([m])
                execucao.entrada = entrada.model_dump(mode="json")
                execucao.saida = texto = redigida.minuta.texto
                execucao.resumo = {"geracao": geracao, "palavras": len(texto.split())}
                verificacao = verificar(
                    texto, entrada.quadros, entrada.filtros, entrada.versao_dados
                )
                await registrar_passo(
                    "relatorio.conferir",
                    relatorio_id=relatorio_id,
                    tentativa=tentativa,
                    resumo={
                        "geracao": geracao,
                        "conferidos": verificacao.conferidos,
                        "problemas": verificacao.problemas[:5],
                        "causas": len(verificacao.causas),
                    },
                )
                if verificacao.problemas:
                    raise _Recusada("; ".join(verificacao.problemas))
        except _Recusada:
            if tentativa == TENTATIVAS:
                raise MinutaRecusada(verificacao.problemas) from None
            entrada = entrada.model_copy(update={"revisar": verificacao.problemas})
            continue
        return texto, verificacao, m.modelo, m.versao_prompt
    raise AssertionError("inalcançável")


def _nova_versao(
    relatorio: RelatorioModelo,
    texto: str,
    alertas: list[str],
    *,
    autor: TipoAtor,
    usuario: UsuarioModelo | None = None,
    modelo: str | None = None,
    versao_prompt: str | None = None,
) -> RelatorioVersaoModelo:
    numero = versao_atual(relatorio).numero + 1 if relatorio.versoes else 1
    versao = RelatorioVersaoModelo(
        numero=numero,
        texto=texto,
        autor=autor,
        usuario_id=usuario.id if usuario else None,
        modelo=modelo,
        versao_prompt=versao_prompt,
        alertas=alertas,
    )
    relatorio.versoes.append(versao)
    _tocar(relatorio)
    return versao


def _tocar(relatorio: RelatorioModelo) -> None:
    # Versão nova ou decisão nova sem mudar a linha do relatório ainda é atualização.
    relatorio.atualizado_em = func.now()


async def gerar(
    sessao: AsyncSession,
    redator: Redator,
    usuario: UsuarioModelo,
    filtros: Filtros,
    geracao: str | None = None,
) -> RelatorioModelo:
    geracao = nova_geracao(geracao)
    relatorio = RelatorioModelo(
        situacao=S.EM_REVISAO,
        filtros=filtros.model_dump(mode="json"),
        indicadores=[],
        versao_dados="",
        criado_por_id=usuario.id,
        versoes=[],
        revisoes=[],
    )
    sessao.add(relatorio)
    # O id existe antes do cálculo e do modelo, para a auditoria apontar o relatório. Se a
    # geração falhar, a transação volta e o id fica só na trilha, como tentativa sem relatório.
    await sessao.flush()
    try:
        quadros, versao_dados = await _calcular(sessao, filtros, relatorio.id, geracao)
        relatorio.indicadores = [q.model_dump(mode="json") for q in quadros]
        relatorio.versao_dados = versao_dados
        entrada = EntradaMinuta(filtros=filtros, versao_dados=versao_dados, quadros=quadros)
        texto, verificacao, modelo, versao_prompt = await _redigir(
            redator, relatorio.id, entrada, geracao
        )
    except BaseException:
        await sessao.rollback()
        raise
    _nova_versao(
        relatorio,
        texto,
        verificacao.alertas,
        autor=TipoAtor.AGENTE,
        modelo=modelo,
        versao_prompt=versao_prompt,
    )
    await _gravada(relatorio, geracao)
    await sessao.commit()
    return await obter(sessao, relatorio.id, Perfil.ANALISTA_GESTAO)


async def _gravada(relatorio: RelatorioModelo, geracao: str) -> None:
    versao = versao_atual(relatorio)
    await registrar_passo(
        "relatorio.gravar",
        relatorio_id=relatorio.id,
        resumo={"geracao": geracao, "versao": versao.numero, "alertas": len(versao.alertas)},
    )


async def editar(
    sessao: AsyncSession, relatorio: RelatorioModelo, usuario: UsuarioModelo, texto: str
) -> RelatorioModelo:
    """O revisor edita (RF09). Número sem origem e causa viram alerta, não bloqueio: quem decide
    é a pessoa, e o alerta fica gravado na versão."""
    if relatorio.situacao not in estados.PODE_EDITAR:
        raise estados.TransicaoInvalida(f"não se edita relatório {relatorio.situacao}")
    verificacao = verificar(
        texto, quadros_de(relatorio), filtros_de(relatorio), relatorio.versao_dados
    )
    _nova_versao(relatorio, texto, verificacao.alertas, autor=TipoAtor.HUMANO, usuario=usuario)
    anotar_decisao(
        sessao,
        etapa="relatorio.editar",
        responsavel=usuario.login,
        acao=f"versão {versao_atual(relatorio).numero}",
        relatorio_id=relatorio.id,
        saida=texto,
    )
    if relatorio.situacao is S.EM_CORRECAO:
        estados.validar(relatorio.situacao, S.EM_REVISAO)
        relatorio.situacao = S.EM_REVISAO
    await sessao.commit()
    return await obter(sessao, relatorio.id, Perfil.ANALISTA_GESTAO)


async def decidir(
    sessao: AsyncSession,
    relatorio: RelatorioModelo,
    usuario: UsuarioModelo,
    decisao: DecisaoRelatorio,
    justificativa: str | None,
) -> RelatorioModelo:
    justificativa = (justificativa or "").strip() or None
    if decisao in estados.PEDEM_JUSTIFICATIVA and justificativa is None:
        raise JustificativaObrigatoria(f"{decisao} pede justificativa")
    destino = estados.DESTINO_DA_DECISAO[decisao]
    estados.validar(relatorio.situacao, destino)
    if decisao is DecisaoRelatorio.APROVAR and usuario.login in autores(relatorio):
        raise AutorNaoAprova("quem gerou ou editou o relatório não o aprova")
    relatorio.revisoes.append(
        RelatorioRevisaoModelo(
            versao=versao_atual(relatorio).numero,
            revisor_id=usuario.id,
            decisao=decisao,
            justificativa=justificativa,
        )
    )
    relatorio.situacao = destino
    _tocar(relatorio)
    anotar_decisao(
        sessao,
        etapa="relatorio.decidir",
        responsavel=usuario.login,
        acao=decisao,
        relatorio_id=relatorio.id,
        entrada=versao_atual(relatorio).texto,
        saida={"decisao": decisao, "justificativa": justificativa},
    )
    await sessao.commit()
    return await obter(sessao, relatorio.id, Perfil.ANALISTA_GESTAO)


async def regerar(
    sessao: AsyncSession, redator: Redator, relatorio: RelatorioModelo, geracao: str | None = None
) -> RelatorioModelo:
    """Novo processamento: na correção, os mesmos números e a observação do revisor; na
    reprovação, os indicadores recalculados com os mesmos filtros, porque os dados podem ter
    mudado."""
    if relatorio.situacao not in estados.PODE_REGERAR:
        raise estados.TransicaoInvalida(f"não se regera relatório {relatorio.situacao}")
    geracao = nova_geracao(geracao)
    filtros = filtros_de(relatorio)
    if relatorio.situacao is S.REPROVADO:
        quadros, versao_dados = await _calcular(sessao, filtros, relatorio.id, geracao)
    else:
        quadros, versao_dados = quadros_de(relatorio), relatorio.versao_dados
        await registrar_passo(
            "relatorio.calcular",
            relatorio_id=relatorio.id,
            resumo={
                "geracao": geracao,
                "quadros": [q.titulo for q in quadros],
                "versao_dados": versao_dados,
                "reaproveitados": True,
            },
        )
    ultima = relatorio.revisoes[-1] if relatorio.revisoes else None
    entrada = EntradaMinuta(
        filtros=filtros,
        versao_dados=versao_dados,
        quadros=quadros,
        observacao_do_revisor=ultima.justificativa if ultima else None,
    )
    # Os números novos só entram com a versão que os usa: recusada a minuta, o reprovado fica
    # com os que o revisor viu.
    try:
        texto, verificacao, modelo, versao_prompt = await _redigir(
            redator, relatorio.id, entrada, geracao
        )
    except BaseException:
        await sessao.rollback()
        raise
    relatorio.indicadores = [q.model_dump(mode="json") for q in quadros]
    relatorio.versao_dados = versao_dados
    _nova_versao(
        relatorio,
        texto,
        verificacao.alertas,
        autor=TipoAtor.AGENTE,
        modelo=modelo,
        versao_prompt=versao_prompt,
    )
    estados.validar(relatorio.situacao, S.EM_REVISAO)
    relatorio.situacao = S.EM_REVISAO
    await _gravada(relatorio, geracao)
    await sessao.commit()
    return await obter(sessao, relatorio.id, Perfil.ANALISTA_GESTAO)


def _visiveis(perfil: Perfil) -> set[SituacaoRelatorio]:
    # O gestor só vê o que foi aprovado; reprovado não publica (RF09).
    return {S.APROVADO} if perfil is Perfil.GESTOR else set(SituacaoRelatorio)


async def listar(
    sessao: AsyncSession, perfil: Perfil, situacao: SituacaoRelatorio | None = None
) -> Sequence[RelatorioModelo]:
    visiveis = _visiveis(perfil) & ({situacao} if situacao else set(SituacaoRelatorio))
    consulta = (
        select(RelatorioModelo)
        .where(RelatorioModelo.situacao.in_(visiveis))
        .order_by(RelatorioModelo.atualizado_em.desc(), RelatorioModelo.id.desc())
    )
    return (await sessao.scalars(consulta)).all()


async def obter(
    sessao: AsyncSession, relatorio_id: int, perfil: Perfil, *, para_gravar: bool = False
) -> RelatorioModelo:
    # Sem cache da sessão: versões e revisões recém-gravadas vêm junto. Para gravar, a linha fica
    # travada até o commit: duas ações ao mesmo tempo (o duplo clique em regerar) andam em fila, e
    # a segunda vê a situação que a primeira deixou.
    relatorio = await sessao.get(
        RelatorioModelo, relatorio_id, populate_existing=True, with_for_update=para_gravar
    )
    if relatorio is None or relatorio.situacao not in _visiveis(perfil):
        raise RelatorioInexistente(relatorio_id)
    return relatorio

"""Vitrine de pedidos para a demonstração: um por situação que o painel e a área mostram.

`docker compose exec api python -m plataforma.pedidos_demo`, depois de `usuarios_demo` e
`segurados_demo`. As propostas do agente são escritas à mão: nenhuma chamada paga. O resto é o
caminho de verdade (worker, barreira, revisão, entrega, avaliação), e cada pedido para numa
situação estável: nas outras, a varredura do worker chamaria o agente de verdade. Rodar de novo não
duplica; a chave de idempotência marca cada pedido.
"""

import asyncio
import logging
import sys
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.agente.contratos import CampoInformado, Entrada, Proposicao, Proposta, TrechoCitado
from plataforma.aplicacao import avaliacoes, revisao, solicitacoes
from plataforma.aplicacao.revisao import Decisao
from plataforma.contratos.atendimento import Avaliacao
from plataforma.contratos.enums import Canal, CodigoServico, Perfil, SituacaoSolicitacao
from plataforma.persistencia.modelos import SeguradoModelo, SolicitacaoModelo, UsuarioModelo
from plataforma.persistencia.sessao import fabrica_sessoes
from plataforma.worker import TENTATIVAS, entregar_resposta, iniciar_processamento

S = CodigoServico
# Na conclusão, que a ficha mostra: o histórico diz "Agente de IA", e quem olha precisa saber.
AVISO = "[Vitrine de demonstração: escrita à mão, sem chamada ao modelo.]"


def _proposta(
    servico: CodigoServico,
    *,
    conclusao: str,
    fontes: list[tuple[str, str]],
    minuta: str | None,
    campos: Sequence[tuple[str, str, str]] = (),
    pendencias: Sequence[str] = (),
    tipo: Literal["informacao", "requerimento"] = "informacao",
) -> Proposta:
    return Proposta(
        categoria=servico,
        tipo_pedido=tipo,
        campos=[CampoInformado(nome=n, valor=v, trecho=t) for n, v, t in campos],
        pendencias=list(pendencias),
        conclusao=f"{conclusao} {AVISO}",
        fundamentos=[],
        fontes=[TrechoCitado(documento_id=d, trecho=t) for d, t in fontes],
        minuta=minuta,
    )


@dataclass
class Caso:
    chave: str
    servico: CodigoServico
    texto: str
    # Matrícula do segurado de demonstração; sem ela, o pedido vem pelo portal.
    segurado: str | None = None
    # CPF informado no portal: o painel mostra o cadastro que bate, como não verificado.
    cpf_de: str | None = None
    # O que o agente propõe a cada passada, na ordem.
    propostas: list[Proposta] = field(default_factory=list)
    roteiro: Callable[[Pedido], Awaitable[None]] | None = None


@dataclass
class Pedido:
    protocolo: str
    caso: Caso
    passadas: int = 0

    async def agente(self) -> None:
        proposta = self.caso.propostas[self.passadas]
        self.passadas += 1

        async def proponente(_: Entrada) -> Proposicao:
            return Proposicao(proposta=proposta)

        await iniciar_processamento({"proponente": proponente}, self.protocolo)

    async def agente_fora_do_ar(self) -> None:
        async def proponente(_: Entrada) -> Proposicao:
            raise RuntimeError("vitrine: modelo fora do ar, de propósito")

        # A última tentativa: o worker leva o pedido a erro de processamento.
        trava = logging.getLogger("plataforma.worker")
        nivel, trava.level = trava.level, logging.CRITICAL
        try:
            await iniciar_processamento(
                {"proponente": proponente, "job_try": TENTATIVAS}, self.protocolo
            )
        finally:
            trava.level = nivel

    async def decidir(
        self,
        perfil: Perfil,
        decisao: Decisao,
        justificativa: str | None = None,
        pendencias: list[str] | None = None,
    ) -> None:
        async with fabrica_sessoes()() as sessao:
            solicitacao = await _buscar(sessao, self.protocolo)
            dicionario = await revisao.ultimo_dicionario(sessao, solicitacao)
            assert dicionario is not None
            await revisao.revisar(
                sessao,
                solicitacao,
                await _usuario(sessao, perfil),
                decisao,
                justificativa,
                versao=dicionario.versao,
                pendencias=pendencias or [],
            )

    async def editar(self, texto: str) -> None:
        async with fabrica_sessoes()() as sessao:
            solicitacao = await _buscar(sessao, self.protocolo)
            dicionario = await revisao.ultimo_dicionario(sessao, solicitacao)
            assert dicionario is not None
            await revisao.editar_minuta(
                sessao,
                solicitacao,
                await _usuario(sessao, Perfil.ANALISTA_BENEFICIOS),
                versao=dicionario.versao,
                texto=texto,
            )

    async def complementar(self, texto: str) -> None:
        async with fabrica_sessoes()() as sessao:
            solicitacao = await _buscar(sessao, self.protocolo)
            dicionario = await revisao.ultimo_dicionario(sessao, solicitacao)
            pedidas = dicionario.revisao.pendencias if dicionario and dicionario.revisao else []
            await solicitacoes.complementar(sessao, solicitacao, texto=texto, pendencias=pedidas)

    async def entregar(self) -> None:
        await entregar_resposta({}, self.protocolo)

    async def avaliar(self, nota: Avaliacao, comentario: str) -> None:
        async with fabrica_sessoes()() as sessao:
            await avaliacoes.avaliar(
                sessao, await _buscar(sessao, self.protocolo), nota, comentario
            )


async def _buscar(sessao: AsyncSession, protocolo: str) -> SolicitacaoModelo:
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    return solicitacao


async def _usuario(sessao: AsyncSession, perfil: Perfil) -> UsuarioModelo:
    consulta = select(UsuarioModelo).where(UsuarioModelo.login == perfil.value)
    usuario = (await sessao.execute(consulta)).scalar_one_or_none()
    if usuario is None:
        sys.exit(f"falta o usuário {perfil.value}: rode antes python -m plataforma.usuarios_demo")
    return usuario


# --- roteiros: o que acontece com cada pedido depois de aberto ---------------------------------


async def _so_o_agente(p: Pedido) -> None:
    await p.agente()


async def _correcao(p: Pedido) -> None:
    await p.agente()
    await p.decidir(
        Perfil.ANALISTA_BENEFICIOS,
        "em_correcao",
        "Inclua o prazo de emissão para ex-servidor e os canais de atendimento.",
    )
    await p.agente()


async def _complementacao_pedida(p: Pedido) -> None:
    await p.agente()
    await p.decidir(
        Perfil.ATENDENTE,
        "aguardando_complementacao",
        "Para a revisão andar, faltam o requerimento detalhado e os documentos pessoais.",
        ["Requerimento detalhado e assinado", "Cópia de RG, CPF e título de eleitor"],
    )


async def _complementacao_respondida(p: Pedido) -> None:
    await p.agente()
    await p.decidir(
        Perfil.ATENDENTE,
        "aguardando_complementacao",
        "Precisamos saber quem é o servidor titular para localizar o cadastro.",
        ["Nome completo e matrícula do servidor titular"],
    )
    await p.complementar("Sou a própria servidora: Demonstração Pereira, matrícula DEMO-0099.")
    await p.agente()


async def _respondido_e_avaliado(p: Pedido) -> None:
    await p.agente()
    minuta = p.caso.propostas[0].minuta or ""
    await p.editar(minuta + "\n\nSe ficar alguma dúvida, responda por este canal.")
    await p.decidir(Perfil.ANALISTA_BENEFICIOS, "aprovada")
    await p.entregar()
    await p.avaliar(Avaliacao.OTIMO, "Resposta clara e rápida.")


async def _respondido(p: Pedido) -> None:
    await p.agente()
    await p.decidir(Perfil.ANALISTA_BENEFICIOS, "aprovada")
    await p.entregar()


async def _erro(p: Pedido) -> None:
    await p.agente_fora_do_ar()


# --- os pedidos -----------------------------------------------------------------------------

CASOS = [
    Caso(
        chave="vitrine-01",
        servico=S.MTP03,
        texto=(
            "Meu marido era servidor efetivo da Secretaria de Educação e faleceu no mês passado. "
            "Quero saber como pedir a pensão por morte e quais documentos preciso levar."
        ),
        propostas=[
            _proposta(
                S.MTP03,
                campos=[("vinculo_com_falecido", "cônjuge", "Meu marido era servidor efetivo")],
                conclusao="Orientar a viúva sobre os documentos e o canal do pedido de pensão.",
                fontes=[
                    ("MTPREV-DOC-03", "Do falecido, certidão de óbito, RG e CPF"),
                    ("MTPREV-DOC-03", "Prazo: Até 30 dias corridos"),
                ],
                minuta=(
                    "Sentimos muito pela sua perda.\n\n"
                    "Como cônjuge, você pode pedir a pensão por morte. Separe:\n"
                    "- o requerimento de pensão por morte;\n"
                    "- do falecido, certidão de óbito, RG e CPF;\n"
                    "- o seu RG, CPF e comprovante de endereço;\n"
                    "- a certidão de casamento com averbação;\n"
                    "- a declaração de acúmulo ou não acúmulo.\n\n"
                    "No momento, a pensão está indisponível no Portal do Segurado: o pedido vai "
                    "pelo e-mail gpa@mtprev.mt.gov.br ou é presencial, com agendamento. A análise "
                    "leva até 30 dias corridos."
                ),
            )
        ],
        roteiro=_so_o_agente,
    ),
    Caso(
        chave="vitrine-02",
        servico=S.MTP01,
        segurado="DEMO-0001",
        texto=(
            "Sou professora, tenho 58 anos e 31 anos de contribuição. Quero pedir minha "
            "aposentadoria voluntária. O que preciso fazer?"
        ),
        propostas=[
            _proposta(
                S.MTP01,
                tipo="requerimento",
                campos=[
                    ("idade", "58 anos", "tenho 58 anos"),
                    ("tempo_de_contribuicao", "31 anos", "31 anos de contribuição"),
                ],
                conclusao=(
                    "Orientar o pedido da aposentadoria voluntária no Portal do Segurado; a "
                    "elegibilidade é conferida na análise do processo."
                ),
                fontes=[
                    (
                        "MTPREV-DOC-02",
                        "Desde 01/12/2026, pelo Portal do Segurado, em Novo Pedido, Aposentadoria, "
                        '"Solicitar vida funcional para concessão de aposentadoria (voluntária)"',
                    ),
                    ("MTPREV-DOC-02", "Prazo: 120 dias corridos"),
                ],
                minuta=(
                    "Olá. O pedido de aposentadoria voluntária é feito no Portal do Segurado, em "
                    'Novo Pedido, Aposentadoria, "Solicitar vida funcional para concessão de '
                    'aposentadoria (voluntária)".\n\n'
                    "Tenha em mãos o documento oficial de identificação com foto, o comprovante "
                    "de residência e o último holerite. O requerimento e a declaração de acúmulo "
                    "de cargos são preenchidos no formulário online. O seu órgão de origem junta "
                    "a Vida Funcional ao processo.\n\n"
                    "O prazo de análise é de 120 dias corridos. Os requisitos de idade e tempo de "
                    "contribuição são conferidos nessa análise."
                ),
            )
        ],
        roteiro=_so_o_agente,
    ),
    Caso(
        chave="vitrine-03",
        servico=S.MTP05,
        texto=(
            "Trabalhei como servidora estadual por alguns anos e pedi exoneração. Preciso da "
            "certidão de tempo de contribuição para levar ao INSS."
        ),
        propostas=[
            _proposta(
                S.MTP05,
                conclusao="Orientar a ex-servidora sobre os documentos da CTC.",
                fontes=[("MTPREV-DOC-04", "Portal do Segurado > Novo Pedido > Outros Serviços")],
                minuta=(
                    "Olá. Como ex-servidora, você pode pedir a Certidão de Tempo de Contribuição "
                    "pelo Portal do Segurado > Novo Pedido > Outros Serviços. Separe documento "
                    "com foto e CPF, PIS/PASEP/NIT e Carteira de Trabalho, comprovante de "
                    "residência recente e os comprovantes do período trabalhado."
                ),
            ),
            _proposta(
                S.MTP05,
                conclusao="Orientar a ex-servidora sobre documentos, prazo e canais da CTC.",
                fontes=[
                    ("MTPREV-DOC-04", "Portal do Segurado > Novo Pedido > Outros Serviços"),
                    ("MTPREV-DOC-04", "Até 30 dias corridos (ex-servidor)"),
                    ("MTPREV-DOC-04", "Comprovante de residência de até 90 dias"),
                ],
                minuta=(
                    "Olá. Como ex-servidora, você pode pedir a Certidão de Tempo de Contribuição "
                    "pelo Portal do Segurado > Novo Pedido > Outros Serviços, pelo App MT Cidadão "
                    "ou presencialmente.\n\n"
                    "Separe documento com foto e CPF, PIS/PASEP/NIT e Carteira de Trabalho, "
                    "comprovante de residência de até 90 dias e os comprovantes do período "
                    "trabalhado.\n\n"
                    "Para ex-servidor, a emissão leva até 30 dias corridos."
                ),
            ),
        ],
        roteiro=_correcao,
    ),
    Caso(
        chave="vitrine-04",
        servico=S.MTP08,
        segurado="DEMO-0002",
        texto=(
            "Sou aposentado e acho que o cálculo do meu benefício ficou errado: não consideraram "
            "a minha última promoção. Quero pedir a revisão."
        ),
        propostas=[
            _proposta(
                S.MTP08,
                tipo="requerimento",
                pendencias=[
                    "Requerimento detalhado e assinado",
                    "Cópia de RG, CPF e título de eleitor",
                    "Comprovante de residência",
                ],
                conclusao="Pedido de revisão sem os documentos exigidos; pedir complementação.",
                fontes=[("MTPREV-DOC-07", "Requerimento detalhado e assinado")],
                minuta=(
                    "Olá. Para analisarmos a revisão do seu benefício, envie o requerimento "
                    "detalhado e assinado, explicando a promoção que não foi considerada, com "
                    "cópia de RG, CPF e título de eleitor e o comprovante de residência."
                ),
            )
        ],
        roteiro=_complementacao_pedida,
    ),
    Caso(
        chave="vitrine-05",
        servico=S.MTP09,
        texto=(
            "Preciso de uma declaração de dependentes previdenciários para incluir no meu plano "
            "de saúde."
        ),
        propostas=[
            _proposta(
                S.MTP09,
                conclusao="Falta identificar o servidor titular.",
                fontes=[
                    (
                        "MTPREV-DOC-01",
                        'Declaração de Dependentes Previdenciários, "Até 05 (cinco) dias úteis"',
                    )
                ],
                minuta=None,
                pendencias=["Nome completo e matrícula do servidor titular"],
            ),
            _proposta(
                S.MTP09,
                campos=[("matricula", "DEMO-0099", "matrícula DEMO-0099")],
                conclusao="Emitir a Declaração de Dependentes Previdenciários.",
                fontes=[
                    (
                        "MTPREV-DOC-01",
                        'Declaração de Dependentes Previdenciários, "Até 05 (cinco) dias úteis"',
                    )
                ],
                minuta=(
                    "Olá. Recebemos a sua identificação. A Declaração de Dependentes "
                    "Previdenciários fica pronta em até 05 (cinco) dias úteis, e avisaremos por "
                    "aqui."
                ),
            ),
        ],
        roteiro=_complementacao_respondida,
    ),
    Caso(
        chave="vitrine-06",
        servico=S.MTP07,
        segurado="DEMO-0003",
        texto="Recebi um aviso sobre o censo previdenciário. Quando e como eu faço o meu?",
        propostas=[
            _proposta(
                S.MTP07,
                conclusao="Orientar a pensionista sobre o período e os canais do censo.",
                fontes=[
                    (
                        "MTPREV-DOC-06",
                        "Em 2027, no mês de aniversário do titular do benefício previdenciário",
                    ),
                    ("MTPREV-DOC-06", "Prazo: No máximo 30 minutos"),
                ],
                minuta=(
                    "Olá. O censo previdenciário de 2027 é feito no mês de aniversário do titular "
                    "do benefício. Ele pode ser feito online, com o login MT Cidadão ou Nota MT, e "
                    "leva no máximo 30 minutos. O atendimento presencial é só com agendamento, "
                    "pelo (65) 3363-5300."
                ),
            )
        ],
        roteiro=_respondido_e_avaliado,
    ),
    Caso(
        chave="vitrine-07",
        servico=S.MTP02,
        cpf_de="DEMO-0001",
        texto="Quero saber quando posso me aposentar. Como faço uma simulação?",
        propostas=[
            _proposta(
                S.MTP02,
                conclusao="Indicar o simulador online.",
                fontes=[
                    ("MTPREV-DOC-08", "A simulação pode ser feita no simulador online do MTPrev"),
                ],
                minuta=(
                    "Olá. A simulação pode ser feita no simulador online do MTPrev. Há um "
                    "simulador para o Poder Executivo e outro para os demais Poderes: use o do "
                    "Poder em que você trabalha. O resultado é uma estimativa; a análise oficial "
                    "acontece quando você pede a aposentadoria."
                ),
            )
        ],
        roteiro=_respondido,
    ),
    Caso(
        chave="vitrine-08",
        servico=S.MTP04,
        texto=(
            "Quero averbar o tempo em que trabalhei na prefeitura antes de entrar no serviço "
            "estadual."
        ),
        roteiro=_erro,
    ),
    Caso(
        chave="vitrine-09",
        servico=S.MTP05,
        segurado="DEMO-0002",
        texto="Perdi a minha certidão de tempo de contribuição e preciso de uma segunda via.",
        propostas=[
            # O "agente" inventa um prazo que a ficha não traz: a barreira segura a minuta.
            _proposta(
                S.MTP05,
                conclusao="Emitir a segunda via da CTC.",
                fontes=[("MTPREV-DOC-04", "de 15 a 30 dias (2ª via)")],
                minuta="Olá. A segunda via da sua certidão fica pronta em 45 dias.",
            )
        ],
        roteiro=_so_o_agente,
    ),
]


async def _abrir(caso: Caso) -> tuple[str, str | None] | None:
    """Abre o pedido; None se a vitrine já o tem."""
    async with fabrica_sessoes()() as sessao:
        existente = await sessao.scalar(
            select(SolicitacaoModelo.protocolo).where(
                SolicitacaoModelo.chave_idempotencia == caso.chave
            )
        )
        if existente is not None:
            return None
        segurado_id = cpf = None
        matricula = caso.segurado or caso.cpf_de
        if matricula is not None:
            segurado = (
                await sessao.execute(
                    select(SeguradoModelo).where(SeguradoModelo.matricula == matricula)
                )
            ).scalar_one_or_none()
            if segurado is None:
                sys.exit(
                    f"falta o segurado {matricula}: rode antes python -m plataforma.segurados_demo"
                )
            if caso.segurado:
                segurado_id = segurado.id
            else:
                cpf = segurado.cpf
        solicitacao, _, codigo = await solicitacoes.criar(
            sessao,
            servico=caso.servico,
            texto=caso.texto,
            canal=Canal.AREA_SEGURADO if caso.segurado else Canal.PORTAL,
            cpf=cpf,
            chave_idempotencia=caso.chave,
            segurado_id=segurado_id,
        )
        # Pela área, o acompanhamento é pelo login; o código só serve ao portal.
        return solicitacao.protocolo, None if caso.segurado else codigo


async def semear() -> list[str]:
    linhas = []
    for caso in CASOS:
        aberto = await _abrir(caso)
        if aberto is None:
            linhas.append(f"{caso.chave}: já existe")
            continue
        protocolo, codigo = aberto
        if caso.roteiro is not None:
            await caso.roteiro(Pedido(protocolo, caso))
        async with fabrica_sessoes()() as sessao:
            situacao = (await _buscar(sessao, protocolo)).situacao
        assert situacao in ESTAVEIS, f"{caso.chave} parou em {situacao}"
        onde = f"código {codigo}" if codigo else f"área do segurado {caso.segurado}"
        linhas.append(f"{caso.chave}: {protocolo}  {situacao}  ({onde})")
    return linhas


# Onde a varredura do worker não mexe: em qualquer outra, ela chamaria o agente de verdade.
ESTAVEIS = {
    SituacaoSolicitacao.AGUARDANDO_REVISAO,
    SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO,
    SituacaoSolicitacao.RESPONDIDA,
    SituacaoSolicitacao.ERRO_PROCESSAMENTO,
}


def main() -> None:
    for linha in asyncio.run(semear()):
        print(linha)


if __name__ == "__main__":
    main()

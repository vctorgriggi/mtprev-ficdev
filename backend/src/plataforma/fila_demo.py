"""Fila de pedidos para a demonstração, processada pelo agente de verdade.

`docker compose exec api python -m plataforma.fila_demo`, com o worker no ar e a chave da OpenAI,
depois do `semear` (os casos são de segurados da massa). Custa chamadas pagas: o agente em cada
pedido, a voz e a transcrição do pedido em áudio.

O caminho é o da API: os anexos passam pela mesma validação, o pedido entra na fila e o worker o
processa (OCR, agente, barreira). Depois, parte da fila recebe a decisão da equipe (`ROTEIROS`):
aprovação e entrega, avaliação, correção, reprovação, complementação pedida e respondida. A decisão
passa pelas mesmas funções do painel e só aprova minuta que passou na barreira; o resto fica em
aguardando revisão, para a pessoa no painel. Rodar de novo não duplica: a chave de idempotência
marca cada pedido, e o roteiro só vale para quem ainda espera a primeira decisão humana.
"""

import argparse
import asyncio
import contextlib
import io
import sys
import tempfile
import time
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from arq import create_pool
from arq.connections import RedisSettings
from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from plataforma.api.fila import Fila, FilaArq
from plataforma.aplicacao import anexos, avaliacoes, revisao, solicitacoes
from plataforma.aplicacao.voz import LocutorOpenAI
from plataforma.armazenamento import Armazenamento, dos_anexos
from plataforma.config import configuracao
from plataforma.contratos.atendimento import Avaliacao
from plataforma.contratos.enums import (
    Canal,
    CodigoServico,
    Perfil,
    SituacaoSolicitacao,
    TipoAtor,
)
from plataforma.geradores.casos import gerar_casos
from plataforma.geradores.folha import DPI
from plataforma.geradores.parametros import parametros
from plataforma.persistencia.modelos import SeguradoModelo, SolicitacaoModelo, UsuarioModelo
from plataforma.persistencia.sessao import fabrica_sessoes
from plataforma.usuarios_demo import login_do_segundo
from plataforma.worker import PARADAS

S = CodigoServico
# Devolve o nome do arquivo e o áudio.
Falar = Callable[[str], Awaitable[tuple[str, bytes]]]


@dataclass(frozen=True)
class Pedido:
    chave: str
    servico: CodigoServico
    texto: str
    # Matrícula de quem pede pela área do segurado; sem ela, o pedido vem pelo portal.
    matricula: str | None = None
    cpf: str | None = None
    arquivos: tuple[anexos.Anexo, ...] = ()
    # Pedido sem texto: um recado de voz com esta fala.
    fala: str | None = None


# Dúvidas sem anexo, do jeito que chegam: umas formais, outras com pressa ou sem pontuação.
PERGUNTAS: list[tuple[CodigoServico, str]] = [
    (
        S.MTP01,
        "Boa tarde. Sou agente penitenciário, tenho 52 anos e 27 anos de serviço no Estado. Já "
        "posso me aposentar? Se ainda não, quanto tempo falta mais ou menos?",
    ),
    (
        S.MTP02,
        "Como faço uma simulação da minha aposentadoria? Queria saber quanto vou receber antes "
        "de dar entrada no pedido.",
    ),
    (
        S.MTP03,
        "Minha mãe era aposentada do Estado e faleceu semana passada. Meu pai tem direito à "
        "pensão? Ele tem 74 anos e eu que vou ajudar ele com os papéis.",
    ),
    (
        S.MTP04,
        "Trabalhei 8 anos de carteira assinada numa empresa privada antes de passar no concurso. "
        "Esse tempo conta para a aposentadoria? O que eu preciso pedir?",
    ),
    (
        S.MTP05,
        "Pedi exoneração do Estado no ano passado e agora estou no INSS. Preciso da certidão de "
        "tempo de contribuição. Quanto tempo demora para sair?",
    ),
    (
        S.MTP06,
        "Esqueci de fazer a prova de vida no mês do meu aniversário. Meu pagamento vai ser "
        "bloqueado? O que eu faço agora?",
    ),
    (
        S.MTP07,
        "Recebi um aviso sobre o censo previdenciário. É obrigatório? Dá para fazer pela internet?",
    ),
    (
        S.MTP08,
        "Acho que a minha aposentadoria foi calculada errado: veio menor que a de um colega que "
        "entrou junto comigo, no mesmo cargo. Como peço uma revisão?",
    ),
    (
        S.MTP09,
        "Preciso de uma declaração de que sou aposentado pelo MTPrev para apresentar no banco. "
        "Como consigo?",
    ),
    (
        S.MTP10,
        "Dei entrada na minha aposentadoria em agosto e até agora nada. Como acompanho o "
        "andamento? Não lembro o número do protocolo.",
    ),
    (
        S.MTP03,
        "oi bom dia, meu esposo faleceu e era policial militar, a pensao e com vcs mesmo ou com "
        "a PM? to perdida",
    ),
    (
        S.OUTROS,
        "Vocês fazem empréstimo consignado para aposentados? Qual é a taxa de juros?",
    ),
]

FALA = (
    S.MTP04,
    "Olá, bom dia. Eu sou servidora da saúde, trabalho no hospital regional, e queria saber se "
    "eu consigo averbar o tempo em que trabalhei como contratada antes do concurso. Era contrato "
    "temporário, uns quatro anos. Obrigada.",
)
# Dos três segurados com login (`segurados_demo`): em cada conta, um pedido fica esperando a
# resposta às pendências e outro sai respondido sem avaliação, para o cidadão fazer as duas na hora.
PEDIDOS_DAS_CONTAS = [
    Pedido(
        "fila-conta-01-pendencia",
        S.MTP05,
        "Vou pedir exoneração para assumir outro concurso, no INSS, e preciso da certidão de "
        "tempo de contribuição do período em que dei aula no Estado.",
        matricula="DEMO-0001",
    ),
    Pedido(
        "fila-conta-01-resposta",
        S.MTP04,
        "Trabalhei 4 anos de carteira assinada numa escola particular antes do concurso. Esse "
        "tempo conta para a minha aposentadoria?",
        matricula="DEMO-0001",
    ),
    Pedido(
        "fila-conta-02-pendencia",
        S.MTP08,
        "Quero pedir a revisão da minha aposentadoria: o tempo de serviço militar obrigatório não "
        "entrou no cálculo.",
        matricula="DEMO-0002",
    ),
    Pedido(
        "fila-conta-02-resposta",
        S.MTP06,
        "Como faço a prova de vida este ano? Moro no interior e não consigo ir até Cuiabá.",
        matricula="DEMO-0002",
    ),
    Pedido(
        "fila-conta-03-pendencia",
        S.MTP03,
        "Quero incluir a minha filha de 17 anos como dependente na pensão que recebo.",
        matricula="DEMO-0003",
    ),
    Pedido(
        "fila-conta-03-resposta",
        S.MTP07,
        "Recebi o aviso do censo previdenciário. Como pensionista, eu também preciso fazer?",
        matricula="DEMO-0003",
    ),
]

_VOZ_DO_RECADO = (
    "Fale como uma pessoa comum deixando um recado de voz pelo celular: natural, sem formalidade."
)


@dataclass(frozen=True)
class Roteiro:
    """O que a equipe do MTPrev faz com o pedido depois do agente."""

    decisao: Literal["aprovar", "corrigir", "reprovar", "pedir", "complementar"]
    # Do analista que devolve ou reprova; no pedir e no complementar, do atendente.
    justificativa: str | None = None
    # O que o analista acrescenta à minuta antes de aprovar: a edição gera versão nova.
    acrescimo: str | None = None
    # A resposta do cidadão às pendências, no complementar.
    resposta: str | None = None
    nota: Avaliacao | None = None
    comentario: str | None = None


_FALTAM = "Para a análise andar, faltam os documentos listados."
A = Avaliacao
# As decisões dependem do tipo de pedido, não do texto que o modelo escreveu: a devolução pede o
# que costuma faltar numa resposta assim, e a aprovação exige minuta que passou na barreira.
ROTEIROS: dict[str, Roteiro] = {
    "fila-pergunta-07": Roteiro("aprovar", nota=A.OTIMO, comentario="Resposta rápida e clara."),
    "fila-pergunta-11": Roteiro(
        "aprovar", nota=A.OTIMO, comentario="Tirou a minha dúvida, obrigada."
    ),
    "fila-pergunta-06": Roteiro(
        "aprovar",
        acrescimo="Se ainda ficar alguma dúvida, responda por este canal.",
        nota=A.BOM,
        comentario="Fiquei mais tranquilo.",
    ),
    "fila-pergunta-12": Roteiro(
        "aprovar",
        nota=A.REGULAR,
        comentario="Queria saber a taxa, mas pelo menos sei onde perguntar.",
    ),
    "fila-pergunta-04": Roteiro(
        "aprovar",
        nota=A.RUIM,
        comentario="Esperava que o MTPrev pedisse a certidão ao INSS por mim.",
    ),
    "fila-caso-018": Roteiro(
        "aprovar", nota=A.BOM, comentario="Agora é aguardar o agendamento da visita."
    ),
    "fila-caso-008": Roteiro("aprovar"),
    "fila-recado-01": Roteiro("aprovar"),
    "fila-pergunta-02": Roteiro(
        "corrigir",
        "Diga onde fica o simulador no site do MTPrev e quais dados a pessoa precisa ter em mãos.",
    ),
    "fila-pergunta-05": Roteiro(
        "corrigir",
        "A resposta ficou curta: além do prazo, inclua os documentos e o canal para pedir a CTC.",
    ),
    "fila-pergunta-03": Roteiro(
        "corrigir", "Inclua os documentos que o pai precisa apresentar e o canal do pedido."
    ),
    "fila-caso-012": Roteiro(
        "reprovar",
        "A minuta não responde ao que a pessoa pediu; a resposta será escrita pelo analista.",
    ),
    "fila-conta-01-pendencia": Roteiro("pedir", _FALTAM),
    "fila-conta-02-pendencia": Roteiro("pedir", _FALTAM),
    "fila-conta-03-pendencia": Roteiro("pedir", _FALTAM),
    "fila-conta-01-resposta": Roteiro("aprovar"),
    "fila-conta-02-resposta": Roteiro("aprovar"),
    "fila-conta-03-resposta": Roteiro("aprovar"),
    "fila-caso-002": Roteiro("pedir", _FALTAM),
    "fila-caso-011": Roteiro("pedir", _FALTAM),
    "fila-caso-016": Roteiro("pedir", _FALTAM),
    "fila-caso-024": Roteiro("pedir", _FALTAM),
    "fila-caso-021": Roteiro(
        "complementar",
        _FALTAM,
        resposta=(
            "Corrigindo: no requerimento marquei solteiro por engano. Sou viúvo, fui casado com "
            "a Débora desde 2004. A certidão de casamento eu levo ao protocolo."
        ),
    ),
    "fila-caso-005": Roteiro(
        "complementar",
        _FALTAM,
        resposta=(
            "Os laudos com o CID e os exames eu levo no dia da perícia. Moro em Várzea Grande: "
            "qual é a clínica mais perto para agendar?"
        ),
    ),
    "fila-caso-019": Roteiro(
        "complementar",
        _FALTAM,
        resposta=(
            "Já tentei pelo MT Cidadão e a senha não funciona. Prefiro o atendimento "
            "presencial: posso ir à sede sem agendar?"
        ),
    ),
}


def _em_pdf(caminho: Path) -> tuple[str, bytes]:
    if caminho.suffix == ".pdf":
        return caminho.name, caminho.read_bytes()
    # RF02 não aceita imagem: a foto do formulário chega como PDF de uma página, como o celular
    # exporta.
    pdf = io.BytesIO()
    Image.open(caminho).convert("RGB").save(pdf, "PDF", resolution=DPI)
    return caminho.with_suffix(".pdf").name, pdf.getvalue()


def montar(pasta: Path, quantos: int = 30) -> list[Pedido]:
    """Os casos com formulário do gerador e as perguntas sem anexo, intercalados como numa fila;
    os pedidos das contas de demonstração no fim."""
    maximo = configuracao().anexo_max_bytes
    com_anexo = []
    for numero, caso in enumerate(gerar_casos(parametros(), pasta, quantos), start=1):
        arquivos = tuple(
            anexos.validar(*_em_pdf(pasta / caso.identificador / a.nome), maximo)
            for a in caso.arquivos
        )
        # Na pensão quem pede é o dependente, que não tem login: vem pelo portal, com o CPF dele.
        pela_area = caso.servico is not S.MTP03 and numero % 2 == 1
        com_anexo.append(
            Pedido(
                chave=f"fila-{caso.identificador.lower()}",
                servico=caso.servico,
                texto=caso.texto,
                matricula=caso.matricula if pela_area else None,
                cpf=None if pela_area else caso.cpf,
                arquivos=arquivos,
            )
        )
    sem_anexo = [Pedido(f"fila-pergunta-{i:02d}", s, t) for i, (s, t) in enumerate(PERGUNTAS, 1)]
    sem_anexo.append(Pedido("fila-recado-01", FALA[0], "", fala=FALA[1]))
    passo = len(com_anexo) / len(sem_anexo)
    posicao = {id(p): i for i, p in enumerate(com_anexo)} | {
        id(p): (i + 0.5) * passo for i, p in enumerate(sem_anexo)
    }
    return sorted(com_anexo + sem_anexo, key=lambda p: posicao[id(p)]) + PEDIDOS_DAS_CONTAS


async def _falar(texto: str) -> tuple[str, bytes]:
    locutor = LocutorOpenAI(configuracao().modelo_voz, "nova", instrucoes=_VOZ_DO_RECADO)
    return "recado.mp3", await locutor(texto)


async def abrir(
    pedidos: Sequence[Pedido], fila: Fila, armazenamento: Armazenamento, falar: Falar = _falar
) -> list[str]:
    """Abre e põe na fila o que ainda não existe; devolve os protocolos abertos agora."""
    maximo = configuracao().anexo_max_bytes
    abertos = []
    for pedido in pedidos:
        async with fabrica_sessoes()() as sessao:
            existente = await sessao.scalar(
                select(SolicitacaoModelo.protocolo).where(
                    SolicitacaoModelo.chave_idempotencia == pedido.chave
                )
            )
            if existente is not None:
                continue
            segurado_id = None
            if pedido.matricula is not None:
                segurado_id = await sessao.scalar(
                    select(SeguradoModelo.id).where(SeguradoModelo.matricula == pedido.matricula)
                )
                if segurado_id is None:
                    sys.exit(
                        f"falta o segurado {pedido.matricula}: rode antes o semear e o "
                        "segurados_demo"
                    )
            arquivos = list(pedido.arquivos)
            if pedido.fala is not None:
                arquivos.append(anexos.validar(*await falar(pedido.fala), maximo))
            guardados = [await anexos.guardar(armazenamento, a) for a in arquivos]
            solicitacao, _, _ = await solicitacoes.criar(
                sessao,
                servico=pedido.servico,
                texto=pedido.texto,
                canal=Canal.AREA_SEGURADO if segurado_id else Canal.PORTAL,
                cpf=pedido.cpf,
                chave_idempotencia=pedido.chave,
                anexos=guardados,
                segurado_id=segurado_id,
            )
            await fila.processar(solicitacao.protocolo, solicitacoes.rodada(solicitacao))
            abertos.append(solicitacao.protocolo)
    return abertos


async def _esperar(chaves: list[str], limite_s: int) -> list[tuple[str, str, str, int]]:
    inicio = time.monotonic()
    while True:
        async with fabrica_sessoes()() as sessao:
            consulta = (
                select(SolicitacaoModelo)
                .where(SolicitacaoModelo.chave_idempotencia.in_(chaves))
                .options(selectinload(SolicitacaoModelo.arquivos))
            )
            linhas = list((await sessao.scalars(consulta)).all())
            resumo = [
                (s.chave_idempotencia or "", s.protocolo, s.situacao.value, len(s.arquivos))
                for s in linhas
            ]
            andando = [s for s in linhas if s.situacao not in PARADAS]
        if not andando or time.monotonic() - inicio > limite_s:
            return sorted(resumo, key=lambda r: r[1])
        print(f"  {len(linhas) - len(andando)} de {len(linhas)} prontos...", flush=True)
        await asyncio.sleep(10)


async def _por_chave(sessao: AsyncSession, chave: str) -> SolicitacaoModelo | None:
    protocolo = await sessao.scalar(
        select(SolicitacaoModelo.protocolo).where(SolicitacaoModelo.chave_idempotencia == chave)
    )
    return await solicitacoes.buscar(sessao, protocolo) if protocolo else None


async def _usuario(sessao: AsyncSession, login: str) -> UsuarioModelo:
    usuario = await sessao.scalar(select(UsuarioModelo).where(UsuarioModelo.login == login))
    if usuario is None:
        sys.exit(f"falta o usuário {login}: rode antes python -m plataforma.usuarios_demo")
    return usuario


async def decidir(fila: Fila, roteiros: Mapping[str, Roteiro] = ROTEIROS) -> list[str]:
    """Aplica o roteiro a quem espera a primeira decisão humana; devolve as chaves decididas."""
    decididas = []
    for chave, r in roteiros.items():
        async with fabrica_sessoes()() as sessao:
            s = await _por_chave(sessao, chave)
            if (
                s is None
                or s.situacao is not SituacaoSolicitacao.AGUARDANDO_REVISAO
                or any(h.ator_tipo is TipoAtor.HUMANO for h in s.historico)
            ):
                continue
            dicionario = await revisao.ultimo_dicionario(sessao, s)
            assert dicionario is not None, "aguardando revisão sem dicionário"
            minuta = (dicionario.minuta_resposta or "").strip()
            if r.decisao == "aprovar" and not minuta:
                # A barreira tirou a minuta, ou o acervo não deu base: fica para o analista.
                continue
            analista = await _usuario(sessao, Perfil.ANALISTA_BENEFICIOS)
            versao = dicionario.versao
            match r.decisao:
                case "aprovar":
                    if r.acrescimo:
                        texto = f"{minuta}\n\n{r.acrescimo}"
                        editado = await revisao.editar_minuta(
                            sessao, s, analista, versao=versao, texto=texto
                        )
                        versao = editado.versao
                        # Quem acrescentou o parágrafo é autor: outra pessoa aprova.
                        analista = await _usuario(
                            sessao, login_do_segundo(Perfil.ANALISTA_BENEFICIOS)
                        )
                    await revisao.revisar(sessao, s, analista, "aprovada", None, versao=versao)
                    await fila.entregar(s.protocolo, solicitacoes.rodada(s))
                case "corrigir":
                    await revisao.revisar(
                        sessao, s, analista, "em_correcao", r.justificativa, versao=versao
                    )
                    await fila.processar(s.protocolo, solicitacoes.rodada(s))
                case "reprovar":
                    await revisao.revisar(
                        sessao, s, analista, "reprovada", r.justificativa, versao=versao
                    )
                case "pedir" | "complementar":
                    pedidas = [p.descricao for p in dicionario.pendencias] or [
                        "Documentos do checklist do serviço"
                    ]
                    await revisao.revisar(
                        sessao,
                        s,
                        await _usuario(sessao, Perfil.ATENDENTE),
                        "aguardando_complementacao",
                        r.justificativa,
                        versao=versao,
                        pendencias=pedidas,
                    )
                    if r.decisao == "complementar":
                        await solicitacoes.complementar(
                            sessao, s, texto=r.resposta or "", pendencias=pedidas
                        )
                        await fila.processar(s.protocolo, solicitacoes.rodada(s))
        decididas.append(chave)
    return decididas


async def avaliar(roteiros: Mapping[str, Roteiro] = ROTEIROS) -> None:
    for chave, r in roteiros.items():
        if r.nota is None:
            continue
        async with fabrica_sessoes()() as sessao:
            s = await _por_chave(sessao, chave)
            if s is None or s.situacao is not SituacaoSolicitacao.RESPONDIDA:
                continue
            # Recusada quando já foi avaliado numa rodada anterior.
            with contextlib.suppress(avaliacoes.AvaliacaoRecusada):
                await avaliacoes.avaliar(sessao, s, r.nota, r.comentario)


async def semear(quantos: int, amostra: int | None, limite_s: int) -> list[str]:
    cfg = configuracao()
    if cfg.openai_api_key is None:
        sys.exit("sem OPENAI_API_KEY: o worker não chamaria o agente e a fila não andaria")
    with tempfile.TemporaryDirectory() as pasta:
        pedidos = montar(Path(pasta), quantos)[:amostra]
    chaves = [p.chave for p in pedidos]
    roteiros = {c: r for c, r in ROTEIROS.items() if c in chaves}
    redis = await create_pool(RedisSettings.from_dsn(cfg.redis_url))
    try:
        fila = FilaArq(redis)
        armazenamento = dos_anexos()
        abertos = await abrir(pedidos, fila, armazenamento)
        print(f"{len(abertos)} pedido(s) aberto(s) agora; esperando o worker", flush=True)
        await _esperar(chaves, limite_s)
        decididas = await decidir(fila, roteiros)
        print(f"{len(decididas)} decisão(ões) da equipe agora; esperando o worker", flush=True)
        await _esperar(chaves, limite_s)
        await avaliar(roteiros)
    finally:
        await redis.aclose()
    resumo = await _esperar(chaves, 0)
    return [f"{c}: {p}  {s}  ({n} anexo(s))" for c, p, s, n in resumo]


def main() -> None:
    raiz = argparse.ArgumentParser(prog="python -m plataforma.fila_demo", description=__doc__)
    raiz.add_argument("--quantos", type=int, default=30, help="casos com formulário")
    # As chaves não mudam com a amostra: rodar depois sem ela só abre o que falta.
    raiz.add_argument("--amostra", type=int, help="só os N primeiros da fila, para ensaiar")
    args = raiz.parse_args()
    for linha in asyncio.run(semear(args.quantos, args.amostra, limite_s=45 * 60)):
        print(linha)


if __name__ == "__main__":
    main()

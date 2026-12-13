"""Fila de pedidos para a demonstração, processada pelo agente de verdade.

`docker compose exec api python -m plataforma.fila_demo`, com o worker no ar e a chave da OpenAI,
depois do `semear` (os casos são de segurados da massa). Custa chamadas pagas: o agente em cada
pedido, a voz e a transcrição do pedido em áudio.

O caminho é o da API: os anexos passam pela mesma validação, o pedido entra na fila e o worker o
processa (OCR, agente, barreira). Nada é aprovado aqui: tudo para em aguardando revisão, ou em
erro, e quem aprova é a pessoa no painel. Rodar de novo não duplica; a chave de idempotência marca
cada pedido.
"""

import argparse
import asyncio
import io
import sys
import tempfile
import time
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from arq import create_pool
from arq.connections import RedisSettings
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from plataforma.api.fila import Fila, FilaArq
from plataforma.aplicacao import anexos, solicitacoes
from plataforma.armazenamento import Armazenamento, ArmazenamentoLocal
from plataforma.config import configuracao
from plataforma.contratos.enums import Canal, CodigoServico, SituacaoSolicitacao
from plataforma.geradores.casos import gerar_casos
from plataforma.geradores.folha import DPI
from plataforma.geradores.parametros import parametros
from plataforma.ingestao.audio import sintetizar_fala
from plataforma.persistencia.modelos import SeguradoModelo, SolicitacaoModelo
from plataforma.persistencia.sessao import fabrica_sessoes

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
_VOZ_DO_RECADO = (
    "Fale como uma pessoa comum deixando um recado de voz pelo celular: natural, sem formalidade."
)

# Onde a varredura do worker não mexe; nas outras, o pedido ainda está andando.
PARADAS = {
    SituacaoSolicitacao.AGUARDANDO_REVISAO,
    SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO,
    SituacaoSolicitacao.RESPONDIDA,
    SituacaoSolicitacao.ERRO_PROCESSAMENTO,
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
    """Os casos com formulário do gerador e as perguntas sem anexo, intercalados como numa fila."""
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
    return sorted(com_anexo + sem_anexo, key=lambda p: posicao[id(p)])


async def _falar(texto: str) -> tuple[str, bytes]:
    return "recado.mp3", await sintetizar_fala(texto, voz="nova", instrucoes=_VOZ_DO_RECADO)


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
                    sys.exit(f"falta o segurado {pedido.matricula}: rode antes o semear")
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


async def semear(quantos: int, amostra: int | None, limite_s: int) -> list[str]:
    cfg = configuracao()
    if cfg.openai_api_key is None:
        sys.exit("sem OPENAI_API_KEY: o worker não chamaria o agente e a fila não andaria")
    with tempfile.TemporaryDirectory() as pasta:
        pedidos = montar(Path(pasta), quantos)[:amostra]
        redis = await create_pool(RedisSettings.from_dsn(cfg.redis_url))
        try:
            armazenamento = ArmazenamentoLocal(cfg.arquivos_dir / "anexos")
            abertos = await abrir(pedidos, FilaArq(redis), armazenamento)
        finally:
            await redis.aclose()
    print(f"{len(abertos)} pedido(s) aberto(s) agora; esperando o worker", flush=True)
    resumo = await _esperar([p.chave for p in pedidos], limite_s)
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

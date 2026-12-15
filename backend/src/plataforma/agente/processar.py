"""Uma passada do agente: contexto → ingestão de anexos → proposta → barreira → dicionário.
O modelo propõe; quem grava e transiciona é o código."""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable, Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.acervo.manifesto import carregar_manifesto
from plataforma.agente.contratos import (
    AnexoExtraidoEntrada,
    ComplementacaoEnviada,
    CorrecaoPedida,
    Entrada,
    Metricas,
    Proponente,
    Proposicao,
    Proposta,
    ServicoListado,
)
from plataforma.agente.ferramentas import (
    consultar_servico,
    trecho_citado,
    verificar_documentacao,
)
from plataforma.agente.precos import custo_usd
from plataforma.aplicacao import extracoes, revisao
from plataforma.aplicacao.catalogo import carregar_catalogo
from plataforma.armazenamento import Armazenamento, dos_anexos
from plataforma.auditoria.registro import (
    auditar,
    chamadas_ao_vivo,
    registrar_chamadas,
    registrar_passo,
)
from plataforma.config import configuracao
from plataforma.contratos.dicionario import (
    CampoExtraido,
    DicionarioResposta,
    FonteCitada,
    Origem,
    Pendencia,
    ResultadoProposto,
    Verificacao,
)
from plataforma.contratos.enums import SituacaoSolicitacao, TipoAtor
from plataforma.ingestao.audio import TranscritorAudio
from plataforma.ingestao.contratos import ResultadoExtracao
from plataforma.ingestao.extrator import detectar_formato, extrair_anexo
from plataforma.ingestao.ocr import MotorOCR
from plataforma.nucleo import barreira
from plataforma.nucleo.minimizacao import mascarar
from plataforma.persistencia.modelos import ArquivoModelo, SolicitacaoModelo

log = logging.getLogger(__name__)

PROBLEMA_MAX = 300


def _resumo_da_proposta(p: Proposta, rodadas: int) -> dict[str, object]:
    """O que a ficha conta da proposta: contagens e o serviço, nenhum texto do modelo."""
    return {
        "categoria": p.categoria.value,
        "tipo_pedido": p.tipo_pedido,
        "minuta": p.minuta is not None,
        "fontes": len(p.fontes),
        "pendencias": len(p.pendencias),
        "campos": len(p.campos),
        "rodadas": rodadas,
    }


def _normalizar(texto: str) -> str:
    return " ".join(texto.lower().split())


def escrito_pelo_solicitante(
    solicitacao: SolicitacaoModelo,
    extraidos: Sequence[ResultadoExtracao] = (),
) -> str:
    """Tudo o que veio do solicitante: o pedido, complementações e conteúdo extraído dos anexos,
    sempre mascarados como o modelo os recebe. Base aceita pela barreira além das ferramentas."""
    partes = [solicitacao.protocolo, mascarar(solicitacao.texto_original)] + [
        mascarar(c.texto) for c in solicitacao.complementacoes
    ]
    for resultado in extraidos:
        if resultado.sucesso:
            texto_anexo = resultado.para_contexto_agente(mascarar)
            if texto_anexo:
                partes.append(texto_anexo)
    return "\n".join(partes)


def _origem_do_campo(
    trecho: str,
    solicitacao: SolicitacaoModelo,
    extraidos: Sequence[ResultadoExtracao],
) -> Origem | None:
    """Identifica se um campo extraído veio do texto digitado ou de um anexo (com página/linha).
    None quando o trecho não está em lugar nenhum: a barreira já o aponta, e o campo não entra."""
    alvo = _normalizar(trecho)
    texto_digitado = _normalizar(
        "\n".join(
            [mascarar(solicitacao.texto_original)]
            + [mascarar(c.texto) for c in solicitacao.complementacoes]
        )
    )
    if alvo and alvo in texto_digitado:
        return Origem(tipo="texto_solicitacao", trecho=trecho)

    for resultado in extraidos:
        if not resultado.sucesso:
            continue
        for trecho_extraido in resultado.trechos:
            if alvo and alvo in _normalizar(mascarar(trecho_extraido.texto)):
                return Origem(
                    tipo="anexo",
                    arquivo_sha256=resultado.arquivo_sha256,
                    pagina=trecho_extraido.pagina,
                    linha=trecho_extraido.linha,
                    trecho=trecho,
                )
        if alvo and alvo in _normalizar(resultado.para_contexto_agente(mascarar)):
            return Origem(
                tipo="anexo",
                arquivo_sha256=resultado.arquivo_sha256,
                trecho=trecho,
            )

    return None


def montar_entrada(
    solicitacao: SolicitacaoModelo,
    anterior: DicionarioResposta | None = None,
    extraidos: Sequence[ResultadoExtracao] = (),
) -> Entrada:
    """`anterior` é o último dicionário: se o revisor o devolveu para correção, o agente recebe
    a minuta e o pedido dele, para não refazer a mesma."""
    ficha = consultar_servico(solicitacao.servico_codigo)
    devolvida = anterior.revisao if anterior else None
    correcao = (
        CorrecaoPedida(
            minuta_anterior=anterior.minuta_resposta,
            pedido_do_revisor=devolvida.justificativa or "",
        )
        if anterior and devolvida and devolvida.decisao == "em_correcao"
        else None
    )
    complementacao_por_sha = {a.sha256: a.complementacao_id for a in solicitacao.arquivos}
    anexos_entrada = [
        AnexoExtraidoEntrada(
            arquivo_sha256=r.arquivo_sha256,
            # O nome, o erro e as inconsistências também saem do cidadão ("RG_<cpf>.pdf").
            nome_original=mascarar(r.nome_original),
            tipo_mime=r.tipo_mime,
            complementacao_id=complementacao_por_sha.get(r.arquivo_sha256),
            sucesso=r.sucesso,
            metodo=r.metodo,
            conteudo_mascarado=r.para_contexto_agente(mascarar) if r.sucesso else "",
            erro=mascarar(r.erro) if r.erro else None,
            inconsistencias=[mascarar(i) for i in r.inconsistencias],
        )
        for r in extraidos
    ]
    return Entrada(
        protocolo=solicitacao.protocolo,
        servico_escolhido=solicitacao.servico_codigo,
        canal=solicitacao.canal,
        texto_do_solicitante=mascarar(solicitacao.texto_original),
        complementacoes=[
            ComplementacaoEnviada(
                pendencias_pedidas=c.pendencias,
                texto=mascarar(c.texto),
                arquivos_enviados=len(c.arquivos),
            )
            for c in solicitacao.complementacoes
        ],
        anexos_extraidos=anexos_entrada,
        correcao=correcao,
        ficha_do_servico=ficha.texto if ficha else None,
        servicos=[
            ServicoListado(codigo=s.codigo, nome=s.nome) for s in carregar_catalogo().servicos
        ],
    )


async def extrair_anexos_da_solicitacao(
    sessao: AsyncSession,
    solicitacao: SolicitacaoModelo,
    *,
    armazenamento: Armazenamento | None = None,
    motor_ocr: MotorOCR | None = None,
    transcritor: TranscritorAudio | None = None,
) -> list[ResultadoExtracao]:
    """Lê os arquivos originais do armazenamento e executa a ingestão multiformato de cada um."""
    if not solicitacao.arquivos:
        return []
    destino = armazenamento or dos_anexos()
    # O worker resolve o OCR e a transcrição uma vez, ao subir; None aqui é "não há".
    ocr_ativo, stt_ativo = motor_ocr, transcritor
    leitor = (
        f"ocr={ocr_ativo.provedor if ocr_ativo else 'nenhum'};stt={'sim' if stt_ativo else 'nao'}"
    )

    prazo = time.monotonic() + configuracao().prazo_ingestao_s
    resultados: list[ResultadoExtracao] = []
    for arquivo in solicitacao.arquivos:
        lida = await extracoes.guardada(sessao, arquivo.sha256, leitor)
        if lida is not None:
            # O nome é de quem anexou desta vez; o conteúdo é o mesmo.
            resultados.append(
                lida.model_copy(
                    update={"nome_original": arquivo.nome_original, "tipo_mime": arquivo.tipo_mime}
                )
            )
            continue
        existe = await asyncio.to_thread(destino.existe, arquivo.sha256)
        if not existe:
            resultados.append(
                ResultadoExtracao(
                    arquivo_sha256=arquivo.sha256,
                    nome_original=arquivo.nome_original,
                    tipo_mime=arquivo.tipo_mime,
                    formato=detectar_formato(arquivo.nome_original, arquivo.tipo_mime),
                    sucesso=False,
                    metodo="armazenamento",
                    erro="arquivo original não localizado no armazenamento",
                )
            )
            continue
        conteudo = await asyncio.to_thread(destino.ler, arquivo.sha256)
        try:
            resultado = await asyncio.wait_for(
                extrair_anexo(
                    conteudo,
                    nome_original=arquivo.nome_original,
                    tipo_mime=arquivo.tipo_mime,
                    sha256=arquivo.sha256,
                    motor_ocr=ocr_ativo,
                    transcritor=stt_ativo,
                ),
                timeout=max(prazo - time.monotonic(), 0),
            )
        except TimeoutError:
            resultados.append(
                ResultadoExtracao(
                    arquivo_sha256=arquivo.sha256,
                    nome_original=arquivo.nome_original,
                    tipo_mime=arquivo.tipo_mime,
                    formato=detectar_formato(arquivo.nome_original, arquivo.tipo_mime),
                    sucesso=False,
                    metodo="prazo",
                    erro="a leitura não coube no tempo do processamento; confira o original",
                )
            )
            continue
        await extracoes.guardar(sessao, resultado, leitor)
        resultados.append(resultado)
    return resultados


def _evidencias(solicitacao: SolicitacaoModelo, proposicao: Proposicao) -> list[barreira.Evidencia]:
    ficha = consultar_servico(solicitacao.servico_codigo)
    return ([ficha.evidencia()] if ficha else []) + proposicao.evidencias


def problemas_da_proposta(
    solicitacao: SolicitacaoModelo,
    proposicao: Proposicao,
    extraidos: Sequence[ResultadoExtracao] = (),
) -> list[str]:
    """O que impede a minuta de seguir: a barreira e as fontes fora do manifesto."""
    p = proposicao.proposta
    manifesto = carregar_manifesto()
    problemas = barreira.verificar(
        p.minuta,
        solicitacao=escrito_pelo_solicitante(solicitacao, extraidos),
        evidencias=_evidencias(solicitacao, proposicao),
        citacoes=[barreira.Citacao(f.documento_id, trecho_citado(f.trecho)) for f in p.fontes],
        campos=[barreira.CampoLido(c.nome, c.trecho) for c in p.campos],
    )
    return problemas + [
        f"{f.documento_id}: não está no manifesto do acervo"
        for f in p.fontes
        if manifesto.por_id(f.documento_id) is None
    ]


async def propor(
    solicitacao: SolicitacaoModelo,
    entrada: Entrada,
    proponente: Proponente,
    extraidos: Sequence[ResultadoExtracao] = (),
    ao_barrar: Callable[[list[str]], Awaitable[None]] | None = None,
) -> tuple[Proposicao, list[Metricas]]:
    """Uma citação mal copiada derrubaria a minuta inteira: o modelo tem uma chance de corrigir,
    com o que a barreira achou, e a correção passa pela mesma barreira. Abstenção não se repete.
    `ao_barrar` fica sabendo dos problemas que pediram a segunda chance."""
    proposicao = await proponente(entrada)
    metricas = [proposicao.metricas] if proposicao.metricas else []
    problemas = problemas_da_proposta(solicitacao, proposicao, extraidos)
    if problemas and proposicao.proposta.minuta is not None:
        if ao_barrar is not None:
            await ao_barrar(problemas)
        primeira = proposicao
        proposicao = await proponente(entrada.model_copy(update={"revisar": problemas}))
        metricas += [proposicao.metricas] if proposicao.metricas else []
        # As chamadas da primeira rodada também aconteceram: a auditoria conta as duas.
        proposicao.chamadas[:0] = primeira.chamadas
    return proposicao, metricas


def montar_dicionario(
    solicitacao: SolicitacaoModelo,
    proposicao: Proposicao,
    anexos: int,
    extraidos: Sequence[ResultadoExtracao] = (),
) -> DicionarioResposta:
    """Monta o dicionário de resposta (Final §9). A minuta só entra se a barreira passa."""
    p = proposicao.proposta
    evidencias = _evidencias(solicitacao, proposicao)
    manifesto = carregar_manifesto()
    problemas = problemas_da_proposta(solicitacao, proposicao, extraidos)
    fontes = []
    for f in p.fontes:
        documento = manifesto.por_id(f.documento_id)
        if documento is None:
            continue
        citacao = barreira.Citacao(f.documento_id, trecho_citado(f.trecho))
        lida = barreira.origem(citacao, evidencias)
        fontes.append(
            FonteCitada(
                documento_id=documento.identificador,
                titulo=documento.titulo,
                versao=documento.versao,
                pagina=lida.pagina if lida else None,
                secao=lida.secao if lida and lida.pagina is None else None,
                trecho=trecho_citado(f.trecho),
            )
        )

    verificacoes = verificar_documentacao(solicitacao.servico_codigo, anexos, extraidos)
    if p.categoria != solicitacao.servico_codigo:
        verificacoes.append(
            Verificacao(
                regra="Serviço escolhido pelo solicitante",
                resultado="inconclusivo",
                detalhe=f"escolheu {solicitacao.servico_codigo}; o texto parece {p.categoria}",
            )
        )
    if p.minuta is None:
        verificacoes.append(
            Verificacao(regra="Base para responder", resultado="falhou", detalhe=p.conclusao)
        )
    verificacoes.append(
        Verificacao(
            regra=barreira.REGRA,
            resultado="falhou" if problemas else "ok",
            detalhe="; ".join(problemas),
        )
    )

    return DicionarioResposta(
        protocolo=solicitacao.protocolo,
        categoria=p.categoria,
        dados_extraidos={
            c.nome: CampoExtraido(valor=c.valor, origem=origem)
            for c in p.campos
            if (origem := _origem_do_campo(c.trecho, solicitacao, extraidos)) is not None
        },
        verificacoes=verificacoes,
        fontes=fontes,
        pendencias=[Pendencia(descricao=d) for d in p.pendencias],
        resultado_proposto=ResultadoProposto(conclusao=p.conclusao, fundamentos=p.fundamentos),
        minuta_resposta=None if problemas else p.minuta,
        situacao=SituacaoSolicitacao.AGUARDANDO_REVISAO,
    )


async def processar(
    sessao: AsyncSession,
    solicitacao: SolicitacaoModelo,
    proponente: Proponente,
    tentativa: int = 1,
    *,
    armazenamento: Armazenamento | None = None,
    motor_ocr: MotorOCR | None = None,
    transcritor: TranscritorAudio | None = None,
) -> DicionarioResposta:
    extraidos: list[ResultadoExtracao] = []
    if solicitacao.arquivos:
        async with auditar(
            "ingestao.extrair",
            ator=TipoAtor.SISTEMA,
            protocolo=solicitacao.protocolo,
            tentativa=tentativa,
        ) as execucao_ingestao:
            execucao_ingestao.ferramenta = "extrair_anexo"
            execucao_ingestao.entrada = {
                "arquivos": [
                    {"sha256": a.sha256, "nome": a.nome_original, "mime": a.tipo_mime}
                    for a in solicitacao.arquivos
                ]
            }
            extraidos = await extrair_anexos_da_solicitacao(
                sessao,
                solicitacao,
                armazenamento=armazenamento,
                motor_ocr=motor_ocr,
                transcritor=transcritor,
            )
            execucao_ingestao.saida = {
                "resultados": [
                    {
                        "sha256": r.arquivo_sha256,
                        "formato": r.formato,
                        "metodo": r.metodo,
                        "sucesso": r.sucesso,
                        "erro": r.erro,
                        "trechos": len(r.trechos),
                        "tabelas": len(r.tabelas),
                    }
                    for r in extraidos
                ]
            }
            execucao_ingestao.resumo = {
                "anexos": [
                    {
                        "formato": r.formato,
                        "metodo": r.metodo,
                        "sucesso": r.sucesso,
                        "trechos": len(r.trechos),
                        "tabelas": len(r.tabelas),
                    }
                    for r in extraidos
                ]
            }

    entrada = montar_entrada(
        solicitacao,
        await revisao.ultimo_dicionario(sessao, solicitacao),
        extraidos,
    )
    async with auditar(
        "agente.propor", ator=TipoAtor.AGENTE, protocolo=solicitacao.protocolo, tentativa=tentativa
    ) as execucao:
        execucao.entrada = entrada.model_dump(mode="json")

        barradas: list[list[str]] = []

        async def barrada(problemas: list[str]) -> None:
            barradas.append(problemas)
            await registrar_passo(
                "agente.barreira",
                protocolo=solicitacao.protocolo,
                tentativa=tentativa,
                ferramenta="barreira",
                resumo={"problemas": [mascarar(p)[:PROBLEMA_MAX] for p in problemas[:5]]},
            )

        async with chamadas_ao_vivo(
            protocolo=solicitacao.protocolo, tentativa=tentativa
        ) as gravadas:
            proposicao, metricas = await propor(
                solicitacao, entrada, proponente, extraidos, ao_barrar=barrada
            )
        execucao.saida = proposicao.proposta.model_dump(mode="json")
        execucao.resumo = _resumo_da_proposta(proposicao.proposta, 1 + len(barradas))
        execucao.fontes = sorted({f.documento_id for f in proposicao.proposta.fontes})
        if metricas:
            execucao.modelo, execucao.versao_prompt = (
                metricas[-1].modelo,
                metricas[-1].versao_prompt,
            )
            execucao.tokens_entrada = sum(m.tokens_entrada for m in metricas)
            execucao.tokens_saida = sum(m.tokens_saida for m in metricas)
            execucao.custo_usd = custo_usd(metricas)
    await registrar_chamadas(
        gravadas.faltam(proposicao.chamadas), protocolo=solicitacao.protocolo, tentativa=tentativa
    )
    anexos = await sessao.scalar(
        select(func.count()).where(ArquivoModelo.solicitacao_id == solicitacao.id)
    )
    async with auditar(
        "agente.verificar", protocolo=solicitacao.protocolo, tentativa=tentativa
    ) as verificacao:
        verificacao.ferramenta = "verificar_documentacao, barreira"
        dicionario = montar_dicionario(solicitacao, proposicao, anexos or 0, extraidos)
        verificacao.saida = [v.model_dump(mode="json") for v in dicionario.verificacoes]
        verificacao.resumo = {
            "verificacoes": [
                {"regra": v.regra, "resultado": v.resultado} for v in dicionario.verificacoes
            ],
            "minuta": dicionario.minuta_resposta is not None,
        }
    log.info("agente %s em %d tentativa(s): %s", solicitacao.protocolo, len(metricas), metricas)
    async with auditar(
        "agente.encaminhar", protocolo=solicitacao.protocolo, tentativa=tentativa
    ) as encaminhamento:
        encaminhamento.ferramenta = "revisao.propor_minuta"
        encaminhamento.entrada = dicionario.model_dump(mode="json")
        encaminhamento.resumo = {"para": SituacaoSolicitacao.AGUARDANDO_REVISAO.value}
        return await revisao.propor_minuta(sessao, solicitacao, dicionario)

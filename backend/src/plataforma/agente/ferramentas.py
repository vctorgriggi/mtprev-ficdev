"""Ferramentas determinísticas do agente: contrato de entrada e saída, sem modelo."""

from collections.abc import Sequence

from pydantic import BaseModel

from plataforma.acervo.indice import TrechoEncontrado
from plataforma.aplicacao.catalogo import carregar_catalogo
from plataforma.contratos.dicionario import Verificacao
from plataforma.contratos.enums import CodigoServico
from plataforma.contratos.servico import ServicoCatalogo
from plataforma.ingestao.contratos import ResultadoExtracao
from plataforma.nucleo.barreira import Evidencia


class FichaServico(BaseModel):
    codigo: CodigoServico
    nome: str
    documentos: list[str]
    texto: str

    def evidencia(self) -> Evidencia:
        # A ficha junta linhas de vários documentos: a fonte citada diz que a linha é da ficha,
        # não necessariamente literal no documento que o modelo escolheu.
        return Evidencia(
            texto=self.texto,
            documentos=frozenset(self.documentos),
            secao=f"Ficha do serviço {self.codigo.value}, no catálogo",
        )


def _lista(titulo: str, itens: list[str]) -> list[str]:
    return [f"{titulo}:", *(f"- {i}" for i in itens)] if itens else []


def _texto(s: ServicoCatalogo) -> str:
    linhas = [f"Serviço: {s.nome} ({s.codigo})"]
    if s.quem_pode:
        linhas.append(f"Quem pode pedir: {s.quem_pode}")
    linhas += _lista("Documentos", s.documentos)
    linhas += _lista("Como pedir", s.como_pedir)
    linhas.append(f"Prazo: {s.prazo}" if s.prazo else "Prazo: não informado pela fonte")
    linhas += _lista("Prazo de cada caso", s.prazo_por_caso)
    linhas += _lista("Canais", s.canais)
    linhas += _lista("Lacunas da fonte", s.lacunas)
    linhas += _lista("Divergências entre fontes oficiais, sem resolução", s.divergencias)
    if s.documentos_acervo:
        linhas.append(f"Documentos do acervo: {', '.join(s.documentos_acervo)}")
    return "\n".join(linhas)


def trecho_citado(texto: str) -> str:
    # O modelo copia a linha de lista da ficha com o hífen, que não é do documento.
    return texto.strip().removeprefix("- ").strip()


def consultar_servico(codigo: CodigoServico) -> FichaServico | None:
    """A ficha do serviço no catálogo do domínio, com os documentos do acervo de onde ela vem."""
    servico = carregar_catalogo().por_codigo(codigo)
    if servico is None:
        return None
    return FichaServico(
        codigo=servico.codigo,
        nome=servico.nome,
        documentos=servico.documentos_acervo,
        texto=_texto(servico),
    )


def verificar_documentacao(
    codigo: CodigoServico,
    anexos: int,
    extraidos: Sequence[ResultadoExtracao] = (),
) -> list[Verificacao]:
    """O checklist do serviço contra os anexos recebidos e o resultado da ingestão."""
    servico = carregar_catalogo().por_codigo(codigo)
    verificacoes: list[Verificacao] = []
    if servico is not None and servico.documentos:
        if anexos == 0:
            verificacoes.append(
                Verificacao(
                    regra="Documentos do checklist do serviço",
                    resultado="inconclusivo",
                    detalhe=f"pedido sem anexos; o checklist tem {len(servico.documentos)} itens",
                )
            )
        else:
            lidos = sum(1 for r in extraidos if r.sucesso)
            qtd = "1 anexo recebido" if anexos == 1 else f"{anexos} anexos recebidos"
            if extraidos:
                verificacoes.append(
                    Verificacao(
                        regra="Documentos do checklist do serviço",
                        resultado="inconclusivo",
                        detalhe=(
                            f"{qtd} ({lidos}/{len(extraidos)} lido(s) pela ingestão); "
                            "autenticidade e conferência final com o servidor"
                        ),
                    )
                )
            else:
                verificacoes.append(
                    Verificacao(
                        regra="Documentos do checklist do serviço",
                        resultado="inconclusivo",
                        detalhe=f"{qtd}; a conferência item a item vem com a extração",
                    )
                )

    if extraidos:
        falhas = [f"{r.nome_original}: {r.erro}" for r in extraidos if not r.sucesso]
        inconsistencias = [
            f"{r.nome_original} ({inc})"
            for r in extraidos
            if r.sucesso
            for inc in r.inconsistencias
        ]
        if falhas:
            # As inconsistências dos anexos lidos vão junto: a falha de um não as esconde.
            verificacoes.append(
                Verificacao(
                    regra="Leitura dos anexos (ingestão)",
                    resultado="falhou",
                    detalhe="; ".join(falhas + inconsistencias),
                )
            )
        elif inconsistencias:
            verificacoes.append(
                Verificacao(
                    regra="Leitura dos anexos (ingestão)",
                    resultado="inconclusivo",
                    detalhe="; ".join(inconsistencias),
                )
            )
        else:
            verificacoes.append(
                Verificacao(
                    regra="Leitura dos anexos (ingestão)",
                    resultado="ok",
                    detalhe=f"{len(extraidos)} anexo(s) extraído(s) com rastreabilidade",
                )
            )
    return verificacoes


def resultado_da_busca(achados: list[TrechoEncontrado]) -> tuple[str, list[Evidencia]]:
    """O texto que o modelo lê e a evidência de cada trecho, presa ao documento de onde veio."""
    if not achados:
        return "Nenhum trecho do acervo encontrado para esta pergunta.", []
    blocos = []
    for a in achados:
        versao = f", versão: {a.versao}" if a.versao else ""
        blocos.append(f"[{a.documento_id}, {a.lugar} — {a.titulo}{versao}]\n{a.texto}")
    evidencias = [
        Evidencia(
            texto=a.texto, documentos=frozenset({a.documento_id}), pagina=a.pagina, secao=a.secao
        )
        for a in achados
    ]
    return "\n\n".join(blocos), evidencias

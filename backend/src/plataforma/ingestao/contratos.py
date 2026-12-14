"""Contratos Pydantic da camada de ingestão multiformato (RF02, RF03, RF11).

Cada dado extraído preserva a rastreabilidade de origem (arquivo, página, linha ou seção)
para alimentar o agente e o dicionário de resposta sem inventar valores ausentes.
"""

from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

LIMITE_CONTEXTO_ANEXO = 8000


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CaixaPalavra(_Base):
    """Coordenada de palavra em página PDF (extraída via pdfplumber)."""

    texto: str
    x0: float
    y0: float
    x1: float
    y1: float
    pagina: int = Field(ge=1)


class TabelaExtraida(_Base):
    """Tabela estruturada obtida de PDF, DOCX, CSV ou XLSX."""

    indice: int = Field(ge=1)
    pagina: int | None = Field(default=None, ge=1)
    aba: str | None = None
    linha_inicial: int | None = Field(default=None, ge=1)
    cabecalhos: list[str] = Field(default_factory=list)
    linhas: list[list[str]] = Field(default_factory=list)

    def em_markdown(self, limite_linhas: int = 50) -> str:
        """Representação compacta em tabela Markdown para leitura pelo agente."""
        if not self.cabecalhos and not self.linhas:
            return ""
        colunas = self.cabecalhos or [f"Coluna {i + 1}" for i in range(len(self.linhas[0]))]
        cabecalho = "| " + " | ".join(c.replace("|", "\\|") for c in colunas) + " |"
        separador = "| " + " | ".join("---" for _ in colunas) + " |"
        corpo = []
        for linha in self.linhas[:limite_linhas]:
            celulas = list(linha) + [""] * max(0, len(colunas) - len(linha))
            corpo.append(
                "| " + " | ".join(c.replace("|", "\\|") for c in celulas[: len(colunas)]) + " |"
            )
        if len(self.linhas) > limite_linhas:
            corpo.append(f"... (+{len(self.linhas) - limite_linhas} linha(s) omitida(s))")
        return "\n".join([cabecalho, separador, *corpo])


class TrechoExtraido(_Base):
    """Unidade de texto extraído com rastreabilidade explícita de origem."""

    texto: str
    pagina: int | None = Field(default=None, ge=1)
    linha: int | None = Field(default=None, ge=1)
    secao: str | None = None
    confianca: float | None = Field(default=None, ge=0.0, le=1.0)
    metodo: str | None = None

    def rotulo_origem(self) -> str:
        partes: list[str] = []
        if self.pagina is not None:
            partes.append(f"p. {self.pagina}")
        if self.secao:
            partes.append(self.secao)
        if self.linha is not None:
            partes.append(f"linha {self.linha}")
        return ", ".join(partes) if partes else "documento"


class ResultadoOCR(_Base):
    """Saída padronizada de qualquer motor de OCR (local ou em nuvem)."""

    texto: str
    provedor: str
    confianca: float | None = Field(default=None, ge=0.0, le=1.0)
    tabelas_html: list[str] = Field(default_factory=list)
    detalhes: dict[str, Any] = Field(default_factory=dict)


class SegmentoAudio(_Base):
    """Trecho de áudio transcrito (com timestamps e/ou falante quando disponível)."""

    texto: str
    inicio_s: float | None = Field(default=None, ge=0.0)
    fim_s: float | None = Field(default=None, ge=0.0)
    falante: str | None = None


class ResultadoTranscricao(_Base):
    """Saída padronizada do pipeline de transcrição de áudio (STT)."""

    texto: str
    modelo: str
    formato_saida: str = "text"
    legendas: str | None = None
    segmentos: list[SegmentoAudio] = Field(default_factory=list)
    duracao_s: float | None = Field(default=None, ge=0.0)


class MetadadosAudio(_Base):
    """Informações técnicas de mídia obtidas via ffprobe."""

    duracao_s: float | None = Field(default=None, ge=0.0)
    codec: str | None = None
    taxa_amostragem_hz: int | None = Field(default=None, ge=1)
    canais: int | None = Field(default=None, ge=1)
    formato: str | None = None


class ResultadoExtracao(_Base):
    """Resultado consolidado da ingestão de um anexo (RF02 e RF03)."""

    arquivo_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    nome_original: str
    tipo_mime: str
    formato: str
    sucesso: bool
    # Lida em parte por uma falha que pode passar (OCR em nuvem fora do ar): não vai ao cache.
    parcial: bool = False
    metodo: str
    erro: str | None = None
    texto_completo: str = ""
    trechos: list[TrechoExtraido] = Field(default_factory=list)
    tabelas: list[TabelaExtraida] = Field(default_factory=list)
    palavras: list[CaixaPalavra] = Field(default_factory=list)
    metadados: dict[str, Any] = Field(default_factory=dict)
    inconsistencias: list[str] = Field(default_factory=list)
    avisos: list[str] = Field(default_factory=list)

    def para_contexto_agente(
        self,
        mascarar_texto: Callable[[str], str],
        *,
        limite_caracteres: int = LIMITE_CONTEXTO_ANEXO,
    ) -> str:
        """Formata o conteúdo extraído com marcas de origem e dados pessoais mascarados."""
        if not self.sucesso:
            return f"[Leitura indisponível: {self.erro or 'erro desconhecido'}]"
        blocos: list[str] = []
        for trecho in self.trechos:
            texto = trecho.texto.strip()
            if not texto:
                continue
            blocos.append(f"[{trecho.rotulo_origem()}]\n{mascarar_texto(texto)}")
        if not blocos and self.texto_completo.strip():
            blocos.append(mascarar_texto(self.texto_completo.strip()))
        for tabela in self.tabelas:
            md = tabela.em_markdown()
            if not md:
                continue
            origem = f"p. {tabela.pagina}" if tabela.pagina else (tabela.aba or "planilha")
            blocos.append(f"[Tabela {tabela.indice} — {origem}]\n{mascarar_texto(md)}")
        consolidado = "\n\n".join(blocos).strip()
        if len(consolidado) > limite_caracteres:
            return consolidado[:limite_caracteres].rstrip() + "\n[... conteúdo truncado ...]"
        return consolidado

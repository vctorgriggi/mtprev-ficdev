"""Recepção de anexos (RF02): o formato vem do conteúdo, não do nome nem do tipo que o navegador
declarou, e a extensão precisa concordar com ele. O original é guardado como chegou; ler o que ele
diz é da ingestão.

Integridade conferida: PDF abre e tem página; DOCX e XLSX são ZIP íntegros com a peça do formato;
JSON é JSON; CSV é texto. Áudio só pelo cabeçalho: decodificar exigiria o ffmpeg."""

import asyncio
import csv
import io
import json
import re
import zipfile
from dataclasses import dataclass
from pathlib import PurePosixPath, PureWindowsPath

from pypdf import PdfReader

from plataforma.armazenamento import Armazenamento
from plataforma.contratos.anexos import FormatoAnexo, MotivoRecusa

# ZIP que se expande além disto é recusado: o limite de upload vale para o arquivo descompactado.
_DESCOMPACTADO_MAXIMO = 50 * 1024 * 1024
_ENTRADAS_MAXIMAS = 2000

_EXTENSOES: dict[FormatoAnexo, frozenset[str]] = {
    FormatoAnexo.PDF: frozenset({".pdf"}),
    FormatoAnexo.DOCX: frozenset({".docx"}),
    FormatoAnexo.XLSX: frozenset({".xlsx"}),
    FormatoAnexo.CSV: frozenset({".csv"}),
    FormatoAnexo.JSON: frozenset({".json"}),
    FormatoAnexo.AUDIO: frozenset({".ogg", ".oga", ".opus", ".mp3", ".wav", ".m4a", ".webm"}),
}
_ACEITAS = {extensao: formato for formato, ext in _EXTENSOES.items() for extensao in ext}

_MIME = {
    FormatoAnexo.PDF: "application/pdf",
    FormatoAnexo.DOCX: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    FormatoAnexo.XLSX: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    FormatoAnexo.CSV: "text/csv",
    FormatoAnexo.JSON: "application/json",
}
_CONTROLE = re.compile(r"[\x00-\x1f\x7f]")


class Recusado(Exception):
    def __init__(self, motivo: MotivoRecusa) -> None:
        super().__init__(motivo)
        self.motivo = motivo


@dataclass(frozen=True)
class Anexo:
    nome: str
    tipo_mime: str
    conteudo: bytes


@dataclass(frozen=True)
class AnexoGuardado:
    sha256: str
    nome: str
    tipo_mime: str
    tamanho: int


def nome_seguro(nome: str) -> str:
    """Só o nome, sem pasta nem caractere de controle: ele volta no download do painel."""
    base = PurePosixPath(PureWindowsPath(nome).name).name
    limpo = _CONTROLE.sub("", base).strip() or "anexo"
    if len(limpo) <= 255:
        return limpo
    extensao = PurePosixPath(limpo).suffix[:16]
    return limpo[: 255 - len(extensao)] + extensao


def _audio(conteudo: bytes) -> str | None:
    if conteudo.startswith(b"OggS"):
        return "audio/ogg"
    if conteudo.startswith(b"ID3") or (
        len(conteudo) > 1 and conteudo[0] == 0xFF and conteudo[1] & 0xE0 == 0xE0
    ):
        return "audio/mpeg"
    if conteudo.startswith(b"RIFF") and conteudo[8:12] == b"WAVE":
        return "audio/wav"
    if conteudo[4:8] == b"ftyp":
        return "audio/mp4"
    if conteudo.startswith(b"\x1a\x45\xdf\xa3"):
        return "audio/webm"
    return None


def _conferir_pdf(conteudo: bytes) -> None:
    try:
        leitor = PdfReader(io.BytesIO(conteudo))
        if leitor.is_encrypted:
            raise Recusado(MotivoRecusa.PROTEGIDO_POR_SENHA)
        paginas = len(leitor.pages)
    except Recusado:
        raise
    except Exception:  # o pypdf levanta tipos variados para arquivo malformado
        raise Recusado(MotivoRecusa.CORROMPIDO) from None
    if paginas == 0:
        raise Recusado(MotivoRecusa.CORROMPIDO)


def _formato_do_zip(conteudo: bytes) -> FormatoAnexo:
    try:
        with zipfile.ZipFile(io.BytesIO(conteudo)) as pacote:
            entradas = pacote.infolist()
            if len(entradas) > _ENTRADAS_MAXIMAS:
                raise Recusado(MotivoRecusa.GRANDE_DEMAIS)
            if sum(e.file_size for e in entradas) > _DESCOMPACTADO_MAXIMO:
                raise Recusado(MotivoRecusa.GRANDE_DEMAIS)
            if any(e.flag_bits & 0x1 for e in entradas):
                raise Recusado(MotivoRecusa.PROTEGIDO_POR_SENHA)
            if pacote.testzip() is not None:
                raise Recusado(MotivoRecusa.CORROMPIDO)
            nomes = set(pacote.namelist())
    except zipfile.BadZipFile:
        raise Recusado(MotivoRecusa.CORROMPIDO) from None
    if "word/document.xml" in nomes:
        return FormatoAnexo.DOCX
    if "xl/workbook.xml" in nomes:
        return FormatoAnexo.XLSX
    raise Recusado(MotivoRecusa.FORMATO_NAO_ACEITO)


def _texto(conteudo: bytes) -> str:
    if b"\x00" in conteudo:
        raise Recusado(MotivoRecusa.CORROMPIDO)
    try:
        return conteudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Planilha salva como CSV no Excel em português sai em Windows-1252.
        return conteudo.decode("cp1252", errors="strict")


def _conferir_texto(formato: FormatoAnexo, conteudo: bytes) -> None:
    try:
        texto = _texto(conteudo)
    except UnicodeDecodeError:
        raise Recusado(MotivoRecusa.CORROMPIDO) from None
    if formato is FormatoAnexo.JSON:
        try:
            json.loads(texto)
        except ValueError:
            raise Recusado(MotivoRecusa.CORROMPIDO) from None
        return
    linhas = [linha for linha in csv.reader(io.StringIO(texto)) if any(c.strip() for c in linha)]
    if not linhas:
        raise Recusado(MotivoRecusa.VAZIO)


def validar(nome: str, conteudo: bytes, maximo_bytes: int) -> Anexo:
    """O anexo aceito, com o tipo que o conteúdo mostrou; `Recusado` com o motivo, se não."""
    nome = nome_seguro(nome)
    if not conteudo:
        raise Recusado(MotivoRecusa.VAZIO)
    if len(conteudo) > maximo_bytes:
        raise Recusado(MotivoRecusa.GRANDE_DEMAIS)
    declarado = _ACEITAS.get(PurePosixPath(nome).suffix.lower())
    if declarado is None:
        raise Recusado(MotivoRecusa.FORMATO_NAO_ACEITO)

    if conteudo.startswith(b"%PDF-"):
        formato, mime = FormatoAnexo.PDF, _MIME[FormatoAnexo.PDF]
    elif conteudo.startswith(b"PK\x03\x04"):
        formato = _formato_do_zip(conteudo)
        mime = _MIME[formato]
    elif (audio := _audio(conteudo)) is not None:
        formato, mime = FormatoAnexo.AUDIO, audio
    elif declarado in (FormatoAnexo.CSV, FormatoAnexo.JSON):
        formato, mime = declarado, _MIME[declarado]
    else:
        raise Recusado(MotivoRecusa.EXTENSAO_NAO_CONFERE)

    if formato is not declarado:
        raise Recusado(MotivoRecusa.EXTENSAO_NAO_CONFERE)
    if formato is FormatoAnexo.PDF:
        _conferir_pdf(conteudo)
    elif formato in (FormatoAnexo.CSV, FormatoAnexo.JSON):
        _conferir_texto(formato, conteudo)
    return Anexo(nome=nome, tipo_mime=mime, conteudo=conteudo)


async def guardar(armazenamento: Armazenamento, anexo: Anexo) -> AnexoGuardado:
    """Grava o original antes da transação: se ela falhar, sobra um arquivo sem dono, que o
    endereço por sha256 reaproveita; nunca uma linha que aponta para arquivo que não existe."""
    sha256 = await asyncio.to_thread(armazenamento.salvar, anexo.conteudo)
    return AnexoGuardado(sha256, anexo.nome, anexo.tipo_mime, len(anexo.conteudo))


async def ler(armazenamento: Armazenamento, sha256: str) -> bytes:
    return await asyncio.to_thread(armazenamento.ler, sha256)

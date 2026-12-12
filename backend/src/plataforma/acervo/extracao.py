"""Extração do texto por página e limpeza. A página é a do PDF (1 = primeira); HTML e JSON não
têm página, e a seção (ficha da Carta, pergunta do FAQ) faz o papel dela na citação."""

import json
import re
import shutil
import unicodedata
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, replace
from io import BytesIO
from pathlib import Path

from bs4 import BeautifulSoup
from PIL import Image
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from plataforma.acervo.curadoria import Ajuste, FonteEspecial, Recorte
from plataforma.config import configuracao
from plataforma.ingestao.ocr import OCRTesseract
from plataforma.ingestao.pdf import converter_paginas_para_imagens

_FORA_DO_TEXTO = ("script", "style", "noscript", "nav", "header", "footer", "button")
_BLOCOS = ("p", "div", "li", "tr", "table", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6")
_ESPACOS = re.compile(r"[ \t\u00a0\u2000-\u200b\u202f]+")
_DIGITOS = re.compile(r"\d+")
# Marca de começo e fim de ato no PDF do Diário Oficial de MT.
_MARCA_DOE = re.compile(r"<(?:BEGIN|END):[^>]*>|<#E\.G\.B#[^>]*>")
# Artigo no começo da linha abre seção; citado entre aspas (lei que altera lei) não abre.
_ARTIGO = re.compile(r"^Art\.\s*\d+(?:\.\d+)*(?:\s*[º°])?(?:-[A-Z]+)?")
_MINIMO_DE_ARTIGOS = 3
# "ﬁ" de PDF: o modelo copia "fi" e a citação literal deixaria de bater.
_LIGADURAS = {c: unicodedata.normalize("NFKC", chr(c)) for c in range(0xFB00, 0xFB07)}
# Cabeçalho e rodapé: linha curta que se repete na maioria das páginas ("Página 3 de 5").
_LINHA_CURTA = 120
_BORDA = 2
_FRACAO_REPETIDA = 0.6

# Lê o texto de uma imagem (página digitalizada ou o próprio arquivo).
Leitor = Callable[[Image.Image], str]


@dataclass(frozen=True)
class Pagina:
    numero: int | None
    secao: str | None
    texto: str


class RecorteFalhou(Exception):
    pass


class Ilegivel(Exception):
    """O PDF não abre: corrompido ou cortado no download."""


def texto_de_html(html: str | bytes) -> str:
    """Quebra de linha só onde o HTML quebra: separador em todo elemento partiria `<b>x</b>,`
    em duas linhas, e o trecho que o modelo copia literalmente deixaria de bater."""
    sopa = BeautifulSoup(html, "html.parser")
    for tag in sopa(_FORA_DO_TEXTO):
        tag.decompose()
    for tag in sopa("br"):
        tag.replace_with("\n")
    for tag in sopa(_BLOCOS):
        tag.append("\n")
    for tag in sopa(("td", "th")):
        tag.append(" ")
    return sopa.get_text().strip()


def leitor_local() -> Leitor | None:
    """O Tesseract do contêiner. Documento oficial é público, mas o OCR local não custa chamada;
    fora do contêiner, sem o binário, o documento digitalizado fica sem texto."""
    if shutil.which("tesseract") is None:
        return None
    motor = OCRTesseract(idioma=configuracao().ocr_idioma)
    return lambda imagem: motor.ler(imagem).texto


def de_pdf(conteudo: bytes, ler: Leitor | None = None) -> list[Pagina]:
    """Com `ler`, a página sem camada de texto passa pelo OCR."""
    try:
        leitor = PdfReader(BytesIO(conteudo))
        paginas = [
            Pagina(i, None, p.extract_text() or "") for i, p in enumerate(leitor.pages, start=1)
        ]
    except PyPdfError as e:
        raise Ilegivel(str(e)) from None
    minimo = configuracao().ocr_min_caracteres_pagina
    digitalizadas = [p.numero for p in paginas if p.numero and len(p.texto.strip()) < minimo]
    if ler is None or not digitalizadas:
        return paginas
    imagens = converter_paginas_para_imagens(conteudo, digitalizadas)
    return [replace(p, texto=ler(imagens[p.numero])) if p.numero in imagens else p for p in paginas]


def de_imagem(conteudo: bytes, ler: Leitor | None = None) -> list[Pagina]:
    if ler is None:
        return []
    with Image.open(BytesIO(conteudo)) as imagem:
        return [Pagina(1, None, ler(imagem.convert("RGB")))]


def de_html(conteudo: bytes) -> list[Pagina]:
    return [Pagina(None, None, texto_de_html(conteudo))]


def de_carta(conteudo: bytes) -> list[Pagina]:
    paginas = []
    for ficha in json.loads(conteudo):
        partes = [ficha["descricao"]]
        partes += [f"{i['titulo']}\n{texto_de_html(i['html'])}" for i in ficha["informacoes"]]
        partes += [f"{e['canal']}\n{texto_de_html(e['html'])}" for e in ficha["etapas"]]
        paginas.append(Pagina(None, ficha["nome"].strip(), "\n\n".join(partes)))
    return paginas


def de_faq(conteudo: bytes) -> list[Pagina]:
    return [
        Pagina(
            None,
            p["pergunta"].strip(),
            f"Pergunta: {p['pergunta'].strip()}\nResposta: {texto_de_html(p['resposta_html'])}",
        )
        for p in json.loads(conteudo)
    ]


def _padrao(marcador: str) -> re.Pattern[str]:
    return re.compile(r"\s+".join(map(re.escape, marcador.split())))


def recortar(paginas: list[Pagina], recorte: Recorte) -> list[Pagina]:
    """Do marcador de início ao de fim, exclusive; sem `fim`, até a próxima marca de ato do
    Diário Oficial, ou até o fim do arquivo se a curadoria disse `ate_o_fim`. Marcador que não
    aparece é erro: o documento mudou e indexá-lo inteiro traria os outros atos."""
    abre = _padrao(recorte.inicio)
    fecha = _padrao(recorte.fim) if recorte.fim else _MARCA_DOE
    saida: list[Pagina] = []
    for pagina in paginas:
        texto, desde = pagina.texto, 0
        if not saida:
            achado = abre.search(texto)
            if achado is None:
                continue
            texto, desde = texto[achado.start() :], len(achado.group())
        fim = fecha.search(texto, desde)
        saida.append(replace(pagina, texto=texto[: fim.start()] if fim else texto))
        if fim:
            return saida
    if not saida:
        raise RecorteFalhou(f"início não encontrado: {recorte.inicio!r}")
    if recorte.fim:
        raise RecorteFalhou(f"fim não encontrado: {recorte.fim!r}")
    if not recorte.ate_o_fim:
        raise RecorteFalhou(
            "nenhuma marca do Diário depois do início; sem `fim`, o resto do "
            "arquivo entraria no índice"
        )
    return saida


def _linhas(texto: str) -> list[str]:
    texto = unicodedata.normalize("NFC", _MARCA_DOE.sub("", texto)).translate(_LIGADURAS)
    return [_ESPACOS.sub(" ", linha).strip() for linha in texto.splitlines()]


def _assinatura(linha: str) -> str:
    return _DIGITOS.sub("#", linha.lower())


def _bordas(linhas: list[str]) -> set[int]:
    cheias = [i for i, x in enumerate(linhas) if x]
    return set(cheias[:_BORDA] + cheias[-_BORDA:])


def limpar(paginas: list[Pagina]) -> list[Pagina]:
    """Espaços normalizados, um parágrafo por linha em branco, sem cabeçalho e rodapé repetidos
    e sem página vazia. Só a borda da página conta como cabeçalho: no corpo, "Parágrafo único."
    se repete em toda página de lei e é texto."""
    linhas = [_linhas(p.texto) for p in paginas]
    bordas = [_bordas(ls) for ls in linhas]
    repetidas: set[str] = set()
    # Seção (ficha, pergunta) não tem cabeçalho; o que se repete entre fichas é conteúdo.
    if len(paginas) >= 3 and all(p.numero is not None for p in paginas):
        contagem = Counter(
            a
            for ls, bs in zip(linhas, bordas, strict=True)
            for a in {_assinatura(ls[i]) for i in bs if len(ls[i]) <= _LINHA_CURTA}
        )
        repetidas = {a for a, n in contagem.items() if n >= _FRACAO_REPETIDA * len(paginas)}

    limpas = []
    for pagina, ls, bs in zip(paginas, linhas, bordas, strict=True):
        texto = "\n".join(
            x for i, x in enumerate(ls) if i not in bs or _assinatura(x) not in repetidas
        )
        texto = re.sub(r"\n{3,}", "\n\n", texto).strip()
        if texto:
            limpas.append(replace(pagina, texto=texto))
    return limpas


def por_artigo(pagina: Pagina) -> list[Pagina]:
    """Lei em HTML não tem página: o artigo é o lugar que a citação aponta."""
    linhas = pagina.texto.splitlines()
    if sum(1 for x in linhas if _ARTIGO.match(x)) < _MINIMO_DE_ARTIGOS:
        return [pagina]
    secoes: list[Pagina] = []
    rotulo, atuais = "Ementa e notas", list[str]()
    for linha in linhas:
        artigo = _ARTIGO.match(linha)
        if artigo:
            if "\n".join(atuais).strip():
                secoes.append(replace(pagina, secao=rotulo, texto="\n".join(atuais).strip()))
            rotulo = " ".join(artigo.group().replace("°", "º").split()).replace(" º", "º")
            atuais = []
        atuais.append(linha)
    if "\n".join(atuais).strip():
        secoes.append(replace(pagina, secao=rotulo, texto="\n".join(atuais).strip()))
    return secoes


def extrair(caminho: Path, ajuste: Ajuste, ler: Leitor | None = None) -> list[Pagina]:
    return extrair_conteudo(caminho.read_bytes(), caminho.suffix.lstrip("."), ajuste, ler)


def extrair_conteudo(
    conteudo: bytes, tipo: str, ajuste: Ajuste, ler: Leitor | None = None
) -> list[Pagina]:
    """`tipo` é o que `coleta.conferir` devolve: pdf, jpg, png, html ou json. Sem `ler`, página
    digitalizada e imagem ficam sem texto."""
    if ajuste.fonte is FonteEspecial.PORTAL_CARTA:
        paginas = de_carta(conteudo)
    elif ajuste.fonte is FonteEspecial.PORTAL_FAQ:
        paginas = de_faq(conteudo)
    elif tipo == "pdf":
        paginas = de_pdf(conteudo, ler)
    elif tipo in ("jpg", "png"):
        paginas = de_imagem(conteudo, ler)
    else:
        paginas = de_html(conteudo)
    if ajuste.recorte:
        paginas = recortar(paginas, ajuste.recorte)
    paginas = limpar(paginas)
    if ajuste.fonte is None and tipo == "html":
        paginas = [secao for p in paginas for secao in por_artigo(p)]
    return paginas

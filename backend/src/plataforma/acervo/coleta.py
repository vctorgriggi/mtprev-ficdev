"""Coleta do acervo: baixa cada documento do manifesto para o volume de arquivos, fora do git.
Página de verificação anti-robô vira `Bloqueio`: não se contorna; a pessoa baixa no navegador e
o arquivo entra por `importar` ou pelo painel do curador."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from plataforma.acervo.curadoria import Ajuste, FonteEspecial
from plataforma.acervo.extracao import texto_de_html
from plataforma.config import configuracao
from plataforma.contratos.acervo import DocumentoAcervo, FormatoDocumento

PORTAL = "https://portal.mt.gov.br/v1"
SLUG_MTPREV = "mato-grosso-previdencia"
# Abaixo disso a página HTML não tem o texto do documento: é casca de SPA ou aviso.
MINIMO_DE_TEXTO = 1000
_SINAIS_DE_BLOQUEIO = ("verificando acesso", "captcha", "access denied", "acesso negado")


class Bloqueio(Exception):
    pass


@dataclass(frozen=True)
class Coletado:
    identificador: str
    caminho: Path
    sha256: str


def pasta() -> Path:
    return configuracao().arquivos_dir / "acervo"


# Os formatos que `_tipo` reconhece no conteúdo; nos outros, qualquer arquivo vale.
_RECONHECIDOS = {FormatoDocumento.PDF, FormatoDocumento.HTML, FormatoDocumento.JSON}


def _tipo_esperado(doc: DocumentoAcervo, ajuste: Ajuste) -> str | None:
    if ajuste.fonte is not None:
        return "json"
    return doc.formato.value if doc.formato in _RECONHECIDOS else None


def localizar(doc: DocumentoAcervo, ajuste: Ajuste) -> Path | None:
    """O arquivo do documento no volume. Só o do tipo esperado: um de outro tipo é resto de quando
    o manifesto dizia outro formato, e indexá-lo traria de volta o que a troca quis tirar."""
    esperado = _tipo_esperado(doc, ajuste)
    if esperado is None:
        return next(iter(sorted(pasta().glob(f"{doc.identificador}.*"))), None)
    caminho = pasta() / f"{doc.identificador}.{esperado}"
    return caminho if caminho.exists() else None


def _tipo(conteudo: bytes) -> str:
    if conteudo.startswith(b"%PDF"):
        return "pdf"
    if conteudo.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if conteudo.startswith(b"\x89PNG"):
        return "png"
    return "json" if conteudo.lstrip()[:1] in (b"[", b"{") else "html"


def conferir(conteudo: bytes, formato: FormatoDocumento) -> str:
    """O tipo do arquivo (pdf, jpg, png, html, json); `Bloqueio` se veio outra coisa no lugar."""
    tipo = _tipo(conteudo)
    if formato is FormatoDocumento.PDF and tipo != "pdf":
        raise Bloqueio("esperava PDF e veio uma página (verificação de acesso?)")
    if formato in _RECONHECIDOS and tipo != formato.value:
        raise Bloqueio(
            f"o manifesto diz {formato.value} e veio {tipo}: corrija o formato no manifesto"
        )
    if tipo == "html":
        texto = texto_de_html(conteudo)
        if any(s in texto.lower() for s in _SINAIS_DE_BLOQUEIO):
            raise Bloqueio("página de verificação de acesso")
        if len(texto) < MINIMO_DE_TEXTO:
            raise Bloqueio(f"página com {len(texto)} caracteres de texto (precisa de JavaScript?)")
    return tipo


def gravar(identificador: str, conteudo: bytes, tipo: str) -> Coletado:
    destino = pasta() / f"{identificador}.{tipo}"
    destino.parent.mkdir(parents=True, exist_ok=True)
    for antigo in pasta().glob(f"{identificador}.*"):
        if antigo != destino:
            antigo.unlink()
    provisorio = destino.with_suffix(".parcial")
    provisorio.write_bytes(conteudo)
    provisorio.replace(destino)
    return Coletado(identificador, destino, hashlib.sha256(conteudo).hexdigest())


def _json(dados: list[dict[str, Any]]) -> bytes:
    return json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True).encode()


async def _carta(cliente: httpx.AsyncClient) -> bytes:
    r = await cliente.post(f"{PORTAL}/search/department", json={"slug": SLUG_MTPREV})
    r.raise_for_status()
    slugs = sorted(
        s["slug"]
        for s in r.json()
        if s.get("departmentSlug") == SLUG_MTPREV and s.get("published") and s.get("active")
    )
    fichas = []
    for slug in slugs:
        f = (await cliente.get(f"{PORTAL}/catalog/{slug}/load")).raise_for_status().json()
        fichas.append(
            {
                "nome": f["name"],
                "slug": f["slug"],
                "atualizada_em": f["updated_at"],
                "descricao": f.get("description") or "",
                "informacoes": [{"titulo": i["title"], "html": i["text"]} for i in f["info"]],
                "etapas": [{"canal": e["name"], "html": e["htmlContent"]} for e in f["steps"]],
            }
        )
    return _json(fichas)


async def _faq(cliente: httpx.AsyncClient) -> bytes:
    r = await cliente.post(f"{PORTAL}/faq", json={})
    r.raise_for_status()
    perguntas = [
        {
            "id": p["id"],
            "pergunta": p["pergunta"],
            "resposta_html": p["resposta"],
            "servico": p.get("servico"),
            "alterada_em": p["dataDaUltimaAlteracao"],
        }
        for p in r.json()
        if (p.get("uo") or {}).get("sigla") == "MTPREV" and p.get("status") == "Ativo"
    ]
    return _json(sorted(perguntas, key=lambda p: p["id"]))


def novo_cliente() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        follow_redirects=True,
        timeout=httpx.Timeout(60, connect=15),
        headers={"user-agent": "mtprev-acervo/1.0"},
    )


async def coletar(cliente: httpx.AsyncClient, doc: DocumentoAcervo, ajuste: Ajuste) -> Coletado:
    if ajuste.fonte is FonteEspecial.PORTAL_CARTA:
        return gravar(doc.identificador, await _carta(cliente), "json")
    if ajuste.fonte is FonteEspecial.PORTAL_FAQ:
        return gravar(doc.identificador, await _faq(cliente), "json")
    try:
        r = await cliente.get(str(doc.url))
    except httpx.TransportError as e:
        # De IP de datacenter, a SEFAZ corta a conexão em vez de responder com a página de bloqueio.
        raise Bloqueio(f"a origem cortou a conexão ({type(e).__name__})") from e
    if r.status_code != 200:
        raise Bloqueio(f"HTTP {r.status_code}")
    return gravar(doc.identificador, r.content, conferir(r.content, doc.formato))


def receber(doc: DocumentoAcervo, conteudo: bytes) -> Coletado:
    """O arquivo que a pessoa baixou no navegador, com as mesmas conferências da coleta."""
    return gravar(doc.identificador, conteudo, conferir(conteudo, doc.formato))


def importar(doc: DocumentoAcervo, origem: Path) -> Coletado:
    return receber(doc, origem.read_bytes())

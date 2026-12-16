"""Coleta de conjuntos públicos reais, para a bronze.

`rpps_segurados`: a tabela DRAA_ESTATISTICA da API CADPREV (Ministério da Previdência), filtrada no
Governo do Estado de Mato Grosso. A API é pública, sem login, e pede no máximo uma requisição por
segundo. O coletor baixa todas as páginas antes de devolver: falhou no meio, nada é carregado.

O arquivo que sai é um JSONL com uma linha por registro da API, como ela o entregou, em ordem fixa:
a mesma resposta dá o mesmo arquivo e o mesmo sha256, e a bronze não carrega duas vezes.
"""

import asyncio
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

import httpx

URL_CADPREV = "https://apicadprev.trabalho.gov.br"
TABELA = "DRAA_ESTATISTICA"
FILTRO = {"sg_uf": "MT", "no_ente": "Governo do Estado do Mato Grosso"}
POR_PAGINA = 5000
# A API pede uma requisição por segundo; a folga evita a fronteira.
INTERVALO_S = 1.1
TEMPO_LIMITE_S = 60.0


class ErroColeta(RuntimeError):
    pass


@dataclass(frozen=True)
class Coleta:
    origem: str
    conteudo: bytes
    registros: int


def _texto(valor: Any) -> Any:
    """A API devolve latin-1 com campos em UTF-8 no meio ("PÃ\x9aBLICO"): cada texto que também
    é UTF-8 válido volta a ser lido como UTF-8, e o resto fica como veio."""
    if not isinstance(valor, str):
        return valor
    try:
        return valor.encode("latin-1").decode("utf-8")
    except UnicodeError:
        return valor


def endereco(offset: int = 0) -> str:
    return f"{URL_CADPREV}/{TABELA}?" + urlencode({**FILTRO, "limit": POR_PAGINA, "offset": offset})


async def _pagina(cliente: httpx.AsyncClient, offset: int) -> list[dict[str, Any]]:
    try:
        resposta = await cliente.get(endereco(offset), timeout=TEMPO_LIMITE_S)
    except httpx.HTTPError as e:
        raise ErroColeta(f"CADPREV fora do ar: {type(e).__name__}") from e
    if resposta.status_code != 200:
        raise ErroColeta(f"CADPREV respondeu {resposta.status_code}")
    try:
        corpo = json.loads(resposta.content.decode("latin-1"))
    except ValueError as e:
        # A documentação fica atrás de uma verificação anti-robô; se ela chegar aos dados, a
        # resposta vira HTML.
        raise ErroColeta("CADPREV não devolveu JSON") from e
    if not isinstance(corpo, dict) or corpo.get("success") is not True:
        raise ErroColeta("CADPREV recusou a consulta")
    dados = corpo.get("data")
    if not isinstance(dados, list):
        raise ErroColeta("CADPREV devolveu a consulta sem a lista de dados")
    return [{k: _texto(v) for k, v in linha.items()} for linha in dados]


async def coletar_rpps_segurados(
    cliente: httpx.AsyncClient,
    esperar: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> Coleta:
    linhas: list[dict[str, Any]] = []
    offset = 0
    while True:
        pagina = await _pagina(cliente, offset)
        linhas += pagina
        if len(pagina) < POR_PAGINA:
            break
        offset += POR_PAGINA
        await esperar(INTERVALO_S)
    if not linhas:
        raise ErroColeta("CADPREV não devolveu nenhum registro")
    textos = sorted(json.dumps(linha, sort_keys=True, ensure_ascii=False) for linha in linhas)
    return Coleta(
        origem=endereco(),
        conteudo=("\n".join(textos) + "\n").encode(),
        registros=len(textos),
    )


COLETORES: dict[str, Callable[[httpx.AsyncClient], Awaitable[Coleta]]] = {
    "rpps_segurados": coletar_rpps_segurados,
}

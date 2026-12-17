"""A única porta do dashboard para os dados: a API, com o token da sessão do painel. O dashboard
não decide quem vê o quê; a API responde 401 ou 403 e a tela só traduz."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Literal, TypedDict, cast

import httpx

# O mesmo nome de frontend/core/auth/cookie.ts: é o cookie que o painel grava no login.
COOKIE_SESSAO = "mtprev_sessao"

Valor = str | int | float | None


class Coluna(TypedDict):
    nome: str
    titulo: str
    tipo: Literal["mes", "texto", "inteiro", "taxa"]


class ResumoQuadro(TypedDict):
    nome: str
    titulo: str
    descricao: str
    usa_filtros: bool
    conjunto: Literal["atendimentos", "solicitacoes", "rpps_segurados"]
    forma: Literal["destaque", "detalhe"]


class Quadro(ResumoQuadro):
    colunas: list[Coluna]
    linhas: list[dict[str, Valor]]
    denominador: str
    tratamento: str
    versao_dados: str
    calculado_em: str


class Falha(StrEnum):
    SEM_SESSAO = "sem_sessao"
    SEM_PERMISSAO = "sem_permissao"
    TROCA_DE_SENHA = "troca_de_senha"
    INDISPONIVEL = "indisponivel"


class FalhaDaApi(Exception):
    def __init__(self, falha: Falha) -> None:
        super().__init__(falha.value)
        self.falha = falha


@dataclass(frozen=True)
class Filtros:
    """Período em meses inteiros, como a API: `de` e `ate` contam o mês em que caem."""

    de: date | None = None
    ate: date | None = None
    categoria: str | None = None
    situacao: str | None = None
    servico: str | None = None
    situacao_solicitacao: str | None = None
    origem: str | None = None

    def parametros(self) -> dict[str, str]:
        valores = {
            "de": self.de.isoformat() if self.de else None,
            "ate": self.ate.isoformat() if self.ate else None,
            "categoria": self.categoria,
            "situacao": self.situacao,
            "servico": self.servico,
            "situacao_solicitacao": self.situacao_solicitacao,
            "origem": self.origem,
        }
        return {k: v for k, v in valores.items() if v}


class Cliente:
    def __init__(
        self, base_url: str, token: str | None, transporte: httpx.BaseTransport | None = None
    ) -> None:
        self._token = token
        self._http = httpx.Client(base_url=base_url, timeout=15, transport=transporte)

    def catalogo(self) -> list[ResumoQuadro]:
        return cast(list[ResumoQuadro], self._ler("/indicadores", {}))  # formato de esquemas.py

    def quadro(self, nome: str, filtros: Filtros) -> Quadro:
        return cast(Quadro, self._ler(f"/indicadores/{nome}", filtros.parametros()))  # idem

    def _ler(self, caminho: str, parametros: dict[str, str]) -> object:
        if not self._token:
            raise FalhaDaApi(Falha.SEM_SESSAO)
        try:
            r = self._http.get(
                caminho, params=parametros, headers={"authorization": f"Bearer {self._token}"}
            )
        except httpx.HTTPError as e:
            raise FalhaDaApi(Falha.INDISPONIVEL) from e
        if r.status_code == 401:
            raise FalhaDaApi(Falha.SEM_SESSAO)
        if r.status_code == 403:
            raise FalhaDaApi(Falha.SEM_PERMISSAO)
        # Conta com senha temporária: a API recusa tudo até a troca, que só o painel faz.
        if r.status_code == 428:
            raise FalhaDaApi(Falha.TROCA_DE_SENHA)
        if r.status_code != 200:
            raise FalhaDaApi(Falha.INDISPONIVEL)
        return r.json()

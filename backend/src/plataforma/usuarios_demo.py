"""Um usuário fictício por perfil, para a demonstração local, e um segundo analista em cada perfil
que aprova: quem escreve um texto não o aprova.

`docker compose exec api python -m plataforma.usuarios_demo` cria ou atualiza todos; o login é o
nome do perfil, com `_2` no segundo analista, e a senha vem de SENHA_DEMO no .env. Rodar de novo
troca a senha.
"""

import asyncio
import os
import sys

from plataforma.aplicacao.autenticacao import gravar_usuario
from plataforma.contratos.enums import Perfil
from plataforma.persistencia.sessao import fabrica_sessoes

NOMES = {
    Perfil.ATENDENTE: "Demonstração · Atendimento",
    Perfil.ANALISTA_BENEFICIOS: "Demonstração · Análise de benefícios",
    Perfil.ANALISTA_GESTAO: "Demonstração · Gestão estratégica",
    Perfil.GESTOR: "Demonstração · Gestor",
    Perfil.CURADOR_ACERVO: "Demonstração · Curadoria do acervo",
    Perfil.AUDITOR: "Demonstração · Controle interno",
    Perfil.ADMIN: "Demonstração · Administração",
    Perfil.CORINGA: "Apresentação · Coringa",
}
SEGUNDOS = {
    Perfil.ANALISTA_BENEFICIOS: "Demonstração · Análise de benefícios (2ª pessoa)",
    Perfil.ANALISTA_GESTAO: "Demonstração · Gestão estratégica (2ª pessoa)",
}


def login_do_segundo(perfil: Perfil) -> str:
    return f"{perfil.value}_2"


async def semear(senha: str) -> list[str]:
    contas = [(p.value, nome, p) for p, nome in NOMES.items()]
    contas += [(login_do_segundo(p), nome, p) for p, nome in SEGUNDOS.items()]
    async with fabrica_sessoes()() as sessao:
        for login, nome, perfil in contas:
            await gravar_usuario(
                sessao,
                login=login,
                nome=nome,
                perfil=perfil,
                senha=senha,
                demonstracao=True,
            )
    return [login for login, _, _ in contas]


def main() -> None:
    senha = os.environ.get("SENHA_DEMO", "")
    if len(senha) < 12:
        sys.exit("defina SENHA_DEMO no .env com pelo menos 12 caracteres")
    for login in asyncio.run(semear(senha)):
        print(f"usuário {login} pronto")


if __name__ == "__main__":
    main()

"""Um usuário fictício por perfil, para a demonstração local.

`docker compose exec api python -m plataforma.usuarios_demo` cria ou atualiza os oito; o login é o
nome do perfil e a senha vem de SENHA_DEMO no .env. Rodar de novo troca a senha.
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


async def semear(senha: str) -> list[str]:
    async with fabrica_sessoes()() as sessao:
        for perfil, nome in NOMES.items():
            await gravar_usuario(
                sessao,
                login=perfil.value,
                nome=nome,
                perfil=perfil,
                senha=senha,
                demonstracao=True,
            )
    return [p.value for p in NOMES]


def main() -> None:
    senha = os.environ.get("SENHA_DEMO", "")
    if len(senha) < 12:
        sys.exit("defina SENHA_DEMO no .env com pelo menos 12 caracteres")
    for login in asyncio.run(semear(senha)):
        print(f"usuário {login} pronto")


if __name__ == "__main__":
    main()

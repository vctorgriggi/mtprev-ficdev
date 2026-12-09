"""Três segurados fictícios com acesso à área do segurado, para a demonstração local.

`docker compose exec api python -m plataforma.segurados_demo` cria ou atualiza os três; o login é
o CPF que o comando imprime e a senha vem de SENHA_DEMO no .env. Rodar de novo troca a senha.
"""

import asyncio
import os
import sys
from datetime import date

from sqlalchemy import select

from plataforma.aplicacao.contas_segurado import gravar_conta
from plataforma.contratos.enums import Plano, SituacaoSegurado
from plataforma.contratos.segurado import Segurado
from plataforma.persistencia.modelos import SeguradoModelo
from plataforma.persistencia.sessao import fabrica_sessoes

# O contrato recusa CPF com dígito verificador válido: nenhum destes pode existir.
DEMONSTRACAO = [
    Segurado(
        matricula="DEMO-0001",
        nome="Demonstração · Segurada ativa",
        cpf="00000000101",
        data_nascimento=date(1971, 6, 10),
        sexo="F",
        plano=Plano.FINANCEIRO,
        situacao=SituacaoSegurado.ATIVO,
        orgao_sigla="SEDUC",
        cargo="Professora da educação básica",
        municipio="Cuiabá",
    ),
    Segurado(
        matricula="DEMO-0002",
        nome="Demonstração · Segurado aposentado",
        cpf="00000000201",
        data_nascimento=date(1958, 3, 15),
        sexo="M",
        plano=Plano.FINANCEIRO,
        situacao=SituacaoSegurado.INATIVO,
        orgao_sigla="SEFAZ",
        cargo="Fiscal de tributos estaduais",
        municipio="Várzea Grande",
    ),
    Segurado(
        matricula="DEMO-0003",
        nome="Demonstração · Pensionista",
        cpf="00000000301",
        data_nascimento=date(1965, 11, 2),
        sexo="F",
        plano=Plano.PREVIDENCIARIO,
        situacao=SituacaoSegurado.PENSIONISTA,
        orgao_sigla="SESP",
        cargo=None,
        municipio="Rondonópolis",
    ),
]


async def semear(senha: str) -> list[Segurado]:
    async with fabrica_sessoes()() as sessao:
        for dados in DEMONSTRACAO:
            segurado = (
                await sessao.execute(select(SeguradoModelo).where(SeguradoModelo.cpf == dados.cpf))
            ).scalar_one_or_none()
            if segurado is None:
                segurado = SeguradoModelo()
                sessao.add(segurado)
            for campo, valor in dados.model_dump().items():
                setattr(segurado, campo, valor)
            await sessao.flush()
            await gravar_conta(sessao, segurado, senha)
    return DEMONSTRACAO


def main() -> None:
    senha = os.environ.get("SENHA_DEMO", "")
    if len(senha) < 12:
        sys.exit("defina SENHA_DEMO no .env com pelo menos 12 caracteres")
    for s in asyncio.run(semear(senha)):
        cpf = f"{s.cpf[:3]}.{s.cpf[3:6]}.{s.cpf[6:9]}-{s.cpf[9:]}"
        print(f"{s.nome}: CPF {cpf}")


if __name__ == "__main__":
    main()

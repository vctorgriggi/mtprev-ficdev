from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from plataforma.api.dependencias import Sessao, exigir_perfil
from plataforma.api.esquemas import (
    AlteracaoConta,
    ContaCriada,
    ContaPainel,
    NovaConta,
    SenhaTemporaria,
)
from plataforma.aplicacao import contas
from plataforma.contratos.enums import Perfil
from plataforma.persistencia.modelos import UsuarioModelo

roteador = APIRouter(prefix="/contas", tags=["contas"])

SoAdmin = exigir_perfil(Perfil.ADMIN)
Admin = Annotated[UsuarioModelo, Depends(SoAdmin)]


def _recusa(erro: Exception) -> HTTPException:
    if isinstance(erro, contas.ContaInexistente):
        return HTTPException(404, "conta não encontrada")
    return HTTPException(409, "ninguém altera a própria conta por aqui")


@roteador.get("", dependencies=[Depends(SoAdmin)])
async def listar_contas(sessao: Sessao) -> list[ContaPainel]:
    return [ContaPainel.model_validate(c) for c in await contas.listar(sessao)]


@roteador.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(SoAdmin)])
async def criar_conta(nova: NovaConta, sessao: Sessao) -> ContaCriada:
    try:
        conta, senha = await contas.criar(
            sessao, login=nova.login, nome=nova.nome, perfil=nova.perfil
        )
    except contas.ContaJaExiste:
        raise HTTPException(409, "já existe conta com esse login") from None
    return ContaCriada(conta=ContaPainel.model_validate(conta), senha_temporaria=senha)


@roteador.patch("/{login}")
async def alterar_conta(
    login: str, alteracao: AlteracaoConta, sessao: Sessao, ator: Admin
) -> ContaPainel:
    try:
        conta = await contas.alterar(
            sessao,
            ator,
            login,
            nome=alteracao.nome,
            perfil=alteracao.perfil,
            ativo=alteracao.ativo,
        )
    except (contas.ContaInexistente, contas.ContaPropria) as erro:
        raise _recusa(erro) from None
    except contas.DeixouDeSerAdmin:
        raise HTTPException(403, "sua conta deixou de ser admin") from None
    return ContaPainel.model_validate(conta)


@roteador.post("/{login}/senha")
async def redefinir_senha(login: str, sessao: Sessao, ator: Admin) -> SenhaTemporaria:
    try:
        senha = await contas.redefinir_senha(sessao, ator, login)
    except (contas.ContaInexistente, contas.ContaPropria) as erro:
        raise _recusa(erro) from None
    return SenhaTemporaria(senha_temporaria=senha)

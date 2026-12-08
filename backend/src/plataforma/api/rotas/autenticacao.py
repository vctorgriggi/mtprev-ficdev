from fastapi import APIRouter, HTTPException, status

from plataforma.api.dependencias import Portador, Sessao, UsuarioAtual
from plataforma.api.esquemas import Credenciais, SessaoAberta, UsuarioLogado
from plataforma.aplicacao import autenticacao

roteador = APIRouter(prefix="/autenticacao", tags=["autenticacao"])


@roteador.post("/entrar")
async def entrar(credenciais: Credenciais, sessao: Sessao) -> SessaoAberta:
    resultado = await autenticacao.entrar(sessao, credenciais.login, credenciais.senha)
    if resultado is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "login ou senha incorretos")
    token, aberta = resultado
    return SessaoAberta(
        token=token,
        expira_em=aberta.expira_em,
        usuario=UsuarioLogado.model_validate(aberta.usuario),
    )


@roteador.get("/eu")
async def eu(usuario: UsuarioAtual) -> UsuarioLogado:
    return UsuarioLogado.model_validate(usuario)


@roteador.post("/sair", status_code=status.HTTP_204_NO_CONTENT)
async def sair(credencial: Portador, sessao: Sessao) -> None:
    if credencial is not None:
        await autenticacao.sair(sessao, credencial.credentials)

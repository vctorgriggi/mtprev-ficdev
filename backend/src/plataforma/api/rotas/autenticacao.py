from fastapi import APIRouter, HTTPException, status

from plataforma.api.dependencias import Portador, Sessao, UsuarioAtual, UsuarioLiberado
from plataforma.api.esquemas import (
    Credenciais,
    NovoNome,
    SessaoAberta,
    TrocaDeDemonstracao,
    TrocaSenha,
    UsuarioLogado,
)
from plataforma.aplicacao import autenticacao, limites

roteador = APIRouter(prefix="/autenticacao", tags=["autenticacao"])


@roteador.post("/entrar")
async def entrar(credenciais: Credenciais, sessao: Sessao) -> SessaoAberta:
    try:
        resultado = await autenticacao.entrar(sessao, credenciais.login, credenciais.senha)
    except limites.MuitasTentativas:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "muitas tentativas; espere alguns minutos"
        ) from None
    if resultado is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "login ou senha incorretos")
    token, aberta = resultado
    return SessaoAberta(
        token=token,
        expira_em=aberta.expira_em,
        usuario=UsuarioLogado.model_validate(aberta.usuario),
    )


@roteador.post(
    "/demonstracao",
    responses={
        403: {"description": "A conta não é de demonstração"},
        404: {"description": "Não há conta de demonstração ativa com esse perfil"},
    },
)
async def trocar_de_perfil(
    troca: TrocaDeDemonstracao, usuario: UsuarioLiberado, credencial: Portador, sessao: Sessao
) -> SessaoAberta:
    """Contas de `usuarios_demo` passam de um perfil a outro sem novo login. A sessão atual
    acaba e a nova é da conta do outro perfil: a regra de cada perfil continua valendo."""
    assert credencial is not None
    try:
        token, aberta = await autenticacao.trocar_para_demonstracao(
            sessao, usuario, credencial.credentials, troca.perfil
        )
    except autenticacao.SoDemonstracao:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "conta sem troca de perfil") from None
    except autenticacao.SemContaDeDemonstracao:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "sem conta de demonstração com esse perfil"
        ) from None
    return SessaoAberta(
        token=token,
        expira_em=aberta.expira_em,
        usuario=UsuarioLogado.model_validate(aberta.usuario),
    )


@roteador.get("/eu")
async def eu(usuario: UsuarioAtual) -> UsuarioLogado:
    return UsuarioLogado.model_validate(usuario)


@roteador.patch("/eu")
async def renomear(novo: NovoNome, usuario: UsuarioLiberado, sessao: Sessao) -> UsuarioLogado:
    """O nome é da pessoa; login, perfil e situação são do admin."""
    return UsuarioLogado.model_validate(await autenticacao.renomear(sessao, usuario, novo.nome))


@roteador.post("/senha", status_code=status.HTTP_204_NO_CONTENT)
async def trocar_senha(
    troca: TrocaSenha, usuario: UsuarioAtual, credencial: Portador, sessao: Sessao
) -> None:
    if troca.nova == troca.atual:
        raise HTTPException(422, "a senha nova precisa ser diferente da atual")
    assert credencial is not None
    try:
        await autenticacao.trocar_senha(
            sessao, usuario, atual=troca.atual, nova=troca.nova, token=credencial.credentials
        )
    except autenticacao.SenhaAtualErrada:
        raise HTTPException(422, "a senha atual não confere") from None
    except limites.MuitasTentativas:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "muitas tentativas; espere alguns minutos"
        ) from None


@roteador.post("/sair", status_code=status.HTTP_204_NO_CONTENT)
async def sair(credencial: Portador, sessao: Sessao) -> None:
    if credencial is not None:
        await autenticacao.sair(sessao, credencial.credentials)

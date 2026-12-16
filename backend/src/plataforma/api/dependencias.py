from collections.abc import Awaitable, Callable
from typing import Annotated, cast

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.agente.contratos import Orientador
from plataforma.api.cota import Cota
from plataforma.api.fila import Fila
from plataforma.aplicacao import autenticacao, contas_segurado
from plataforma.aplicacao.voz import Locutor
from plataforma.armazenamento import Armazenamento, dos_anexos
from plataforma.contratos.enums import Perfil, perfil_autoriza
from plataforma.ingestao.audio import TranscritorAudio
from plataforma.persistencia.modelos import SeguradoModelo, UsuarioModelo
from plataforma.persistencia.sessao import obter_sessao

Sessao = Annotated[AsyncSession, Depends(obter_sessao)]
Portador = Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]


def obter_fila(request: Request) -> Fila:
    return cast(Fila, request.app.state.fila)


def obter_armazenamento() -> Armazenamento:
    return dos_anexos()


def obter_cota(request: Request) -> Cota:
    return cast(Cota, request.app.state.cota)


def obter_cota_de_fala(request: Request) -> Cota:
    return cast(Cota, request.app.state.cota_de_fala)


def obter_transcritor(request: Request) -> TranscritorAudio:
    transcritor = cast(TranscritorAudio | None, getattr(request.app.state, "transcritor", None))
    if transcritor is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "transcrição não configurada")
    return transcritor


def obter_cota_de_pedidos(request: Request) -> Cota:
    return cast(Cota, request.app.state.cota_de_pedidos)


def obter_cliente(
    request: Request,
    # Só o servidor do Next chama a API: ele repassa o endereço de quem usa o site.
    x_forwarded_for: Annotated[str | None, Header(max_length=200)] = None,
) -> str:
    cliente = (x_forwarded_for or "").split(",")[0].strip()
    if not cliente and request.client:
        cliente = request.client.host
    return cliente or "desconhecido"


def obter_orientador(request: Request) -> Orientador:
    orientador = cast(Orientador | None, getattr(request.app.state, "orientador", None))
    if orientador is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "chatbot sem modelo configurado")
    return orientador


def obter_consultor(request: Request) -> Orientador:
    consultor = cast(Orientador | None, getattr(request.app.state, "consultor", None))
    if consultor is None:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "assistente sem modelo configurado"
        )
    return consultor


def obter_locutor(request: Request) -> Locutor:
    locutor = cast(Locutor | None, getattr(request.app.state, "locutor", None))
    if locutor is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "leitura em voz não configurada")
    return locutor


async def usuario_atual(credencial: Portador, sessao: Sessao) -> UsuarioModelo:
    usuario = (
        await autenticacao.usuario_do_token(sessao, credencial.credentials) if credencial else None
    )
    if usuario is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "sessão ausente ou expirada",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return usuario


UsuarioAtual = Annotated[UsuarioModelo, Depends(usuario_atual)]


async def usuario_liberado(usuario: UsuarioAtual) -> UsuarioModelo:
    # 428 e não 403: o front distingue "troque a senha" de "seu perfil não tem acesso".
    if usuario.troca_senha_pendente:
        raise HTTPException(status.HTTP_428_PRECONDITION_REQUIRED, "troca de senha pendente")
    return usuario


UsuarioLiberado = Annotated[UsuarioModelo, Depends(usuario_liberado)]


def exigir_perfil(*perfis: Perfil) -> Callable[[UsuarioModelo], Awaitable[UsuarioModelo]]:
    async def verificar(usuario: UsuarioLiberado) -> UsuarioModelo:
        if not perfil_autoriza(usuario.perfil, perfis):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "perfil sem acesso a este recurso")
        return usuario

    return verificar


async def segurado_atual(credencial: Portador, sessao: Sessao) -> SeguradoModelo:
    """O dono de um token da área do segurado; token do painel aqui é 401, e o contrário também."""
    segurado = (
        await contas_segurado.segurado_do_token(sessao, credencial.credentials)
        if credencial
        else None
    )
    if segurado is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "sessão ausente ou expirada",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return segurado


SeguradoAtual = Annotated[SeguradoModelo, Depends(segurado_atual)]

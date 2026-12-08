"""Senha, sessão e quem é o dono de um token. A API decide; o Next só guarda o token."""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from functools import lru_cache

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao import limites
from plataforma.contratos.enums import Perfil
from plataforma.persistencia.modelos import SessaoModelo, UsuarioModelo

DURACAO_SESSAO = timedelta(hours=8)

# scrypt com 32 MiB de memória por tentativa.
_N, _R, _P = 2**15, 8, 1
_MEMORIA_MAX = 64 * 1024 * 1024


def _derivar(senha: str, sal: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(senha.encode(), salt=sal, n=n, r=r, p=p, maxmem=_MEMORIA_MAX, dklen=32)


def gerar_hash_senha(senha: str) -> str:
    sal = secrets.token_bytes(16)
    return f"scrypt${_N}${_R}${_P}${sal.hex()}${_derivar(senha, sal, _N, _R, _P).hex()}"


def senha_confere(senha: str, armazenado: str) -> bool:
    try:
        algoritmo, n, r, p, sal, esperado = armazenado.split("$")
        if algoritmo != "scrypt":
            return False
        obtido = _derivar(senha, bytes.fromhex(sal), int(n), int(r), int(p))
    except ValueError:
        return False
    return hmac.compare_digest(obtido, bytes.fromhex(esperado))


@lru_cache
def _hash_de_ninguem() -> str:
    # Login inexistente também paga o scrypt: o tempo da resposta não revela quem tem conta.
    return gerar_hash_senha(secrets.token_urlsafe(16))


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def normalizar_login(login: str) -> str:
    return login.strip().lower()


async def buscar_usuario(sessao: AsyncSession, login: str) -> UsuarioModelo | None:
    consulta = select(UsuarioModelo).where(UsuarioModelo.login == normalizar_login(login))
    return (await sessao.execute(consulta)).scalar_one_or_none()


async def gravar_usuario(
    sessao: AsyncSession, *, login: str, nome: str, perfil: Perfil, senha: str
) -> UsuarioModelo:
    """Cria o usuário ou, se o login já existe, troca nome, perfil e senha e o reativa."""
    usuario = await buscar_usuario(sessao, login)
    if usuario is None:
        usuario = UsuarioModelo(login=normalizar_login(login))
        sessao.add(usuario)
    usuario.nome = nome
    usuario.perfil = perfil
    usuario.senha_hash = gerar_hash_senha(senha)
    usuario.ativo = True
    await sessao.commit()
    return usuario


async def entrar(sessao: AsyncSession, login: str, senha: str) -> tuple[str, SessaoModelo] | None:
    """Devolve (token, sessão) ou None. Nunca diz se o erro foi no login ou na senha."""
    # Conta por login, exista ou não: a trava também não revela quem tem conta.
    chave = f"login:{normalizar_login(login)}"
    if await limites.bloqueado(sessao, chave):
        raise limites.MuitasTentativas
    usuario = await buscar_usuario(sessao, login)
    confere = senha_confere(senha, usuario.senha_hash if usuario else _hash_de_ninguem())
    if usuario is None or not usuario.ativo or not confere:
        await limites.registrar_falha(sessao, chave)
        return None
    await limites.limpar(sessao, chave)
    token = secrets.token_urlsafe(32)
    aberta = SessaoModelo(
        usuario=usuario,
        token_hash=_hash_token(token),
        expira_em=datetime.now(UTC) + DURACAO_SESSAO,
    )
    sessao.add(aberta)
    await sessao.commit()
    return token, aberta


async def usuario_do_token(sessao: AsyncSession, token: str) -> UsuarioModelo | None:
    consulta = (
        select(UsuarioModelo)
        .join(SessaoModelo, SessaoModelo.usuario_id == UsuarioModelo.id)
        .where(
            SessaoModelo.token_hash == _hash_token(token),
            SessaoModelo.encerrada_em.is_(None),
            SessaoModelo.expira_em > datetime.now(UTC),
            UsuarioModelo.ativo.is_(True),
        )
    )
    return (await sessao.execute(consulta)).scalar_one_or_none()


async def sair(sessao: AsyncSession, token: str) -> None:
    await sessao.execute(
        update(SessaoModelo)
        .where(SessaoModelo.token_hash == _hash_token(token), SessaoModelo.encerrada_em.is_(None))
        .values(encerrada_em=datetime.now(UTC))
    )
    await sessao.commit()

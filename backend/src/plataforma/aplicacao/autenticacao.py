"""Senha, sessão e quem é o dono de um token. A API decide; o Next só guarda o token."""

import asyncio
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


def _gerar_hash(senha: str) -> str:
    sal = secrets.token_bytes(16)
    return f"scrypt${_N}${_R}${_P}${sal.hex()}${_derivar(senha, sal, _N, _R, _P).hex()}"


# O scrypt leva dezenas de milissegundos de CPU: no event loop, cada tentativa de login pararia
# a API inteira.
async def gerar_hash_senha(senha: str) -> str:
    return await asyncio.to_thread(_gerar_hash, senha)


async def senha_confere(senha: str, armazenado: str) -> bool:
    return await asyncio.to_thread(_confere, senha, armazenado)


def _confere(senha: str, armazenado: str) -> bool:
    try:
        algoritmo, n, r, p, sal, esperado = armazenado.split("$")
        if algoritmo != "scrypt":
            return False
        obtido = _derivar(senha, bytes.fromhex(sal), int(n), int(r), int(p))
    except ValueError:
        return False
    return hmac.compare_digest(obtido, bytes.fromhex(esperado))


@lru_cache
def hash_de_ninguem() -> str:
    # Login inexistente também paga o scrypt: o tempo da resposta não revela quem tem conta.
    return _gerar_hash(secrets.token_urlsafe(16))


def hash_do_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def normalizar_login(login: str) -> str:
    return login.strip().lower()


async def buscar_usuario(sessao: AsyncSession, login: str) -> UsuarioModelo | None:
    consulta = select(UsuarioModelo).where(UsuarioModelo.login == normalizar_login(login))
    return (await sessao.execute(consulta)).scalar_one_or_none()


async def gravar_usuario(
    sessao: AsyncSession,
    *,
    login: str,
    nome: str,
    perfil: Perfil,
    senha: str,
    demonstracao: bool = False,
) -> UsuarioModelo:
    """Cria o usuário ou, se o login já existe, troca nome, perfil e senha e o reativa."""
    usuario = await buscar_usuario(sessao, login)
    if usuario is None:
        usuario = UsuarioModelo(login=normalizar_login(login))
        sessao.add(usuario)
    usuario.nome = nome
    usuario.perfil = perfil
    usuario.senha_hash = await gerar_hash_senha(senha)
    usuario.ativo = True
    usuario.troca_senha_pendente = False
    usuario.demonstracao = demonstracao
    await sessao.commit()
    return usuario


async def entrar(sessao: AsyncSession, login: str, senha: str) -> tuple[str, SessaoModelo] | None:
    """Devolve (token, sessão) ou None. Nunca diz se o erro foi no login ou na senha."""
    # Conta por login, exista ou não: a trava também não revela quem tem conta.
    chave = f"login:{normalizar_login(login)}"
    await limites.tentar(sessao, chave)
    usuario = await buscar_usuario(sessao, login)
    armazenado = usuario.senha_hash if usuario else await asyncio.to_thread(hash_de_ninguem)
    confere = await senha_confere(senha, armazenado)
    if usuario is None or not usuario.ativo or not confere:
        return None
    await limites.limpar(sessao, chave)
    return await _abrir_sessao(sessao, usuario)


async def _abrir_sessao(sessao: AsyncSession, usuario: UsuarioModelo) -> tuple[str, SessaoModelo]:
    usuario.ultimo_acesso_em = datetime.now(UTC)
    token = secrets.token_urlsafe(32)
    aberta = SessaoModelo(
        usuario=usuario,
        token_hash=hash_do_token(token),
        expira_em=datetime.now(UTC) + DURACAO_SESSAO,
    )
    sessao.add(aberta)
    await sessao.commit()
    return token, aberta


class SoDemonstracao(Exception):
    """Só conta de demonstração troca de perfil sem novo login."""


class SemContaDeDemonstracao(Exception):
    """Não há conta de demonstração ativa com o perfil pedido."""


async def trocar_para_demonstracao(
    sessao: AsyncSession, usuario: UsuarioModelo, token: str, perfil: Perfil
) -> tuple[str, SessaoModelo]:
    """Encerra a sessão atual e abre uma na conta de demonstração do perfil: cada ação continua
    registrada com o usuário e o perfil que a fizeram."""
    if not usuario.demonstracao:
        raise SoDemonstracao
    consulta = select(UsuarioModelo).where(
        UsuarioModelo.perfil == perfil,
        UsuarioModelo.demonstracao.is_(True),
        UsuarioModelo.ativo.is_(True),
    )
    destino = (await sessao.execute(consulta.limit(1))).scalar_one_or_none()
    if destino is None:
        raise SemContaDeDemonstracao
    await sessao.execute(
        update(SessaoModelo)
        .where(SessaoModelo.token_hash == hash_do_token(token))
        .values(encerrada_em=datetime.now(UTC))
    )
    return await _abrir_sessao(sessao, destino)


async def usuario_do_token(sessao: AsyncSession, token: str) -> UsuarioModelo | None:
    consulta = (
        select(UsuarioModelo)
        .join(SessaoModelo, SessaoModelo.usuario_id == UsuarioModelo.id)
        .where(
            SessaoModelo.token_hash == hash_do_token(token),
            SessaoModelo.encerrada_em.is_(None),
            SessaoModelo.expira_em > datetime.now(UTC),
            UsuarioModelo.ativo.is_(True),
        )
    )
    return (await sessao.execute(consulta)).scalar_one_or_none()


# Sem 0/O, 1/I/L: o admin dita a senha temporária para a pessoa. 16 símbolos de 31: ~79 bits.
_ALFABETO_SENHA = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def gerar_senha_temporaria() -> str:
    simbolos = "".join(secrets.choice(_ALFABETO_SENHA) for _ in range(16))
    return "-".join(simbolos[i : i + 4] for i in range(0, 16, 4))


async def encerrar_sessoes(
    sessao: AsyncSession, usuario: UsuarioModelo, exceto_token: str | None = None
) -> None:
    condicoes = [SessaoModelo.usuario_id == usuario.id, SessaoModelo.encerrada_em.is_(None)]
    if exceto_token is not None:
        condicoes.append(SessaoModelo.token_hash != hash_do_token(exceto_token))
    await sessao.execute(
        update(SessaoModelo).where(*condicoes).values(encerrada_em=datetime.now(UTC))
    )


async def renomear(sessao: AsyncSession, usuario: UsuarioModelo, nome: str) -> UsuarioModelo:
    usuario.nome = nome.strip()
    await sessao.commit()
    return usuario


class SenhaAtualErrada(Exception):
    pass


async def trocar_senha(
    sessao: AsyncSession, usuario: UsuarioModelo, *, atual: str, nova: str, token: str
) -> None:
    """Troca a própria senha e encerra as outras sessões; a desta requisição continua."""
    chave = f"senha:{usuario.login}"
    await limites.tentar(sessao, chave)
    if not await senha_confere(atual, usuario.senha_hash):
        raise SenhaAtualErrada
    await limites.limpar(sessao, chave)
    usuario.senha_hash = await gerar_hash_senha(nova)
    usuario.troca_senha_pendente = False
    await encerrar_sessoes(sessao, usuario, exceto_token=token)
    await sessao.commit()


async def sair(sessao: AsyncSession, token: str) -> None:
    await sessao.execute(
        update(SessaoModelo)
        .where(SessaoModelo.token_hash == hash_do_token(token), SessaoModelo.encerrada_em.is_(None))
        .values(encerrada_em=datetime.now(UTC))
    )
    await sessao.commit()

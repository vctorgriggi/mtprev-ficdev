"""Originais preservados (RF02), endereçados por sha256. Trocar por S3 = nova implementação."""

import hashlib
from pathlib import Path
from typing import Protocol

from plataforma.config import configuracao


class Armazenamento(Protocol):
    def salvar(self, conteudo: bytes) -> str: ...
    def ler(self, sha256: str) -> bytes: ...
    def existe(self, sha256: str) -> bool: ...


class ArmazenamentoLocal:
    def __init__(self, raiz: Path) -> None:
        self.raiz = raiz

    def _caminho(self, sha256: str) -> Path:
        if len(sha256) != 64 or not all(c in "0123456789abcdef" for c in sha256):
            raise ValueError("sha256 inválido")
        return self.raiz / sha256[:2] / sha256[2:4] / sha256

    def salvar(self, conteudo: bytes) -> str:
        sha256 = hashlib.sha256(conteudo).hexdigest()
        destino = self._caminho(sha256)
        if not destino.exists():
            destino.parent.mkdir(parents=True, exist_ok=True)
            temporario = destino.with_suffix(".parcial")
            temporario.write_bytes(conteudo)
            temporario.replace(destino)
        return sha256

    def ler(self, sha256: str) -> bytes:
        return self._caminho(sha256).read_bytes()

    def existe(self, sha256: str) -> bool:
        return self._caminho(sha256).exists()


def dos_anexos() -> ArmazenamentoLocal:
    """Onde a API grava e o worker lê os anexos dos pedidos."""
    return ArmazenamentoLocal(configuracao().arquivos_dir / "anexos")

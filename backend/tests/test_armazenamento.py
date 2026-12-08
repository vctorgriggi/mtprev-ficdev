import hashlib
from pathlib import Path

import pytest

from plataforma.armazenamento import ArmazenamentoLocal


def test_salvar_e_idempotente_e_enderecado_por_hash(tmp_path: Path) -> None:
    armazenamento = ArmazenamentoLocal(tmp_path)
    sha = armazenamento.salvar(b"conteudo")
    assert sha == hashlib.sha256(b"conteudo").hexdigest()
    assert armazenamento.salvar(b"conteudo") == sha
    assert armazenamento.ler(sha) == b"conteudo"
    assert len([p for p in tmp_path.rglob("*") if p.is_file()]) == 1


def test_hash_malformado_nao_vira_caminho(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        ArmazenamentoLocal(tmp_path).ler("../../etc/passwd")

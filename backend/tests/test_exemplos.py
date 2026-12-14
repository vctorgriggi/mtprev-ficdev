import json

import pytest
from pydantic import TypeAdapter
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma import exemplos
from plataforma.api.esquemas import SolicitacaoDetalhe
from plataforma.auditoria.esquemas import EventoAuditoria
from plataforma.config import configuracao
from plataforma.indicadores import consultas
from plataforma.indicadores.esquemas import Quadro
from plataforma.relatorios.esquemas import Relatorio

PASTA = configuracao().avaliacao_dir.parent / "exemplos"


def _ler(nome: str) -> str:
    return (PASTA / nome).read_text(encoding="utf-8")


def test_exemplos_versionados_seguem_os_contratos_de_hoje() -> None:
    # Contrato que muda sem regerar os exemplos (`python -m plataforma.exemplos`) falha aqui.
    for nome in exemplos.PEDIDOS:
        SolicitacaoDetalhe.model_validate_json(_ler(f"{nome}.json"))
    Relatorio.model_validate_json(_ler("relatorio-aprovado.json"))
    quadros = TypeAdapter(list[Quadro]).validate_json(_ler("dashboard.json"))
    assert [q.nome for q in quadros] == [q.nome for q in consultas.catalogo()]
    for nome in [*exemplos.PEDIDOS, "relatorio-aprovado"]:
        linhas = _ler(f"{nome}.auditoria.jsonl").splitlines()
        assert linhas, nome
        for linha in linhas:
            EventoAuditoria.model_validate(json.loads(linha))


async def test_base_sem_pedido_decidido_diz_o_que_rodar(sessao: AsyncSession) -> None:
    with pytest.raises(exemplos.SemExemplo, match="fila_demo"):
        await exemplos.gerar(sessao)

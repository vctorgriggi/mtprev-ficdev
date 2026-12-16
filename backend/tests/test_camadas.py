"""Bronze → silver → gold com o conjunto de exemplo, contra o Postgres de teste."""

from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.camadas import bronze, silver
from plataforma.camadas.__main__ import contar
from plataforma.camadas.conjuntos import CONJUNTOS
from plataforma.persistencia.modelos import (
    AtendimentoSilverModelo,
    LoteBronzeModelo,
    RegistroBronzeModelo,
    RejeitadoModelo,
)

ATENDIMENTOS = CONJUNTOS["atendimentos"]
EXEMPLO = Path(__file__).parent / "dados" / "atendimentos.jsonl"


async def _carregar(sessao: AsyncSession, conteudo: bytes, origem: str = "a.jsonl") -> bronze.Carga:
    return await bronze.carregar(sessao, ATENDIMENTOS, origem, conteudo)


async def _rejeicoes(sessao: AsyncSession) -> dict[int, str]:
    """Linha do arquivo → motivo."""
    linhas = await sessao.execute(
        select(RegistroBronzeModelo.linha, RejeitadoModelo.motivo).join(
            RejeitadoModelo, RejeitadoModelo.registro_id == RegistroBronzeModelo.id
        )
    )
    return dict(linhas.all())


async def test_bronze_quebra_so_no_fim_de_linha_e_ignora_o_bom(sessao: AsyncSession) -> None:
    valido = (
        '{"identificador": "ATD-2026-000001", "data": "2026-01-05", "canal": "presencial", '
        '"assunto": "ctc"}'
    )
    # U+2028 é texto válido dentro de uma string JSON, não fim de registro.
    separador = '{"identificador": "ATD-2026-000002", "assunto": "a\u2028b"}'
    conteudo = "\ufeff".encode() + f"{valido}\r\n{separador}\n".encode()
    carga = await _carregar(sessao, conteudo)
    assert carga.registros == 2
    guardados = (
        await sessao.scalars(select(RegistroBronzeModelo.conteudo).order_by("linha"))
    ).all()
    assert guardados == [valido, separador]
    assert await silver.refinar(sessao, ATENDIMENTOS) == silver.Refino(aceitos=1, rejeitados=1)


async def test_bronze_guarda_cada_linha_como_chegou_e_nao_repete_o_arquivo(
    sessao: AsyncSession,
) -> None:
    conteudo = EXEMPLO.read_bytes()
    primeira = await _carregar(sessao, conteudo)
    # Linha em branco não é registro; a numeração continua sendo a do arquivo.
    assert (primeira.novo, primeira.registros) == (True, 13)
    linhas = (await sessao.scalars(select(RegistroBronzeModelo.linha))).all()
    assert 8 not in linhas and max(linhas) == 14
    ultima = await sessao.scalar(
        select(RegistroBronzeModelo.conteudo).where(RegistroBronzeModelo.linha == 14)
    )
    assert ultima == '{"identificador": "ATD-2026-000012", "data": "2026-08-10"'

    # O mesmo conteúdo com outro nome é o mesmo lote.
    de_novo = await _carregar(sessao, conteudo, origem="copia.jsonl")
    assert (de_novo.novo, de_novo.lote_id) == (False, primeira.lote_id)
    assert await sessao.scalar(select(func.count()).select_from(LoteBronzeModelo)) == 1
    assert await sessao.scalar(select(func.count()).select_from(RegistroBronzeModelo)) == 13


async def test_bronze_e_so_acrescimo(sessao: AsyncSession) -> None:
    await _carregar(sessao, EXEMPLO.read_bytes())
    for comando in ("UPDATE bronze.registros SET conteudo = '{}'", "DELETE FROM bronze.lotes"):
        with pytest.raises(DBAPIError, match="bronze é só acréscimo"):
            await sessao.execute(text(comando))
        await sessao.rollback()


async def test_silver_aceita_o_contrato_e_poe_o_resto_em_quarentena(
    sessao: AsyncSession,
) -> None:
    await _carregar(sessao, EXEMPLO.read_bytes())
    refino = await silver.refinar(sessao, ATENDIMENTOS, tamanho=4)
    assert (refino.aceitos, refino.rejeitados) == (7, 6)

    rejeicoes = await _rejeicoes(sessao)
    assert set(rejeicoes) == {9, 10, 11, 12, 13, 14}
    assert "meio_digital é obrigatório no canal digital" in rejeicoes[9]
    assert rejeicoes[10].startswith("canal:")
    assert rejeicoes[11] == "data: Field required"
    assert rejeicoes[12] == "cpf: Extra inputs are not permitted"
    assert "12345678900" not in rejeicoes[12]
    assert "registro:" in rejeicoes[14] and "JSON" in rejeicoes[14]

    # O duplicado aponta o registro que chegou antes com a mesma chave.
    primeiro = await sessao.scalar(
        select(AtendimentoSilverModelo.registro_id).where(
            AtendimentoSilverModelo.identificador == "ATD-2026-000001"
        )
    )
    assert rejeicoes[13] == (
        f"duplicado: identificador ATD-2026-000001 já veio no registro {primeiro}"
    )

    # Ausência fica explícita: None, não um valor inventado.
    sem_desfecho = await sessao.scalar(
        select(AtendimentoSilverModelo).where(
            AtendimentoSilverModelo.identificador == "ATD-2026-000004"
        )
    )
    assert sem_desfecho is not None
    assert (sem_desfecho.resolvido, sem_desfecho.avaliacao) == (None, None)


async def test_refinar_de_novo_so_processa_o_que_chegou_depois(sessao: AsyncSession) -> None:
    await _carregar(sessao, EXEMPLO.read_bytes())
    await silver.refinar(sessao, ATENDIMENTOS)
    assert await silver.refinar(sessao, ATENDIMENTOS) == silver.Refino(aceitos=0, rejeitados=0)

    novo = (
        b'{"identificador": "ATD-2026-000002", "data": "2026-09-01", "canal": "telefone", '
        b'"assunto": "ctc"}\n'
        b'{"identificador": "ATD-2026-000013", "data": "2026-09-01", "canal": "telefone", '
        b'"assunto": "ctc"}\n'
    )
    await _carregar(sessao, novo, origem="setembro.jsonl")
    assert await silver.refinar(sessao, ATENDIMENTOS) == silver.Refino(aceitos=1, rejeitados=1)
    pendentes = await sessao.scalar(
        select(func.count()).select_from(silver.pendentes(ATENDIMENTOS).subquery())
    )
    assert pendentes == 0


async def test_gold_explicita_os_denominadores(sessao: AsyncSession) -> None:
    await _carregar(sessao, EXEMPLO.read_bytes())
    await silver.refinar(sessao, ATENDIMENTOS)
    linhas = (
        await sessao.execute(
            text(
                "SELECT to_char(mes, 'YYYY-MM'), canal, atendimentos, com_resolucao_informada, "
                "resolvidos, taxa_resolucao, avaliados, satisfeitos, taxa_satisfacao "
                "FROM gold.atendimentos_mensais ORDER BY 1, 2"
            )
        )
    ).all()
    d = Decimal
    assert [tuple(linha) for linha in linhas] == [
        ("2026-07", "digital", 1, 1, 1, d("1.0000"), 1, 0, d("0.0000")),
        # Quatro atendimentos, mas só três informam o desfecho e dois foram avaliados.
        ("2026-07", "presencial", 4, 3, 2, d("0.6667"), 2, 1, d("0.5000")),
        ("2026-07", "telefone", 1, 1, 1, d("1.0000"), 1, 1, d("1.0000")),
        # Ninguém avaliou: a taxa fica nula, não zero.
        ("2026-08", "digital", 1, 1, 1, d("1.0000"), 0, 0, None),
    ]


async def test_conferencia_reprova_bronze_vazia_e_registro_sem_destino(
    sessao: AsyncSession,
) -> None:
    assert not (await contar(sessao, ATENDIMENTOS)).confere

    await _carregar(sessao, EXEMPLO.read_bytes())
    antes = await contar(sessao, ATENDIMENTOS)
    assert antes.pendentes == antes.recebidos > 0
    assert not antes.confere

    await silver.refinar(sessao, ATENDIMENTOS)
    depois = await contar(sessao, ATENDIMENTOS)
    assert depois.rejeitados > 0
    assert depois.confere

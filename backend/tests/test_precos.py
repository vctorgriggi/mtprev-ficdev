from decimal import Decimal

from plataforma.agente.contratos import Metricas
from plataforma.agente.precos import custo_usd


def _metricas(modelo: str, entrada: int, cache: int, saida: int) -> Metricas:
    return Metricas(
        modelo=modelo, esforco=None, duracao_s=1, tokens_entrada=entrada,
        tokens_cache=cache, tokens_saida=saida, tokens_raciocinio=0, versao_prompt="v",
    )  # fmt: skip


def test_cache_custa_menos_e_as_chamadas_se_somam() -> None:
    # gpt-6-luna, por 1M de tokens: 0,10 entrada, 0,01 em cache, 0,50 saída.
    # (600·0,10 + 400·0,01 + 200·0,50) + (500·0,10 + 100·0,50) = 264 → US$ 0,000264.
    chamadas = [_metricas("gpt-6-luna", 1000, 400, 200), _metricas("gpt-6-luna", 500, 0, 100)]
    assert custo_usd(chamadas) == Decimal("0.000264")


def test_modelo_fora_da_tabela_nao_vira_custo_menor() -> None:
    chamadas = [_metricas("gpt-6-luna", 1000, 0, 0), _metricas("modelo-novo", 1000, 0, 0)]
    assert custo_usd(chamadas) is None
    assert custo_usd([]) is None

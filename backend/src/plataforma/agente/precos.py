"""O preço das chamadas ao modelo, para a trilha de auditoria e a comparação de modelos."""

from collections.abc import Iterable
from decimal import Decimal

from plataforma.agente.contratos import Metricas

# US$ por 1M de tokens (entrada, entrada em cache, saída), tabela Standard de
# https://developers.openai.com/api/docs/pricing, consultada em 2026-12-08.
PRECOS: dict[str, tuple[float, float, float]] = {
    "gpt-5.6-luna": (0.20, 0.02, 1.20),
    "gpt-5.6-terra": (2.00, 0.20, 12.00),
    "gpt-5.6-sol": (5.00, 0.50, 30.00),
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6-sol": (2.00, 0.20, 10.00),
    "gpt-6.1-terra": (1.00, 0.05, 5.00),
    "gpt-6.1-sol": (2.00, 0.10, 10.00),
    "gpt-6.2-sol": (2.00, 0.10, 10.00),
    "gpt-5.4-mini": (0.75, 0.075, 4.50),
}


def custo_usd(metricas: Iterable[Metricas]) -> Decimal | None:
    """Soma das chamadas; None se alguma usou modelo fora da tabela, em vez de um custo menor
    que o real."""
    total = 0.0
    contou = False
    for m in metricas:
        preco = PRECOS.get(m.modelo)
        if preco is None:
            return None
        entrada, cache, saida = preco
        sem_cache = m.tokens_entrada - m.tokens_cache
        total += sem_cache * entrada + m.tokens_cache * cache + m.tokens_saida * saida
        contou = True
    return round(Decimal(total) / 1_000_000, 6) if contou else None

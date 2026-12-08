"""Camadas de dados: bronze guarda o que chegou, silver o que passou pelo contrato, gold os
indicadores. Valem para os dados que alimentam dashboard e relatório; a base operacional (pedidos,
estados, revisão) é transacional e fica fora delas."""

from enum import StrEnum

BRONZE = "bronze"
SILVER = "silver"
GOLD = "gold"
CAMADAS = (BRONZE, SILVER, GOLD)


class FormatoBruto(StrEnum):
    """Como ler o texto de um registro bronze."""

    JSONL = "jsonl"  # um objeto JSON por linha

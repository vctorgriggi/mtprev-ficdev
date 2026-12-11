import random
from collections.abc import Mapping


def sortear[K](rng: random.Random, pesos: Mapping[K, float]) -> K:
    """Uma chave, com a chance proporcional ao peso: pesos são contagens, sem normalizar."""
    return rng.choices(list(pesos), weights=list(pesos.values()))[0]


def escalar(n: int, escala: float) -> int:
    return round(n * escala)

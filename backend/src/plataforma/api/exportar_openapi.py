"""Gera backend/openapi.json, de onde o front tira os tipos (openapi-typescript)."""

import json
from pathlib import Path

from plataforma.api.app import criar_app

DESTINO = Path(__file__).resolve().parents[3] / "openapi.json"


def gerar() -> str:
    return json.dumps(criar_app(ciclo=False).openapi(), ensure_ascii=False, indent=2) + "\n"


if __name__ == "__main__":
    DESTINO.write_text(gerar(), encoding="utf-8")
    print(f"escrito {DESTINO}")

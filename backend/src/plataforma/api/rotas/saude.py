from fastapi import APIRouter

roteador = APIRouter(tags=["saude"])


@roteador.get("/saude")
async def saude() -> dict[str, str]:
    return {"situacao": "ok"}

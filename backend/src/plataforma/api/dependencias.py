from typing import cast

from fastapi import Request

from plataforma.api.fila import Fila


def obter_fila(request: Request) -> Fila:
    return cast(Fila, request.app.state.fila)

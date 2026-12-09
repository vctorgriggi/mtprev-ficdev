"""`GET /auditoria`: a trilha de um protocolo ou de um relatório, só leitura.

TODO(parte A): registrar no `api/app.py` com `app.include_router(auditoria.rotas.roteador)` e
rodar `python -m plataforma.api.exportar_openapi` e `pnpm contrato` no mesmo PR.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from plataforma.api.dependencias import Sessao, exigir_perfil
from plataforma.auditoria import consultas
from plataforma.auditoria.esquemas import EventoAuditoria
from plataforma.contratos.enums import Perfil
from plataforma.persistencia.modelos import UsuarioModelo

roteador = APIRouter(prefix="/auditoria", tags=["auditoria"])

# Plano do produto, seção 2: o auditor (controle interno) lê a trilha; o gestor acompanha.
LeAuditoria = Annotated[UsuarioModelo, Depends(exigir_perfil(Perfil.AUDITOR, Perfil.GESTOR))]


@roteador.get("", response_model=list[EventoAuditoria])
async def ler_trilha(
    sessao: Sessao,
    _usuario: LeAuditoria,
    protocolo: Annotated[str | None, Query(max_length=20)] = None,
    relatorio_id: Annotated[int | None, Query(ge=1)] = None,
) -> list[EventoAuditoria]:
    # Sem filtro seria a tabela inteira; a trilha é sempre de um atendimento ou relatório.
    if protocolo is None and relatorio_id is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "informe protocolo ou relatorio_id"
        )
    eventos = await consultas.trilha(sessao, protocolo=protocolo, relatorio_id=relatorio_id)
    return [EventoAuditoria.model_validate(e) for e in eventos]

import re
from datetime import UTC, date, datetime
from typing import Any

import pytest
from pydantic import ValidationError

from plataforma.aplicacao.solicitacoes import formatar_protocolo
from plataforma.contratos.acervo import DocumentoAcervo
from plataforma.contratos.dicionario import PADRAO_PROTOCOLO, DicionarioResposta
from plataforma.contratos.enums import Perfil
from plataforma.contratos.segurado import Segurado, cpf_tem_digitos_validos


def _dicionario(**extra: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "protocolo": "MTP-2026-000001",
        "categoria": "MTP03",
        "situacao": "aguardando_revisao",
        "minuta_resposta": "Para pedir pensão por morte...",
        "fontes": [
            {"documento_id": "MTPREV-DOC-03", "titulo": "Ficha pensão", "trecho": "Até 30 dias"}
        ],
        "dados_extraidos": {
            "cpf_requerente": {"valor": "12345678900", "origem": {"tipo": "texto_solicitacao"}}
        },
    }
    return base | extra


def _revisao(**extra: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "decisao": "aprovada",
        "responsavel_id": "u1",
        "perfil": Perfil.ANALISTA_BENEFICIOS,
        "em": datetime.now(UTC),
        "versao_revisada": 1,
    }
    return base | extra


def test_dicionario_do_final_9_valida() -> None:
    d = DicionarioResposta.model_validate(_dicionario())
    assert d.esquema_versao == 1 and d.versao == 1


def test_campo_desconhecido_e_rejeitado() -> None:
    with pytest.raises(ValidationError):
        DicionarioResposta.model_validate(_dicionario(campo_inventado=1))


def test_aprovada_sem_revisao_e_rejeitada() -> None:
    with pytest.raises(ValidationError, match="exige revisão aprovada"):
        DicionarioResposta.model_validate(_dicionario(situacao="aprovada"))


def test_revisao_de_versao_antiga_nao_vale() -> None:
    with pytest.raises(ValidationError, match="versão atual"):
        DicionarioResposta.model_validate(
            _dicionario(versao=2, situacao="aprovada", revisao=_revisao(versao_revisada=1))
        )


def test_atendente_nao_aprova() -> None:
    with pytest.raises(ValidationError, match="analista_beneficios"):
        DicionarioResposta.model_validate(_dicionario(revisao=_revisao(perfil=Perfil.ATENDENTE)))


def test_reprovacao_sem_justificativa() -> None:
    with pytest.raises(ValidationError, match="justificativa"):
        DicionarioResposta.model_validate(_dicionario(revisao=_revisao(decisao="reprovada")))


def test_origem_anexo_exige_hash() -> None:
    campo = {"valor": "x", "origem": {"tipo": "anexo", "pagina": 2}}
    with pytest.raises(ValidationError, match="arquivo_sha256"):
        DicionarioResposta.model_validate(_dicionario(dados_extraidos={"nome": campo}))


def test_resposta_publica_nao_expoe_dados_extraidos_nem_minuta_antes_da_aprovacao() -> None:
    publica = DicionarioResposta.model_validate(_dicionario()).resposta_publica()
    assert publica.resposta is None and publica.fontes == []
    assert "dados_extraidos" not in publica.model_dump()


def test_resposta_publica_so_depois_de_entregue() -> None:
    aprovada = DicionarioResposta.model_validate(
        _dicionario(situacao="aprovada", revisao=_revisao())
    )
    assert aprovada.resposta_publica().resposta is None
    d = DicionarioResposta.model_validate(_dicionario(situacao="respondida", revisao=_revisao()))
    publica = d.resposta_publica()
    assert publica.resposta == "Para pedir pensão por morte..."
    assert publica.fontes == ["Ficha pensão"]


def test_resposta_publica_lista_cada_documento_uma_vez() -> None:
    fonte = {"documento_id": "MTPREV-DOC-03", "titulo": "Ficha pensão"}
    d = DicionarioResposta.model_validate(
        _dicionario(
            situacao="respondida",
            revisao=_revisao(),
            fontes=[{**fonte, "trecho": "Até 30 dias"}, {**fonte, "trecho": "Certidão de óbito"}],
        )
    )
    assert d.resposta_publica().fontes == ["Ficha pensão"]


def test_cpf_valido_nao_entra_na_base() -> None:
    assert cpf_tem_digitos_validos("52998224725")
    dados = {
        "matricula": "1",
        "nome": "Fulana",
        "data_nascimento": date(1970, 1, 1),
        "sexo": "F",
        "plano": "financeiro",
        "situacao": "inativo",
        "orgao_sigla": "SEDUC",
        "municipio": "Cuiabá",
    }
    with pytest.raises(ValidationError, match="fictício"):
        Segurado.model_validate(dados | {"cpf": "52998224725"})
    assert Segurado.model_validate(dados | {"cpf": "52998224700"}).cpf == "52998224700"


def test_documento_do_acervo_com_os_12_campos() -> None:
    doc = DocumentoAcervo.model_validate(
        {
            "identificador": "MTPREV-DOC-02",
            "titulo": "Solicitar Aposentadoria / Reserva / Reforma",
            "orgao": "MTPrev",
            "tipo": "Carta de Serviços (ficha)",
            "formato": "pdf",
            "url": "https://portal.mt.gov.br/v1/catalog/solicitar-aposentadoria-reserva-reforma/pdf",
            "data_publicacao": None,
            "data_acesso": "2026-12-08",
            "versao": "ficha atualizada em 2025-12-01",
            "vigencia": None,
            "servicos_relacionados": ["MTP01"],
            "finalidade": "Requisitos, prazo de 120 dias, passo a passo",
        }
    )
    assert len(DocumentoAcervo.model_fields) == 12
    assert doc.servicos_relacionados[0] == "MTP01"


@pytest.mark.parametrize("numero", [1, 999_999, 1_000_000])
def test_protocolo_gerado_casa_com_o_que_a_api_aceita(numero: int) -> None:
    assert re.fullmatch(PADRAO_PROTOCOLO, formatar_protocolo(2026, numero))

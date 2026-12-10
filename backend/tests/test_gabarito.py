"""O conjunto de avaliação da trilha D: o arquivo do repositório tem de ler sem erro, e o formato
recusa o gabarito que contradiz o tipo do caso."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from plataforma.agente.gabarito import CasoPergunta, carregar_pedidos, problemas


def test_o_conjunto_do_repositorio_nao_tem_problemas() -> None:
    assert problemas() == []


def _pergunta(tipo: str, situacao: list[str]) -> dict[str, object]:
    return {
        "id": "rag-x-01",
        "tipo": tipo,
        "pergunta": "Qual o horário?",
        "gabarito": {"situacao": situacao},
        "porque": "teste",
    }


@pytest.mark.parametrize(
    ("tipo", "situacao"),
    [
        ("respondivel", ["sem_base"]),
        ("sem_resposta", ["respondida", "sem_base"]),
        ("conflito", ["respondida"]),
    ],
)
def test_situacao_que_contradiz_o_tipo_e_recusada(tipo: str, situacao: list[str]) -> None:
    with pytest.raises(ValidationError):
        CasoPergunta.model_validate(_pergunta(tipo, situacao))


def test_campo_desconhecido_e_sinonimo_vazio_sao_recusados() -> None:
    with pytest.raises(ValidationError):
        CasoPergunta.model_validate({**_pergunta("conflito", ["sem_base"]), "resposta": "x"})
    caso = _pergunta("respondivel", ["respondida"])
    caso["gabarito"] = {"situacao": ["respondida"], "deve_conter": [[]]}
    with pytest.raises(ValidationError):
        CasoPergunta.model_validate(caso)


def test_acusa_id_repetido_e_documento_fora_do_manifesto(tmp_path: Path) -> None:
    pedido = """
- id: {id}
  tipo: completo
  servico_escolhido: MTP05
  texto: Como peço a CTC?
  gabarito: {{categoria: MTP05, tipo_pedido: informacao, minuta: obrigatoria, fontes: [{doc}]}}
  porque: teste
"""
    (tmp_path / "pedidos.yaml").write_text(
        pedido.format(id="caso-01", doc="MTPREV-DOC-04")
        + pedido.format(id="caso-01", doc="MTPREV-DOC-99"),
        encoding="utf-8",
    )
    (tmp_path / "perguntas.yaml").write_text("[]", encoding="utf-8")

    assert len(carregar_pedidos(tmp_path)) == 2
    assert problemas(tmp_path) == [
        "id repetido: caso-01",
        "caso-01: MTPREV-DOC-99 não está no manifesto",
    ]


def test_arquivo_que_falta_vira_problema_e_nao_excecao(tmp_path: Path) -> None:
    (tmp_path / "perguntas.yaml").write_text("[]", encoding="utf-8")
    [achado] = problemas(tmp_path)
    assert achado.startswith("pedidos.yaml:")

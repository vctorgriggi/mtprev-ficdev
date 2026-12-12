"""Prazo da Carta de Serviços em dias corridos, lido do catálogo, para o quadro de tempo."""

import re

from plataforma.contratos.servico import ServicoCatalogo

# Só o prazo único em dias corridos vira número. "Até 30 dias." não diz se corridos ou úteis, e o
# da CTC muda conforme quem pede: contá-los inventaria a regra.
_DIAS_CORRIDOS = re.compile(r"^(?:até )?(\d+) dias corridos$", re.IGNORECASE)


def prazos_em_dias(servicos: list[ServicoCatalogo]) -> dict[str, int]:
    prazos = {}
    for s in servicos:
        achado = _DIAS_CORRIDOS.match((s.prazo or "").strip())
        if achado:
            prazos[s.codigo.value] = int(achado.group(1))
    return prazos

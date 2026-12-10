"""Por onde um relatório gerencial pode andar (RF09). O código decide; o modelo só redige.

gerar ──► em_revisao ──► aprovado (visível ao gestor)
             │  ▲
             │  └── editar (nova versão humana)
             ├──► em_correcao ──► regerar com a observação, ou editar ──► em_revisao
             └──► reprovado   ──► regerar do zero                     ──► em_revisao
"""

from plataforma.contratos.enums import DecisaoRelatorio, SituacaoRelatorio

S = SituacaoRelatorio

TRANSICOES: dict[SituacaoRelatorio, frozenset[SituacaoRelatorio]] = {
    S.EM_REVISAO: frozenset({S.APROVADO, S.REPROVADO, S.EM_CORRECAO}),
    S.EM_CORRECAO: frozenset({S.EM_REVISAO}),
    S.REPROVADO: frozenset({S.EM_REVISAO}),
    # Aprovado é final: corrigir um relatório publicado é gerar outro.
    S.APROVADO: frozenset(),
}

DESTINO_DA_DECISAO = {
    DecisaoRelatorio.APROVAR: S.APROVADO,
    DecisaoRelatorio.REPROVAR: S.REPROVADO,
    DecisaoRelatorio.SOLICITAR_CORRECAO: S.EM_CORRECAO,
}

# Reprovar e pedir correção sem dizer por quê não deixa o que refazer.
PEDEM_JUSTIFICATIVA = frozenset({DecisaoRelatorio.REPROVAR, DecisaoRelatorio.SOLICITAR_CORRECAO})

# Onde cada ação de quem revisa cabe.
PODE_EDITAR = frozenset({S.EM_REVISAO, S.EM_CORRECAO})
PODE_REGERAR = frozenset({S.EM_CORRECAO, S.REPROVADO})


class TransicaoInvalida(ValueError):
    pass


def validar(de: SituacaoRelatorio, para: SituacaoRelatorio) -> None:
    if para not in TRANSICOES[de]:
        raise TransicaoInvalida(f"{de} → {para} não é permitido")

"""Os quadros do dashboard (RF07): o SQL de cada um, só sobre as views da `gold`.

As views guardam contagens somáveis; aqui se soma com os filtros aplicados e só então se divide.
"""

from dataclasses import dataclass

from plataforma.indicadores.esquemas import Coluna, TipoColuna


@dataclass(frozen=True)
class DefinicaoQuadro:
    nome: str
    titulo: str
    descricao: str
    # `{onde}` recebe só trechos fixos de `consultas._onde`; os valores vão como parâmetros.
    sql: str
    colunas: tuple[tuple[str, str, TipoColuna], ...]
    denominador: str
    tratamento: str
    usa_filtros: bool = True

    def colunas_publicas(self) -> list[Coluna]:
        return [Coluna(nome=n, titulo=t, tipo=tipo) for n, t, tipo in self.colunas]


_DA_SILVER = (
    "Duplicados (mesmo identificador) e registros que falham no contrato ficam na "
    "silver.rejeitados e não entram na conta; o quadro qualidade_dos_dados os mostra."
)
_RESOLUCAO = (
    "sum(atendimentos) FILTER (WHERE situacao <> 'nao_informado')",
    "sum(atendimentos) FILTER (WHERE situacao = 'resolvido')",
)
_TAXA = "round(coalesce({num}, 0)::numeric / nullif({den}, 0), 4)"

POR_CANAL = DefinicaoQuadro(
    nome="atendimentos_por_canal",
    titulo="Atendimentos por mês e canal",
    descricao="Volume, resolução e satisfação de cada canal, mês a mês.",
    sql=f"""
        SELECT mes, canal,
            sum(atendimentos) AS atendimentos,
            coalesce({_RESOLUCAO[0]}, 0) AS com_resolucao_informada,
            coalesce({_RESOLUCAO[1]}, 0) AS resolvidos,
            {_TAXA.format(num=_RESOLUCAO[1], den=_RESOLUCAO[0])} AS taxa_resolucao,
            sum(avaliados) AS avaliados,
            sum(satisfeitos) AS satisfeitos,
            {_TAXA.format(num="sum(satisfeitos)", den="sum(avaliados)")} AS taxa_satisfacao
        FROM gold.atendimentos_agregados WHERE {{onde}}
        GROUP BY 1, 2 ORDER BY 1, 2
    """,
    colunas=(
        ("mes", "Mês", "mes"),
        ("canal", "Canal", "texto"),
        ("atendimentos", "Atendimentos", "inteiro"),
        ("com_resolucao_informada", "Com desfecho informado", "inteiro"),
        ("resolvidos", "Resolvidos", "inteiro"),
        ("taxa_resolucao", "Taxa de resolução", "taxa"),
        ("avaliados", "Avaliados", "inteiro"),
        ("satisfeitos", "Satisfeitos", "inteiro"),
        ("taxa_satisfacao", "Taxa de satisfação", "taxa"),
    ),
    denominador=(
        "taxa_resolucao = resolvidos / com_resolucao_informada; "
        "taxa_satisfacao = satisfeitos (ótimo ou bom) / avaliados."
    ),
    tratamento=f"{_DA_SILVER} Sem desfecho informado ou sem avaliação, o atendimento conta no "
    "volume e fica fora do denominador da taxa; sem denominador, a taxa é nula, não zero.",
)

POR_ASSUNTO = DefinicaoQuadro(
    nome="atendimentos_por_assunto",
    titulo="Atendimentos por assunto",
    descricao="Distribuição por categoria (assunto) e a resolução de cada uma.",
    sql=f"""
        SELECT assunto,
            sum(atendimentos) AS atendimentos,
            round(sum(atendimentos)::numeric / nullif(sum(sum(atendimentos)) OVER (), 0), 4)
                AS participacao,
            coalesce({_RESOLUCAO[0]}, 0) AS com_resolucao_informada,
            coalesce({_RESOLUCAO[1]}, 0) AS resolvidos,
            {_TAXA.format(num=_RESOLUCAO[1], den=_RESOLUCAO[0])} AS taxa_resolucao
        FROM gold.atendimentos_agregados WHERE {{onde}}
        GROUP BY 1 ORDER BY 2 DESC, 1
    """,
    colunas=(
        ("assunto", "Assunto", "texto"),
        ("atendimentos", "Atendimentos", "inteiro"),
        ("participacao", "Participação", "taxa"),
        ("com_resolucao_informada", "Com desfecho informado", "inteiro"),
        ("resolvidos", "Resolvidos", "inteiro"),
        ("taxa_resolucao", "Taxa de resolução", "taxa"),
    ),
    denominador=(
        "participacao = atendimentos do assunto / atendimentos de todos os assuntos no filtro; "
        "taxa_resolucao = resolvidos / com_resolucao_informada."
    ),
    tratamento=f"{_DA_SILVER} Ordenado do assunto mais procurado ao menos procurado.",
)

SATISFACAO = DefinicaoQuadro(
    nome="satisfacao_mensal",
    titulo="Satisfação mês a mês",
    descricao="Quantos avaliaram o atendimento e quantos o acharam ótimo ou bom.",
    sql=f"""
        SELECT mes,
            sum(atendimentos) AS atendimentos,
            sum(atendimentos) - sum(avaliados) AS sem_avaliacao,
            sum(avaliados) AS avaliados,
            sum(satisfeitos) AS satisfeitos,
            {_TAXA.format(num="sum(satisfeitos)", den="sum(avaliados)")} AS taxa_satisfacao
        FROM gold.atendimentos_agregados WHERE {{onde}}
        GROUP BY 1 ORDER BY 1
    """,
    colunas=(
        ("mes", "Mês", "mes"),
        ("atendimentos", "Atendimentos", "inteiro"),
        ("sem_avaliacao", "Sem avaliação", "inteiro"),
        ("avaliados", "Avaliados", "inteiro"),
        ("satisfeitos", "Satisfeitos", "inteiro"),
        ("taxa_satisfacao", "Taxa de satisfação", "taxa"),
    ),
    denominador="taxa_satisfacao = satisfeitos (ótimo ou bom) / avaliados.",
    tratamento=f"{_DA_SILVER} Quem não avaliou aparece em sem_avaliacao e fica fora da taxa.",
)

CANAL_DIGITAL = DefinicaoQuadro(
    nome="canal_digital",
    titulo="Participação do atendimento digital",
    descricao="Indicador do domínio: quanto do atendimento já passa por WhatsApp e e-mail.",
    sql=f"""
        SELECT mes,
            sum(atendimentos) AS atendimentos,
            coalesce(sum(atendimentos) FILTER (WHERE canal = 'digital'), 0) AS digitais,
            coalesce(sum(atendimentos) FILTER (WHERE meio_digital = 'chat_whatsapp'), 0)
                AS whatsapp,
            coalesce(sum(atendimentos) FILTER (WHERE meio_digital = 'email'), 0) AS email,
            {
        _TAXA.format(
            num="sum(atendimentos) FILTER (WHERE canal = 'digital')", den="sum(atendimentos)"
        )
    } AS participacao_digital
        FROM gold.atendimentos_agregados WHERE {{onde}}
        GROUP BY 1 ORDER BY 1
    """,
    colunas=(
        ("mes", "Mês", "mes"),
        ("atendimentos", "Atendimentos", "inteiro"),
        ("digitais", "Digitais", "inteiro"),
        ("whatsapp", "WhatsApp", "inteiro"),
        ("email", "E-mail", "inteiro"),
        ("participacao_digital", "Participação do digital", "taxa"),
    ),
    denominador="participacao_digital = digitais / atendimentos de todos os canais.",
    tratamento=f"{_DA_SILVER} O contrato exige o meio no canal digital, então "
    "digitais = whatsapp + email.",
)

QUALIDADE = DefinicaoQuadro(
    nome="qualidade_dos_dados",
    titulo="Qualidade dos dados de atendimento",
    descricao="Do recebido na bronze ao aceito na silver, e os campos que vieram vazios.",
    sql="""
        SELECT medida, quantidade, denominador,
            round(quantidade::numeric / nullif(denominador, 0), 4) AS proporcao
        FROM gold.qualidade_dos_dados WHERE conjunto = 'atendimentos'
        ORDER BY ordem
    """,
    colunas=(
        ("medida", "Medida", "texto"),
        ("quantidade", "Quantidade", "inteiro"),
        ("denominador", "Denominador", "inteiro"),
        ("proporcao", "Proporção", "taxa"),
    ),
    denominador=(
        "Etapas do refino sobre os registros recebidos; sem_resolucao_informada e "
        "sem_avaliacao sobre os aceitos."
    ),
    tratamento=(
        "Duplicado: identificador que já tinha chegado. Campo ausente: faltou campo "
        "obrigatório. Inválido: o resto (valor fora do contrato, campo a mais, JSON quebrado). "
        "Registro recusado não tem data confiável, por isso os filtros não se aplicam."
    ),
    usa_filtros=False,
)

QUADROS = {q.nome: q for q in (POR_CANAL, POR_ASSUNTO, SATISFACAO, CANAL_DIGITAL, QUALIDADE)}

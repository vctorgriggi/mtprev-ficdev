"""Os quadros do dashboard (RF07): o SQL de cada um, só sobre as views da `gold`.

As views guardam contagens somáveis; aqui se soma com os filtros aplicados e só então se divide.
"""

from dataclasses import dataclass

from plataforma.indicadores.esquemas import Coluna, ConjuntoDoQuadro, FormaQuadro, TipoColuna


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
    conjunto: ConjuntoDoQuadro = "atendimentos"
    forma: FormaQuadro = "detalhe"
    # O SQL recebe `:prazos`, o JSON {serviço: dias} dos prazos da Carta (`indicadores.prazos`).
    usa_prazos: bool = False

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

_DA_SILVER_SOLICITACOES = (
    "Protocolo repetido e registro que falha no contrato (como data de resposta em pedido não "
    "respondido) ficam na silver.rejeitados e não entram na conta. O mês é o do recebimento."
)

POR_SITUACAO = DefinicaoQuadro(
    nome="solicitacoes_por_situacao",
    titulo="Solicitações por serviço e situação",
    descricao="Quantas solicitações cada serviço recebeu e onde cada uma está hoje.",
    sql="""
        SELECT servico, situacao,
            sum(solicitacoes) AS solicitacoes,
            round(sum(solicitacoes)::numeric
                / nullif(sum(sum(solicitacoes)) OVER (PARTITION BY servico), 0), 4)
                AS participacao_no_servico
        FROM gold.solicitacoes_agregadas WHERE {onde}
        GROUP BY 1, 2 ORDER BY 1, 3 DESC, 2
    """,
    colunas=(
        ("servico", "Código", "texto"),
        ("servico_nome", "Serviço", "texto"),
        ("situacao", "Situação", "texto"),
        ("solicitacoes", "Solicitações", "inteiro"),
        ("participacao_no_servico", "Participação no serviço", "taxa"),
    ),
    denominador="participacao_no_servico = solicitações na situação / solicitações do serviço.",
    tratamento=f"{_DA_SILVER_SOLICITACOES} A situação é a de hoje: a solicitação aparece uma vez.",
    conjunto="solicitacoes",
)

MENSAIS = DefinicaoQuadro(
    nome="solicitacoes_mensais",
    titulo="Solicitações mês a mês: entrada, resposta e decisões",
    descricao=(
        "Recebidas no mês, quantas já foram respondidas, as pendentes e as decisões do revisor "
        "sobre a resposta proposta."
    ),
    sql="""
        SELECT mes,
            sum(solicitacoes) AS recebidas,
            coalesce(sum(solicitacoes) FILTER (WHERE situacao = 'respondida'), 0) AS respondidas,
            coalesce(sum(solicitacoes) FILTER (WHERE situacao <> 'respondida'), 0) AS pendentes,
            coalesce(sum(solicitacoes) FILTER (WHERE situacao = 'aguardando_complementacao'), 0)
                AS aguardando_complementacao,
            sum(aprovadas) AS aprovacoes,
            sum(reprovacoes) AS reprovacoes,
            round(sum(reprovacoes)::numeric / nullif(sum(aprovadas) + sum(reprovacoes), 0), 4)
                AS taxa_reprovacao
        FROM gold.solicitacoes_agregadas WHERE {onde}
        GROUP BY 1 ORDER BY 1
    """,
    colunas=(
        ("mes", "Mês", "mes"),
        ("recebidas", "Recebidas", "inteiro"),
        ("respondidas", "Respondidas", "inteiro"),
        ("pendentes", "Pendentes", "inteiro"),
        ("aguardando_complementacao", "Aguardando complementação", "inteiro"),
        ("aprovacoes", "Aprovações", "inteiro"),
        ("reprovacoes", "Reprovações", "inteiro"),
        ("taxa_reprovacao", "Taxa de reprovação", "taxa"),
    ),
    denominador=(
        "pendentes = recebidas no mês que ainda não foram respondidas; "
        "taxa_reprovacao = reprovações / (aprovações + reprovações), ou seja, sobre as decisões "
        "do revisor. Aprovação conta a solicitação aprovada ou respondida; reprovação conta cada "
        "minuta reprovada ou devolvida para correção."
    ),
    tratamento=f"{_DA_SILVER_SOLICITACOES} Uma solicitação reprovada e depois aprovada conta "
    "nas duas colunas; aprovar o relatório gerencial não entra aqui.",
    conjunto="solicitacoes",
)

TEMPO = DefinicaoQuadro(
    nome="tempo_de_processamento",
    titulo="Tempo até a resposta e prazo da Carta de Serviços",
    descricao=(
        "Dias corridos do recebimento à resposta, por serviço, e quantas respostas saíram dentro "
        "do prazo publicado na Carta (indicador do domínio)."
    ),
    sql="""
        WITH prazos AS (
            SELECT key AS servico, value::int AS prazo_dias
            FROM jsonb_each_text(CAST(:prazos AS jsonb))
        )
        SELECT t.servico,
            count(*) FILTER (WHERE t.dias IS NOT NULL) AS respondidas,
            count(*) FILTER (WHERE t.dias IS NULL) AS em_aberto,
            round(percentile_cont(0.5) WITHIN GROUP (ORDER BY t.dias))::int AS mediana_dias,
            round(percentile_cont(0.9) WITHIN GROUP (ORDER BY t.dias))::int AS p90_dias,
            max(p.prazo_dias) AS prazo_dias,
            CASE WHEN max(p.prazo_dias) IS NOT NULL
                THEN count(*) FILTER (WHERE t.dias <= p.prazo_dias) END AS no_prazo,
            CASE WHEN max(p.prazo_dias) IS NOT NULL
                THEN round(count(*) FILTER (WHERE t.dias <= p.prazo_dias)::numeric
                    / nullif(count(*) FILTER (WHERE t.dias IS NOT NULL), 0), 4) END
                AS taxa_no_prazo
        FROM (SELECT * FROM gold.solicitacoes_tempos WHERE {onde}) t
        LEFT JOIN prazos p ON p.servico = t.servico
        GROUP BY 1 ORDER BY 1
    """,
    colunas=(
        ("servico", "Código", "texto"),
        ("servico_nome", "Serviço", "texto"),
        ("respondidas", "Respondidas", "inteiro"),
        ("em_aberto", "Em aberto", "inteiro"),
        ("mediana_dias", "Mediana (dias)", "inteiro"),
        ("p90_dias", "90% em até (dias)", "inteiro"),
        ("prazo_dias", "Prazo da Carta (dias)", "inteiro"),
        ("no_prazo", "Respondidas no prazo", "inteiro"),
        ("taxa_no_prazo", "Taxa no prazo", "taxa"),
    ),
    denominador=(
        "mediana_dias e p90_dias sobre as respondidas; taxa_no_prazo = respondidas em até "
        "prazo_dias / respondidas."
    ),
    tratamento=f"{_DA_SILVER_SOLICITACOES} Em aberto fica fora da mediana e é contada à parte. "
    "Mediana, e não média, porque a espera por complementação alonga poucos pedidos. O prazo "
    "só vale para serviço cuja Carta diz quantos dias corridos: sem prazo assim, as colunas de "
    "prazo ficam vazias, não zero.",
    conjunto="solicitacoes",
    usa_prazos=True,
)

RESUMO_ATENDIMENTOS = DefinicaoQuadro(
    nome="resumo_atendimentos",
    titulo="Atendimento em números",
    descricao="Volume, resolução, satisfação e participação do digital no recorte.",
    sql=f"""
        SELECT
            sum(atendimentos) AS atendimentos,
            {_TAXA.format(num=_RESOLUCAO[1], den=_RESOLUCAO[0])} AS taxa_resolucao,
            {_TAXA.format(num="sum(satisfeitos)", den="sum(avaliados)")} AS taxa_satisfacao,
            {
        _TAXA.format(
            num="sum(atendimentos) FILTER (WHERE canal = 'digital')", den="sum(atendimentos)"
        )
    } AS participacao_digital
        FROM gold.atendimentos_agregados WHERE {{onde}}
        HAVING count(*) > 0
    """,
    colunas=(
        ("atendimentos", "Atendimentos", "inteiro"),
        ("taxa_resolucao", "Taxa de resolução", "taxa"),
        ("taxa_satisfacao", "Taxa de satisfação", "taxa"),
        ("participacao_digital", "Participação do digital", "taxa"),
    ),
    denominador=(
        "taxa_resolucao = resolvidos / com desfecho informado; taxa_satisfacao = satisfeitos "
        "(ótimo ou bom) / avaliados; participacao_digital = digitais / atendimentos."
    ),
    tratamento=f"{_DA_SILVER} As mesmas contas dos quadros de detalhe, sobre o recorte inteiro.",
    forma="destaque",
)

RESUMO_SOLICITACOES = DefinicaoQuadro(
    nome="resumo_solicitacoes",
    titulo="Solicitações em números",
    descricao="Entrada, pendências, decisões do revisor, tempo até a resposta e prazo da Carta.",
    sql="""
        WITH agregado AS (
            SELECT
                sum(solicitacoes) AS recebidas,
                coalesce(sum(solicitacoes) FILTER (WHERE situacao <> 'respondida'), 0)
                    AS pendentes,
                coalesce(
                    sum(solicitacoes) FILTER (WHERE situacao = 'aguardando_complementacao'), 0
                ) AS aguardando_complementacao,
                sum(aprovadas) AS aprovacoes,
                sum(reprovacoes) AS reprovacoes
            FROM gold.solicitacoes_agregadas WHERE {onde}
        ),
        prazos AS (
            SELECT key AS servico, value::int AS prazo_dias
            FROM jsonb_each_text(CAST(:prazos AS jsonb))
        ),
        tempos AS (
            SELECT
                round(percentile_cont(0.5) WITHIN GROUP (ORDER BY t.dias))::int AS mediana_dias,
                count(*) FILTER (WHERE t.dias IS NOT NULL AND p.prazo_dias IS NOT NULL)
                    AS respondidas_com_prazo,
                count(*) FILTER (WHERE t.dias <= p.prazo_dias) AS no_prazo
            FROM (SELECT * FROM gold.solicitacoes_tempos WHERE {onde}) t
            LEFT JOIN prazos p ON p.servico = t.servico
        )
        SELECT a.recebidas, a.pendentes, a.aguardando_complementacao,
            a.aprovacoes, a.reprovacoes,
            round(a.reprovacoes::numeric / nullif(a.aprovacoes + a.reprovacoes, 0), 4)
                AS taxa_reprovacao,
            t.mediana_dias, t.respondidas_com_prazo, t.no_prazo,
            round(t.no_prazo::numeric / nullif(t.respondidas_com_prazo, 0), 4) AS taxa_no_prazo
        FROM agregado a CROSS JOIN tempos t
        WHERE a.recebidas IS NOT NULL
    """,
    colunas=(
        ("recebidas", "Recebidas", "inteiro"),
        ("pendentes", "Pendentes", "inteiro"),
        ("aguardando_complementacao", "Aguardando complementação", "inteiro"),
        ("aprovacoes", "Aprovações", "inteiro"),
        ("reprovacoes", "Reprovações", "inteiro"),
        ("taxa_reprovacao", "Taxa de reprovação", "taxa"),
        ("mediana_dias", "Mediana até a resposta (dias)", "inteiro"),
        ("respondidas_com_prazo", "Respondidas com prazo na Carta", "inteiro"),
        ("no_prazo", "Respondidas no prazo", "inteiro"),
        ("taxa_no_prazo", "Taxa no prazo", "taxa"),
    ),
    denominador=(
        "taxa_reprovacao = reprovações / (aprovações + reprovações); mediana_dias sobre as "
        "respondidas; taxa_no_prazo = respondidas no prazo / respondidas de serviço cuja Carta "
        "dá o prazo em dias corridos."
    ),
    tratamento=f"{_DA_SILVER_SOLICITACOES} As mesmas contas dos quadros de detalhe, sobre o "
    "recorte inteiro; serviço sem prazo em dias corridos fica fora da taxa no prazo.",
    conjunto="solicitacoes",
    usa_prazos=True,
    forma="destaque",
)

RPPS_SEGURADOS = DefinicaoQuadro(
    nome="rpps_segurados",
    titulo="Segurados do RPPS de Mato Grosso por ano",
    descricao=(
        "Dado público real: ativos, aposentados e pensionistas do regime próprio do Estado, civis "
        "e militares, na avaliação atuarial anual (DRAA) que o Estado envia ao Ministério da "
        "Previdência. Fonte: API CADPREV."
    ),
    sql="""
        SELECT exercicio::text AS exercicio, massa,
            coalesce(sum(segurados) FILTER (WHERE grupo = 'ativos'), 0) AS ativos,
            coalesce(sum(segurados) FILTER (WHERE grupo = 'aposentados'), 0) AS aposentados,
            coalesce(sum(segurados) FILTER (WHERE grupo = 'pensionistas'), 0) AS pensionistas,
            sum(segurados) AS total,
            to_char(max(enviado_em), 'DD/MM/YYYY') AS enviado_em,
            (SELECT to_char(ultima_carga_em AT TIME ZONE 'America/Cuiaba', 'DD/MM/YYYY')
                FROM gold.versao_dos_dados WHERE conjunto = 'rpps_segurados') AS coletado_em
        FROM gold.rpps_segurados WHERE {onde}
        GROUP BY exercicio, massa ORDER BY exercicio, massa
    """,
    colunas=(
        ("exercicio", "Exercício", "texto"),
        ("massa", "Massa", "texto"),
        ("ativos", "Ativos", "inteiro"),
        ("aposentados", "Aposentados", "inteiro"),
        ("pensionistas", "Pensionistas", "inteiro"),
        ("total", "Total", "inteiro"),
        ("enviado_em", "DRAA enviado em", "texto"),
        ("coletado_em", "Coletado do CADPREV em", "texto"),
    ),
    denominador="Sem taxa: contagens de segurados por exercício e massa (civil ou militar).",
    tratamento=(
        "De cada exercício conta só o DRAA enviado por último. Militares contam uma vez: de 2025 "
        "em diante a API os repete em dois planos. Registro repetido da API e registro fora do "
        "contrato ficam na silver.rejeitados. Até 2021 havia um plano civil só; a partir de 2022 "
        "os civis se dividem em previdenciário e financeiro, somados aqui. Sexo sem ninguém no "
        "grupo vem vazio na API e conta zero."
    ),
    usa_filtros=False,
    conjunto="rpps_segurados",
)

QUADROS = {
    q.nome: q
    for q in (
        RESUMO_SOLICITACOES,
        RESUMO_ATENDIMENTOS,
        POR_CANAL,
        POR_ASSUNTO,
        SATISFACAO,
        CANAL_DIGITAL,
        QUALIDADE,
        POR_SITUACAO,
        MENSAIS,
        TEMPO,
        RPPS_SEGURADOS,
    )
}

# O relatório gerencial descreve o atendimento, num período; o conjunto real é anual e não aceita o
# filtro: misturado aos sintéticos, o texto não teria como dizer qual número é de quem.
QUADROS_DO_RELATORIO = tuple(n for n, q in QUADROS.items() if q.conjunto != "rpps_segurados")

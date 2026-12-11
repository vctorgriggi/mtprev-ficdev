"""Leitura, limpeza e validação de planilhas e dados tabulares: CSV, XLSX e JSON (RF02, RF03).

Usa:
- `csv` (`csv.reader`, `csv.DictReader`, `csv.writer`, `csv.DictWriter`) para leitura fiel com
  número exato de linha e exportação delimitada;
- `pandas` + `openpyxl` para limpeza, filtro, agrupamento (`groupby`), cálculo estatístico,
  detecção de duplicidades e valores ausentes em CSV e Excel;
- `json` para leitura, validação e normalização de metadados estruturados e catálogos.
"""

import csv
import io
import json
from collections.abc import Sequence
from typing import Any

import pandas as pd

from plataforma.ingestao.contratos import ResultadoExtracao, TabelaExtraida, TrechoExtraido

_LIMITE_TRECHOS_TABULARES = 200


def _decodificar_texto(conteudo: bytes) -> str:
    try:
        return conteudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        return conteudo.decode("cp1252", errors="strict")


def _detectar_delimitador(amostra: str) -> str:
    try:
        dialeto = csv.Sniffer().sniff(amostra[:4096], delimiters=";,|\t")
        return dialeto.delimiter
    except csv.Error:
        primeira = amostra.splitlines()[0] if amostra.splitlines() else ""
        return ";" if primeira.count(";") >= primeira.count(",") else ","


def _limpar_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Remove espaços sobrando nas colunas e valores de texto, tratando vazios como ausentes."""
    limpo = df.copy()
    limpo.columns = [str(c).strip() for c in limpo.columns]
    for coluna in limpo.columns:
        if limpo[coluna].dtype == object or str(limpo[coluna].dtype) == "string":
            limpo[coluna] = limpo[coluna].map(
                lambda v: v.strip() if isinstance(v, str) else v
            )
            limpo[coluna] = limpo[coluna].replace("", pd.NA)
    return limpo


def _analisar_qualidade_dataframe(
    df: pd.DataFrame, prefixo: str = ""
) -> tuple[dict[str, Any], list[str]]:
    """Calcula estatísticas básicas e identifica duplicidades e valores ausentes (RF03)."""
    inconsistencias: list[str] = []
    rotulo = f"{prefixo}: " if prefixo else ""
    duplicadas = int(df.duplicated().sum()) if not df.empty else 0
    ausentes_por_coluna = {
        str(col): int(qtd) for col, qtd in df.isna().sum().items() if int(qtd) > 0
    }
    if duplicadas > 0:
        inconsistencias.append(f"{rotulo}{duplicadas} linha(s) duplicada(s)")
    if ausentes_por_coluna:
        detalhes = ", ".join(f"{col}={qtd}" for col, qtd in ausentes_por_coluna.items())
        inconsistencias.append(f"{rotulo}valores ausentes em {detalhes}")

    numericas: dict[str, dict[str, float]] = {}
    for col in df.select_dtypes(include="number").columns:
        serie = df[col].dropna()
        if not serie.empty:
            numericas[str(col)] = {
                "contagem": float(serie.count()),
                "soma": round(float(serie.sum()), 4),
                "media": round(float(serie.mean()), 4),
                "minimo": round(float(serie.min()), 4),
                "maximo": round(float(serie.max()), 4),
            }

    resumo = {
        "linhas": int(len(df)),
        "colunas": [str(c) for c in df.columns],
        "duplicadas": duplicadas,
        "ausentes_por_coluna": ausentes_por_coluna,
        "estatisticas_numericas": numericas,
    }
    return resumo, inconsistencias


def agrupar_dataframe(
    df: pd.DataFrame,
    coluna_grupo: str,
    coluna_valor: str | None = None,
) -> pd.DataFrame:
    """Agrupa registros via pandas.groupby com contagem ou soma/média numérica."""
    limpo = _limpar_dataframe(df)
    if coluna_valor is None:
        return limpo.groupby(coluna_grupo, dropna=False).size().reset_index(name="contagem")
    return (
        limpo.groupby(coluna_grupo, dropna=False)[coluna_valor]
        .agg(["count", "sum", "mean"])
        .reset_index()
    )


def exportar_csv_registros(
    registros: Sequence[dict[str, Any]],
    *,
    delimitador: str = ";",
) -> str:
    """Serializa registros estruturados em CSV usando csv.DictWriter."""
    if not registros:
        return ""
    campos = list(registros[0].keys())
    saida = io.StringIO()
    escritor = csv.DictWriter(saida, fieldnames=campos, delimiter=delimitador, lineterminator="\n")
    escritor.writeheader()
    escritor.writerows(registros)
    return saida.getvalue()


def _valor_str(valor: Any) -> str:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return ""
    try:
        if bool(pd.isna(valor)):
            return ""
    except (TypeError, ValueError):
        pass
    return str(valor).strip()


def extrair_csv(
    conteudo: bytes,
    *,
    sha256: str,
    nome_original: str,
    tipo_mime: str = "text/csv",
) -> ResultadoExtracao:
    """Extrai registros de CSV com csv.DictReader (origem por linha) e análise via pandas."""
    texto = _decodificar_texto(conteudo)
    delimitador = _detectar_delimitador(texto)
    avisos: list[str] = []

    leitor_bruto = list(csv.reader(io.StringIO(texto), delimiter=delimitador))
    linhas_nao_vazias = [linha for linha in leitor_bruto if any(c.strip() for c in linha)]
    if not linhas_nao_vazias:
        return ResultadoExtracao(
            arquivo_sha256=sha256,
            nome_original=nome_original,
            tipo_mime=tipo_mime,
            formato="csv",
            sucesso=False,
            metodo="csv+pandas",
            erro="arquivo CSV vazio",
        )

    cabecalhos = [c.strip() for c in linhas_nao_vazias[0]]
    dict_reader = csv.DictReader(io.StringIO(texto), delimiter=delimitador)
    trechos: list[TrechoExtraido] = []
    linhas_tabela: list[list[str]] = []

    for numero_linha, registro in enumerate(dict_reader, start=2):
        valores = [_valor_str(registro.get(col)) for col in cabecalhos]
        if not any(valores):
            continue
        linhas_tabela.append(valores)
        if len(trechos) < _LIMITE_TRECHOS_TABULARES:
            pares = [f"{col}: {val}" for col, val in zip(cabecalhos, valores, strict=False) if val]
            if pares:
                trechos.append(
                    TrechoExtraido(
                        texto="; ".join(pares),
                        linha=numero_linha,
                        metodo="csv",
                    )
                )

    if len(linhas_tabela) > _LIMITE_TRECHOS_TABULARES:
        avisos.append(
            f"exibidos os primeiros {_LIMITE_TRECHOS_TABULARES} de {len(linhas_tabela)} registros"
        )

    df = _limpar_dataframe(pd.read_csv(io.StringIO(texto), sep=delimitador, keep_default_na=True))
    resumo, inconsistencias = _analisar_qualidade_dataframe(df)

    tabela = TabelaExtraida(
        indice=1,
        linha_inicial=1,
        cabecalhos=cabecalhos,
        linhas=linhas_tabela,
    )

    return ResultadoExtracao(
        arquivo_sha256=sha256,
        nome_original=nome_original,
        tipo_mime=tipo_mime,
        formato="csv",
        sucesso=True,
        metodo="csv+pandas",
        texto_completo="\n".join(t.texto for t in trechos),
        trechos=trechos,
        tabelas=[tabela],
        metadados={"delimitador": delimitador, **resumo},
        inconsistencias=inconsistencias,
        avisos=avisos,
    )


def extrair_xlsx(
    conteudo: bytes,
    *,
    sha256: str,
    nome_original: str,
    tipo_mime: str = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
) -> ResultadoExtracao:
    """Extrai todas as abas de uma planilha XLSX via pandas + openpyxl."""
    abas: dict[str, pd.DataFrame] = pd.read_excel(
        io.BytesIO(conteudo), sheet_name=None, engine="openpyxl"
    )
    trechos: list[TrechoExtraido] = []
    tabelas: list[TabelaExtraida] = []
    inconsistencias: list[str] = []
    avisos: list[str] = []
    resumos_abas: dict[str, Any] = {}

    for indice_aba, (nome_aba, df_bruto) in enumerate(abas.items(), start=1):
        df = _limpar_dataframe(df_bruto.dropna(how="all"))
        resumo_aba, problemas_aba = _analisar_qualidade_dataframe(df, prefixo=f"aba '{nome_aba}'")
        resumos_abas[nome_aba] = resumo_aba
        inconsistencias.extend(problemas_aba)

        if df.empty:
            avisos.append(f"aba '{nome_aba}' sem linhas de dados")
            continue

        cabecalhos = [str(c) for c in df.columns]
        linhas_tabela: list[list[str]] = []
        for offset, (_, serie) in enumerate(df.iterrows(), start=2):
            valores = [_valor_str(serie[col]) for col in df.columns]
            if not any(valores):
                continue
            linhas_tabela.append(valores)
            if len(trechos) < _LIMITE_TRECHOS_TABULARES:
                pares = [
                    f"{col}: {val}"
                    for col, val in zip(cabecalhos, valores, strict=False)
                    if val
                ]
                if pares:
                    trechos.append(
                        TrechoExtraido(
                            texto="; ".join(pares),
                            linha=offset,
                            secao=nome_aba,
                            metodo="pandas+openpyxl",
                        )
                    )

        tabelas.append(
            TabelaExtraida(
                indice=indice_aba,
                aba=nome_aba,
                linha_inicial=1,
                cabecalhos=cabecalhos,
                linhas=linhas_tabela,
            )
        )

    if not tabelas:
        inconsistencias.append("planilha XLSX sem dados em nenhuma aba")

    return ResultadoExtracao(
        arquivo_sha256=sha256,
        nome_original=nome_original,
        tipo_mime=tipo_mime,
        formato="xlsx",
        sucesso=True,
        metodo="pandas+openpyxl",
        texto_completo="\n".join(f"[{t.secao}] {t.texto}" for t in trechos),
        trechos=trechos,
        tabelas=tabelas,
        metadados={"abas": list(abas.keys()), "resumos_abas": resumos_abas},
        inconsistencias=inconsistencias,
        avisos=avisos,
    )


def _achatar_json(dado: Any, prefixo: str = "") -> list[tuple[str, str]]:
    """Transforma objeto JSON aninhado em pares (caminho, valor) legíveis."""
    pares: list[tuple[str, str]] = []
    if isinstance(dado, dict):
        for chave, valor in dado.items():
            caminho = f"{prefixo}.{chave}" if prefixo else str(chave)
            pares.extend(_achatar_json(valor, caminho))
    elif isinstance(dado, list):
        for idx, item in enumerate(dado):
            caminho = f"{prefixo}[{idx}]"
            pares.extend(_achatar_json(item, caminho))
    else:
        texto = "" if dado is None else str(dado).strip()
        pares.append((prefixo or "valor", texto))
    return pares


def extrair_json(
    conteudo: bytes,
    *,
    sha256: str,
    nome_original: str,
    tipo_mime: str = "application/json",
) -> ResultadoExtracao:
    """Lê, valida e normaliza arquivos JSON com detecção de nulos e inconsistências."""
    texto = _decodificar_texto(conteudo)
    dado = json.loads(texto)
    trechos: list[TrechoExtraido] = []
    tabelas: list[TabelaExtraida] = []
    inconsistencias: list[str] = []
    avisos: list[str] = []

    if isinstance(dado, list):
        if not dado:
            inconsistencias.append("lista JSON vazia")
        elif all(isinstance(item, dict) for item in dado):
            chaves_ordenadas = list(dict.fromkeys(k for item in dado for k in item))
            df = _limpar_dataframe(pd.DataFrame(dado))
            _, problemas_df = _analisar_qualidade_dataframe(df)
            inconsistencias.extend(problemas_df)

            linhas_tabela: list[list[str]] = []
            for idx, item in enumerate(dado, start=1):
                valores = [_valor_str(item.get(c)) for c in chaves_ordenadas]
                linhas_tabela.append(valores)
                if len(trechos) < _LIMITE_TRECHOS_TABULARES:
                    pares = [
                        f"{c}: {v}" for c, v in zip(chaves_ordenadas, valores, strict=False) if v
                    ]
                    if pares:
                        trechos.append(
                            TrechoExtraido(
                                texto="; ".join(pares),
                                linha=idx,
                                secao=f"item[{idx - 1}]",
                                metodo="json",
                            )
                        )
            tabelas.append(
                TabelaExtraida(indice=1, cabecalhos=chaves_ordenadas, linhas=linhas_tabela)
            )
        else:
            for idx, item in enumerate(dado[:_LIMITE_TRECHOS_TABULARES], start=1):
                trechos.append(
                    TrechoExtraido(
                        texto=json.dumps(item, ensure_ascii=False),
                        linha=idx,
                        secao=f"item[{idx - 1}]",
                        metodo="json",
                    )
                )
    elif isinstance(dado, dict):
        pares = _achatar_json(dado)
        nulos = [caminho for caminho, valor in pares if valor == ""]
        if nulos:
            inconsistencias.append(f"campos ausentes/vazios: {', '.join(nulos[:10])}")
        for idx, (caminho, valor) in enumerate(pares[:_LIMITE_TRECHOS_TABULARES], start=1):
            if valor:
                trechos.append(
                    TrechoExtraido(
                        texto=f"{caminho}: {valor}",
                        linha=idx,
                        secao=caminho,
                        metodo="json",
                    )
                )
    else:
        trechos.append(TrechoExtraido(texto=str(dado), linha=1, metodo="json"))

    formatado = json.dumps(dado, ensure_ascii=False, indent=2)
    return ResultadoExtracao(
        arquivo_sha256=sha256,
        nome_original=nome_original,
        tipo_mime=tipo_mime,
        formato="json",
        sucesso=True,
        metodo="json",
        texto_completo="\n".join(t.texto for t in trechos) or formatado,
        trechos=trechos,
        tabelas=tabelas,
        metadados={
            "tipo_raiz": type(dado).__name__,
            "total_itens": len(dado) if isinstance(dado, (list, dict)) else 1,
        },
        inconsistencias=inconsistencias,
        avisos=avisos,
    )

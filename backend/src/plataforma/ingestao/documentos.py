"""Extração de documentos DOCX (RF02, RF03) preservando parágrafos e tabelas."""

import io

from docx import Document

from plataforma.ingestao.contratos import ResultadoExtracao, TabelaExtraida, TrechoExtraido


def extrair_docx(
    conteudo: bytes,
    *,
    sha256: str,
    nome_original: str,
    tipo_mime: str = (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ),
) -> ResultadoExtracao:
    """Extrai parágrafos numerados e tabelas estruturadas de um arquivo DOCX."""
    doc = Document(io.BytesIO(conteudo))
    trechos: list[TrechoExtraido] = []
    tabelas: list[TabelaExtraida] = []
    inconsistencias: list[str] = []

    for linha, paragrafo in enumerate(doc.paragraphs, start=1):
        texto = paragrafo.text.strip()
        if texto:
            trechos.append(TrechoExtraido(texto=texto, linha=linha, metodo="python-docx"))

    for indice, tabela in enumerate(doc.tables, start=1):
        linhas_limpas: list[list[str]] = []
        for linha_tab in tabela.rows:
            celulas = [celula.text.strip() for celula in linha_tab.cells]
            if any(celulas):
                linhas_limpas.append(celulas)
        if not linhas_limpas:
            continue
        cabecalhos = linhas_limpas[0] if len(linhas_limpas) > 1 else []
        corpo = linhas_limpas[1:] if len(linhas_limpas) > 1 else linhas_limpas
        tabelas.append(TabelaExtraida(indice=indice, cabecalhos=cabecalhos, linhas=corpo))

    if not trechos and not tabelas:
        inconsistencias.append("documento DOCX sem texto nem tabelas legíveis")

    partes_texto = [t.texto for t in trechos]
    for tabela in tabelas:
        md = tabela.em_markdown()
        if md:
            partes_texto.append(md)

    return ResultadoExtracao(
        arquivo_sha256=sha256,
        nome_original=nome_original,
        tipo_mime=tipo_mime,
        formato="docx",
        sucesso=True,
        metodo="python-docx",
        texto_completo="\n\n".join(partes_texto),
        trechos=trechos,
        tabelas=tabelas,
        metadados={
            "total_paragrafos": len(trechos),
            "total_tabelas": len(tabelas),
        },
        inconsistencias=inconsistencias,
    )

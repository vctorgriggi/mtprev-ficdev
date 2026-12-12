"""Os geradores seguem os parâmetros e nunca produzem CPF que possa existir."""

import json
from collections import Counter
from pathlib import Path

from PIL import Image
from pypdf import PdfReader
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.contratos.atendimento import Atendimento, CanalAtendimento
from plataforma.contratos.enums import CodigoServico, Plano, SituacaoSegurado, SituacaoSolicitacao
from plataforma.contratos.registro_solicitacao import RegistroSolicitacao
from plataforma.contratos.segurado import cpf_tem_digitos_validos
from plataforma.geradores.atendimentos import gerar_atendimentos
from plataforma.geradores.carga import semear
from plataforma.geradores.casos import MODELOS, gerar_casos
from plataforma.geradores.parametros import parametros
from plataforma.geradores.segurados import cpf_ficticio, gerar_segurados, total
from plataforma.geradores.solicitacoes import gerar_solicitacoes
from plataforma.persistencia.modelos import (
    AtendimentoSilverModelo,
    RejeitadoModelo,
    SeguradoModelo,
    SolicitacaoSilverModelo,
)

P = parametros()


def test_massa_inteira_bate_com_o_draa_e_o_cpf_nunca_existe() -> None:
    segurados = gerar_segurados(P)
    assert len(segurados) == total(P) == 88_371
    por_grupo = Counter((s.plano, s.situacao) for s in segurados)
    assert por_grupo[Plano.FINANCEIRO, SituacaoSegurado.INATIVO] == 22_556
    assert por_grupo[Plano.MILITAR, SituacaoSegurado.PENSIONISTA] == 1_658
    assert len({s.cpf for s in segurados}) == len({s.matricula for s in segurados}) == 88_371
    assert not any(cpf_tem_digitos_validos(s.cpf) for s in segurados)
    assert all(s.matricula.startswith(P.prefixo_matricula) for s in segurados)
    # Em letra de forma, como o órgão registra.
    assert all(s.nome == s.nome.upper() for s in segurados)
    assert all(s.cargo is None for s in segurados if s.situacao is SituacaoSegurado.PENSIONISTA)
    militares = {s.orgao_sigla for s in segurados if s.plano is Plano.MILITAR}
    assert militares == set(P.orgao_militar)


def test_cpf_ficticio_erra_so_o_ultimo_digito() -> None:
    # 529.982.247-25 é o exemplo de CPF válido dos manuais da Receita: o fictício termina em 6.
    assert cpf_tem_digitos_validos("52998224725")
    assert cpf_ficticio(529982247) == "52998224726"


def test_mesma_semente_mesmos_dados() -> None:
    assert gerar_segurados(P, 0.01) == gerar_segurados(P, 0.01)
    assert gerar_atendimentos(P, 0.01) == gerar_atendimentos(P, 0.01)


def test_atendimentos_de_2025_somam_o_total_publicado_por_canal() -> None:
    registros = [json.loads(linha) for linha in gerar_atendimentos(P)]
    unicos = {r["identificador"]: r for r in registros}
    de_2025 = Counter(r["canal"] for r in unicos.values() if r["data"].startswith("2025"))
    assert de_2025 == {"presencial": 16_421, "telefone": 15_519, "digital": 28_237}
    assert min(r["data"] for r in registros) >= "2025-01-01"
    assert max(r["data"] for r in registros) <= "2026-12-31"
    digitais = [r for r in unicos.values() if r["canal"] == CanalAtendimento.DIGITAL]
    assert not any("resolvido" in r or "avaliacao" in r for r in digitais)


def test_parte_dos_atendimentos_vem_com_defeito_para_a_quarentena() -> None:
    linhas = gerar_atendimentos(P)
    repetidas = len(linhas) - len(set(linhas))
    invalidas = 0
    for linha in set(linhas):
        try:
            Atendimento.model_validate_json(linha)
        except ValueError:
            invalidas += 1
    assert 0 < repetidas < 0.01 * len(linhas)
    assert 0 < invalidas < 0.01 * len(linhas)


async def test_semear_grava_e_rodar_de_novo_nao_duplica(sessao: AsyncSession) -> None:
    primeira = await semear(sessao, P, escala=0.01)
    assert primeira.segurados_novos == total(P, 0.01)
    for conjunto in primeira.conjuntos.values():
        assert conjunto.novo
        assert conjunto.aceitos > 0

    segunda = await semear(sessao, P, escala=0.01)
    assert segunda.segurados_novos == 0
    for conjunto in segunda.conjuntos.values():
        assert (conjunto.novo, conjunto.aceitos, conjunto.rejeitados) == (False, 0, 0)
    assert await sessao.scalar(select(func.count()).select_from(SeguradoModelo)) == total(P, 0.01)
    linhas = len(gerar_atendimentos(P, 0.01)) + len(gerar_solicitacoes(P, 0.01))
    gravados = sum(
        [
            await sessao.scalar(select(func.count()).select_from(modelo)) or 0
            for modelo in (AtendimentoSilverModelo, SolicitacaoSilverModelo)
        ]
    )
    rejeitados = await sessao.scalar(select(func.count()).select_from(RejeitadoModelo)) or 0
    assert rejeitados > 0
    assert gravados + rejeitados == linhas


def test_solicitacoes_seguem_o_volume_da_pesquisa_e_respondem_antes_do_corte() -> None:
    validas = []
    for linha in set(gerar_solicitacoes(P)):
        try:
            validas.append(RegistroSolicitacao.model_validate_json(linha))
        except ValueError:
            continue
    por_servico = Counter(r.servico for r in validas)
    # 2025 inteiro mais 2026 até 30/11: 1009 + 949 x 334/365 aposentadorias, com folga do defeito.
    assert 1_850 < por_servico[CodigoServico.MTP01] < 1_880
    assert set(por_servico) == {"MTP01", "MTP03", "MTP04", "MTP05", "MTP08"}
    corte = P.solicitacoes.corte
    for r in validas:
        assert r.recebida_em <= corte
        if r.concluida_em is not None:
            assert r.concluida_em <= corte
    situacoes = Counter(r.situacao for r in validas)
    assert situacoes[SituacaoSolicitacao.RESPONDIDA] > 0.9 * len(validas)
    assert situacoes[SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO] > 0
    assert sum(r.reprovacoes for r in validas) > 0


def test_parte_das_solicitacoes_vem_com_defeito_para_a_quarentena() -> None:
    linhas = gerar_solicitacoes(P)
    repetidas = len(linhas) - len(set(linhas))
    invalidas = 0
    for linha in set(linhas):
        try:
            RegistroSolicitacao.model_validate_json(linha)
        except ValueError:
            invalidas += 1
    assert 0 < repetidas < 0.01 * len(linhas)
    assert 0 < invalidas < 0.01 * len(linhas)


def test_casos_cobrem_os_modelos_com_o_formulario_de_cada_servico(tmp_path: Path) -> None:
    casos = gerar_casos(P, tmp_path, quantos=len(MODELOS))
    massa = gerar_segurados(P)
    matriculas, cpfs = {s.matricula for s in massa}, {s.cpf for s in massa}
    manifesto = [json.loads(linha) for linha in (tmp_path / "casos.jsonl").read_text().splitlines()]
    assert [c["identificador"] for c in manifesto] == [c.identificador for c in casos]
    assert [c.modelo for c in casos] == [m.__name__ for m in MODELOS]
    assert {c.servico.value for c in casos} >= {"MTP01", "MTP03", "MTP04", "MTP05", "MTP08"}
    for caso in casos:
        assert caso.matricula in matriculas
        assert not cpf_tem_digitos_validos(caso.cpf)
        assert caso.arquivos
        for arquivo in caso.arquivos:
            caminho = tmp_path / caso.identificador / arquivo.nome
            if arquivo.formato == "pdf":
                for pagina in PdfReader(caminho).pages:
                    # Digitalizado: só imagem, o texto sai pelo OCR.
                    assert not (pagina.extract_text() or "").strip()
            else:
                with Image.open(caminho) as imagem:
                    assert imagem.format == {"jpg": "JPEG", "png": "PNG"}[arquivo.formato]
    # Na pensão, quem pede não está na massa; a matrícula é a do instituidor.
    pensao = next(c for c in casos if c.modelo == "pensao")
    assert pensao.cpf not in cpfs

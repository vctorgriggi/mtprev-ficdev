"""Casos com arquivos: o pedido de um segurado da massa e o requerimento oficial do serviço,
preenchido e digitalizado (PDF) ou fotografado (JPEG), como chega ao protocolo.

Os campos e a ordem seguem os formulários do acervo: Requerimento Padrão (MTPREV-DOC-33),
Requerimento de CTC (DOC-34) e Requerimento para Auxílio Pensão por Morte (DOC-35). O que a massa
não tem (RG, endereço, telefone, e-mail) é sorteado aqui e só existe no caso; o telefone usa o
bloco 90000 e o e-mail o domínio reservado example.com, para não cair em ninguém.
"""

import json
import random
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from pathlib import Path

from PIL import Image

from plataforma.contratos.enums import CodigoServico, Plano, SituacaoSegurado
from plataforma.contratos.segurado import Segurado
from plataforma.geradores import folha
from plataforma.geradores.folha import DPI, Folha
from plataforma.geradores.parametros import Parametros
from plataforma.geradores.segurados import cpf_ficticio, gerar_segurados

S = CodigoServico
MESES = [
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
]
_LOGRADOUROS = (
    "RUA DAS ACÁCIAS", "RUA DOS IPÊS", "AVENIDA BRASIL", "RUA SÃO BENEDITO", "RUA DO CAMPO",
    "AVENIDA DAS PALMEIRAS", "RUA TRÊS", "RUA DOS BURITIS", "TRAVESSA DA PAZ", "RUA DO COMÉRCIO",
)  # fmt: skip
_BAIRROS = (
    "CENTRO", "JARDIM AMÉRICA", "BOA ESPERANÇA", "JARDIM DAS FLORES", "VILA NOVA", "BELA VISTA",
    "SÃO JOSÉ", "PARQUE DAS ÁGUAS",
)  # fmt: skip


@dataclass(frozen=True)
class Arquivo:
    nome: str
    formato: str
    descricao: str


@dataclass(frozen=True)
class Caso:
    identificador: str
    servico: CodigoServico
    # O segurado a quem o pedido se refere (na pensão, o instituidor) e o CPF de quem pede.
    matricula: str
    cpf: str
    texto: str
    data: date
    arquivos: list[Arquivo] = field(default_factory=list)


@dataclass(frozen=True)
class Requerente:
    """Quem pede a pensão: ainda não é segurado, só o instituidor está na massa."""

    nome: str
    cpf: str
    data_nascimento: date
    sexo: str
    municipio: str


@dataclass(frozen=True)
class _Pessoa:
    """O que o formulário pede e a massa não tem."""

    rg: str
    endereco: str
    bairro: str
    cep: str
    telefone: str
    email: str
    estado_civil: str


def _data_extenso(dia: date) -> str:
    return f"Cuiabá/MT, {dia.day:02d} de {MESES[dia.month - 1]} de {dia.year}."


def _ascii(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()


def _pessoa(s: Segurado | Requerente, rng: random.Random, numero: int) -> _Pessoa:
    partes = s.nome.split()
    feminino = s.sexo == "F"
    idade = 2026 - s.data_nascimento.year
    civil = "CASADA" if feminino else "CASADO"
    if idade < 25:
        civil = "SOLTEIRA" if feminino else "SOLTEIRO"
    return _Pessoa(
        rg=f"{rng.randint(1_000_000, 29_999_999)}",
        endereco=f"{rng.choice(_LOGRADOUROS)}, {rng.randint(10, 2999)}",
        bairro=rng.choice(_BAIRROS),
        cep=f"78{rng.randint(0, 899):03d}-{rng.randint(0, 999):03d}",
        telefone=f"(65) 90000-{numero:04d}",
        email=f"{_ascii(partes[0])}.{_ascii(partes[-1])}{numero}@example.com",
        estado_civil=civil,
    )


def _identificacao(f: Folha, s: Segurado, p: _Pessoa) -> None:
    f.texto("IDENTIFICAÇÃO DO(A) REQUERENTE (LETRA DE FORMA)", negrito=True)
    f.campos(("NOME COMPLETO", s.nome))
    nacionalidade = "BRASILEIRA" if s.sexo == "F" else "BRASILEIRO"
    f.campos(("NACIONALIDADE", nacionalidade), ("ESTADO CIVIL", p.estado_civil))
    f.campos(
        ("DATA DE NASC.", f"{s.data_nascimento:%d/%m/%Y}"),
        ("RG N.º", p.rg),
        ("ÓRGÃO EMISSOR", "SSP/MT"),
    )
    f.campos(("CPF N.º", _cpf(s.cpf)), ("MATRÍCULA", s.matricula))
    f.campos(("ENDEREÇO", p.endereco))
    f.campos(("BAIRRO", p.bairro), ("CIDADE", s.municipio))
    f.campos(("UF", "MT"), ("CEP", p.cep), ("FONE", p.telefone))
    f.campos(("E-MAIL", p.email.upper()))


def _cpf(cpf: str) -> str:
    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def requerimento_padrao(
    s: Segurado, p: _Pessoa, pedido: str, dia: date, *, executivo: bool
) -> Image.Image:
    f = Folha()
    f.cabecalho()
    f.titulo("REQUERIMENTO PADRÃO")
    f.texto("AO EXCELENTÍSSIMO SENHOR DIRETOR PRESIDENTE DO MTPREV;", negrito=True)
    f.espaco(8)
    _identificacao(f, s, p)
    f.campos(("CARGO", s.cargo or ""), ("ÓRGÃO DE LOTAÇÃO", s.orgao_sigla))
    f.opcoes(
        ("APOSENTADO", s.situacao is SituacaoSegurado.INATIVO),
        ("PENSIONISTA", s.situacao is SituacaoSegurado.PENSIONISTA),
    )
    f.opcoes(("EXECUTIVO", executivo), ("OUTROS", not executivo))
    f.campos(("NOME DO GERADOR DO BENEFÍCIO", ""))
    f.espaco()
    f.texto("Vem mui respeitosamente solicitar de Vossa Excelência,")
    f.preenchido(pedido)
    f.texto("Nestes termos, pede deferimento.")
    f.espaco()
    f.texto("DOCUMENTAÇÃO OBRIGATÓRIA PARA ANÁLISE DO PROCESSO", negrito=True, tamanho=17)
    for item in (
        "1. CÓPIA DOS DOCUMENTOS PESSOAIS – RG E CPF (OBRIGATÓRIOS)",
        "2. CÓPIA DO COMPROVANTE DE RESIDÊNCIA (OBRIGATÓRIO)",
        "3. TERMO DE CIÊNCIA E CONSENTIMENTO DE USO DE DADOS PESSOAIS",
    ):
        f.texto(item, tamanho=16)
    f.espaco()
    f.assinatura(_data_extenso(dia), s.nome, "Assinatura do(a) Requerente")
    return f.concluir()


def requerimento_pensao(
    r: Requerente, p: _Pessoa, dia: date, falecido: Segurado, obito: date, qualidade: str
) -> Image.Image:
    f = Folha()
    f.cabecalho()
    f.titulo("REQUERIMENTO PARA AUXÍLIO PENSÃO POR MORTE")
    f.texto("EXCELENTÍSSIMO SENHOR DIRETOR-PRESIDENTE DO MTPREV;", negrito=True)
    f.espaco(8)
    # Os campos do DOC-35: sem matrícula, que o requerente ainda não tem.
    f.texto("IDENTIFICAÇÃO DO(A) REQUERENTE (LETRA DE FORMA)", negrito=True)
    f.campos(("NOME COMPLETO", r.nome))
    f.campos(
        ("ESTADO CIVIL", p.estado_civil),
        ("DATA DE NASCIMENTO", f"{r.data_nascimento:%d/%m/%Y}"),
    )
    f.campos(("CPF N.º", _cpf(r.cpf)), ("RG N.º", p.rg), ("ÓRGÃO EXP.", "SSP/MT"))
    f.campos(("ENDEREÇO", p.endereco))
    f.campos(("BAIRRO", p.bairro))
    f.campos(("CIDADE", r.municipio), ("UF", "MT"), ("CEP", p.cep))
    f.campos(("TELEFONE", p.telefone), ("TELEFONE", ""))
    f.campos(("E-MAIL", p.email.upper()))
    f.texto(
        "Vem à honrosa presença de Vossa Excelência requerer benefício de pensão na qualidade de"
    )
    f.campos(("", qualidade))
    f.texto("do servidor(a) falecido(a).")
    f.texto(
        "Caso seja deferido o presente requerimento, que a pensão seja implantada na conta "
        "corrente/salário do BANCO DO BRASIL*, abaixo discriminada:"
    )
    f.campos(("Agência n.º", "0000-0"), ("Conta Corrente/Salário n.º", "00000-0"))
    f.texto("Nesses termos, pede deferimento.")
    f.texto(
        "*De acordo com contrato de exclusividade entre o Governo do Estado de Mato Grosso e o "
        "Banco do Brasil S.A.",
        tamanho=14,
    )
    f.espaco(8)
    f.texto("IDENTIFICAÇÃO DO(A) SEGURADO(A) FALECIDO(A)", negrito=True)
    f.campos(("NOME COMPLETO", falecido.nome))
    f.campos(
        ("DATA DE NASCIMENTO", f"{falecido.data_nascimento:%d/%m/%Y}"),
        ("DATA DO ÓBITO", f"{obito:%d/%m/%Y}"),
    )
    aposentado = falecido.situacao is SituacaoSegurado.INATIVO
    f.opcoes(("NA ATIVA", not aposentado), ("APOSENTADO", aposentado))
    f.campos(("ÓRGÃO DE LOTAÇÃO", falecido.orgao_sigla), ("MATRÍCULA", falecido.matricula))
    f.espaco()
    f.assinatura(_data_extenso(dia), r.nome, "Assinatura do(a) Requerente")
    return f.concluir()


def requerimento_ctc(s: Segurado, p: _Pessoa, dia: date) -> Image.Image:
    f = Folha()
    f.cabecalho()
    f.titulo("REQUERIMENTO DE", "CERTIDÃO DE TEMPO DE CONTRIBUIÇÃO (CTC)")
    f.texto("1. TIPO DE SOLICITAÇÃO", negrito=True)
    f.opcoes(("1ª Via", True), ("2ª Via por Extravio", False), ("Revisão", False))
    f.texto("2. DADOS DO REQUERENTE", negrito=True)
    f.campos(("Nome Completo:", s.nome))
    f.campos(("Matrícula:", s.matricula), ("CPF:", _cpf(s.cpf)))
    f.campos(
        ("RG:", p.rg),
        ("Órgão Exp.:", "SSP/MT"),
        ("Data Nasc.:", f"{s.data_nascimento:%d/%m/%Y}"),
    )
    f.opcoes(("M", s.sexo == "M"), ("F", s.sexo == "F"))
    f.campos(("E-mail:", p.email.upper()))
    f.campos(("Telefone/Celular:", p.telefone))
    f.espaco()
    f.texto("3. DESTINAÇÃO DA CTC (Obrigatório - Marque apenas uma opção)", negrito=True)
    f.opcoes(("Regime Geral de Previdência Social (INSS) – CNPJ: 29.979.036/0001-40", True))
    f.opcoes(("Regime Próprio (RPPS) Estadual", False))
    f.opcoes(("Regime Próprio (RPPS) Municipal", False))
    f.opcoes(("Regime Próprio (RPPS) Federal", False))
    f.espaco(40)
    f.assinatura(_data_extenso(dia), s.nome, "Assinatura do(a) Requerente")
    return f.concluir()


def _requerente(p: Parametros, rng: random.Random, falecido: Segurado, numero: int) -> Requerente:
    """Cônjuge (do outro sexo, com o último sobrenome do falecido) ou filho(a) de 18 a 20 anos,
    que ainda tem direito e assina o próprio requerimento."""
    conjuge = rng.random() < 0.75
    sexo = ("M" if falecido.sexo == "F" else "F") if conjuge else rng.choice("FM")
    primeiro = rng.choice(p.nomes.femininos if sexo == "F" else p.nomes.masculinos)
    nome = f"{primeiro} {rng.choice(p.nomes.sobrenomes)} {falecido.nome.split()[-1]}".upper()
    if conjuge:
        nascimento = falecido.data_nascimento + timedelta(days=rng.randint(-2500, 2500))
    else:
        nascimento = date(2026 - rng.randint(19, 20), rng.randint(1, 12), rng.randint(1, 28))
    # Base abaixo de 10^8: fora da massa, que sorteia a partir daí, e da demonstração (000000…).
    return Requerente(nome, cpf_ficticio(10**7 + numero), nascimento, sexo, falecido.municipio)


def _escolher(
    massa: list[Segurado], rng: random.Random, plano: Plano | None, situacao: SituacaoSegurado
) -> Segurado:
    candidatos = [
        s for s in massa if s.situacao is situacao and (plano is None or s.plano is plano)
    ]
    return rng.choice(candidatos)


def gerar_casos(p: Parametros, destino: Path, quantos: int = 12) -> list[Caso]:
    """Escreve os arquivos em `destino/<caso>/` e devolve os casos, na mesma ordem do
    `casos.jsonl` que grava junto."""
    rng = random.Random(p.semente + 2)
    massa = gerar_segurados(p)
    outros_poderes = set(p.poder_civil) - {"Executivo"}
    casos: list[Caso] = []
    for numero in range(1, quantos + 1):
        identificador = f"CASO-{numero:03d}"
        pasta = destino / identificador
        pasta.mkdir(parents=True, exist_ok=True)
        dia = date(2026, 1, 5) + timedelta(days=rng.randrange(330))
        tipo = numero % 4
        if tipo == 1:
            # O instituidor é um aposentado da massa, com a matrícula dele; quem pede é novo.
            falecido = _escolher(massa, rng, Plano.FINANCEIRO, SituacaoSegurado.INATIVO)
            obito = dia - timedelta(days=rng.randint(20, 120))
            r = _requerente(p, rng, falecido, numero)
            filho = r.data_nascimento > falecido.data_nascimento.replace(
                year=falecido.data_nascimento.year + 16
            )
            qualidade = ("FILHA" if r.sexo == "F" else "FILHO") if filho else "CÔNJUGE"
            ela = falecido.sexo == "F"
            servico = S.MTP03
            texto = (
                f"Venho requerer a pensão por morte na qualidade de {qualidade.lower()} "
                f"{'da servidora aposentada' if ela else 'do servidor aposentado'} "
                f"{falecido.nome.title()}, matrícula {falecido.matricula}, "
                f"{'falecida' if ela else 'falecido'} em {obito:%d/%m/%Y}. Envio o requerimento "
                "preenchido e assinado; os demais documentos levo ao protocolo."
            )
            imagem = requerimento_pensao(
                r, _pessoa(r, rng, numero), dia, falecido, obito, qualidade
            )
            matricula, cpf = falecido.matricula, r.cpf
            descricao = "Requerimento para Auxílio Pensão por Morte (DOC-35)"
        elif tipo == 2:
            s = _escolher(massa, rng, None, SituacaoSegurado.ATIVO)
            matricula, cpf = s.matricula, s.cpf
            servico = S.MTP05
            texto = (
                "Solicito a Certidão de Tempo de Contribuição (1ª via) para levar ao INSS. "
                "Segue o requerimento preenchido."
            )
            imagem = requerimento_ctc(s, _pessoa(s, rng, numero), dia)
            descricao = "Requerimento de Certidão de Tempo de Contribuição (DOC-34)"
        elif tipo == 3:
            s = _escolher(massa, rng, None, SituacaoSegurado.INATIVO)
            matricula, cpf = s.matricula, s.cpf
            servico = S.MTP08
            pedido = (
                "a revisão do meu benefício de aposentadoria, pois o valor dos proventos não "
                "considerou a gratificação incorporada informada no ato de aposentadoria."
            )
            texto = f"Peço {pedido} O requerimento padrão segue em anexo."
            imagem = requerimento_padrao(
                s,
                _pessoa(s, rng, numero),
                pedido,
                dia,
                executivo=s.orgao_sigla not in outros_poderes,
            )
            descricao = "Requerimento Padrão (DOC-33)"
        else:
            s = _escolher(massa, rng, None, SituacaoSegurado.INATIVO)
            matricula, cpf = s.matricula, s.cpf
            servico = S.MTP09
            pedido = (
                "a isenção do imposto de renda sobre os proventos de aposentadoria, por ser "
                f"{'portadora' if s.sexo == 'F' else 'portador'} de doença especificada em lei, "
                "conforme laudo a ser apresentado."
            )
            texto = f"Quero pedir {pedido} Mando foto do requerimento assinado."
            imagem = requerimento_padrao(
                s,
                _pessoa(s, rng, numero),
                pedido,
                dia,
                executivo=s.orgao_sigla not in outros_poderes,
            )
            descricao = "Requerimento Padrão (DOC-33)"
        # Metade digitalizada (PDF), metade fotografada pelo celular (JPEG).
        if numero % 2:
            arquivo = Arquivo("requerimento.pdf", "pdf", f"{descricao}, digitalizado")
            folha.digitalizada(imagem, rng).save(pasta / arquivo.nome, "PDF", resolution=DPI)
        else:
            arquivo = Arquivo("requerimento.jpg", "jpg", f"{descricao}, fotografado")
            folha.fotografada(imagem, rng).save(pasta / arquivo.nome, "JPEG", quality=80)
        casos.append(Caso(identificador, servico, matricula, cpf, texto, dia, [arquivo]))
    linhas = [json.dumps(asdict(c), ensure_ascii=False, default=str) for c in casos]
    (destino / "casos.jsonl").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return casos

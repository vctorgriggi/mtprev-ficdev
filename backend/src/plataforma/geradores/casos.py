"""Casos com arquivos: o pedido de um segurado da massa e os formulários oficiais do serviço,
preenchidos em letra de forma e digitalizados (PDF ou PNG) ou fotografados (JPEG), como chegam ao
protocolo. Os formulários e a fonte de cada um estão em `formularios.py`.

O que a massa não tem (RG, endereço, telefone, e-mail) é sorteado aqui e só existe no caso; o
telefone usa o bloco 90000 e o e-mail o domínio reservado example.com, para não cair em ninguém.
"""

import json
import random
import unicodedata
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from pathlib import Path

from PIL import Image

from plataforma.contratos.enums import CodigoServico, Plano, SituacaoSegurado
from plataforma.contratos.segurado import Segurado
from plataforma.geradores import folha
from plataforma.geradores import formularios as fm
from plataforma.geradores.folha import DPI
from plataforma.geradores.formularios import Contato, Requerente
from plataforma.geradores.parametros import Parametros
from plataforma.geradores.segurados import cpf_ficticio, gerar_segurados

S = CodigoServico
A = SituacaoSegurado
_LOGRADOUROS = (
    "RUA DAS ACÁCIAS", "RUA DOS IPÊS", "AVENIDA BRASIL", "RUA SÃO BENEDITO", "RUA DO CAMPO",
    "AVENIDA DAS PALMEIRAS", "RUA TRÊS", "RUA DOS BURITIS", "TRAVESSA DA PAZ", "RUA DO COMÉRCIO",
    "RUA DOS PEQUIZEIROS", "AVENIDA DOS TRABALHADORES", "RUA DO ROSÁRIO", "RUA DAS MANGUEIRAS",
)  # fmt: skip
_BAIRROS = (
    "CENTRO", "JARDIM AMÉRICA", "BOA ESPERANÇA", "JARDIM DAS FLORES", "VILA NOVA", "BELA VISTA",
    "SÃO JOSÉ", "PARQUE DAS ÁGUAS", "JARDIM PRIMAVERA", "SANTA ROSA", "PORTO", "CRISTO REI",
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
    modelo: str
    # O segurado a quem o pedido se refere (na pensão, o instituidor) e o CPF de quem pede.
    matricula: str
    cpf: str
    texto: str
    data: date
    arquivos: list[Arquivo] = field(default_factory=list)


@dataclass(frozen=True)
class _Documento:
    nome: str
    descricao: str
    paginas: list[Image.Image]


@dataclass(frozen=True)
class _Montado:
    servico: CodigoServico
    matricula: str
    cpf: str
    texto: str
    documentos: list[_Documento]


@dataclass(frozen=True)
class _Contexto:
    p: Parametros
    rng: random.Random
    massa: list[Segurado]
    numero: int
    dia: date

    def segurado(self, situacao: A, plano: Plano | None = None, idade_minima: int = 0) -> Segurado:
        limite = self.dia.replace(year=self.dia.year - idade_minima)
        candidatos = [
            s
            for s in self.massa
            if s.situacao is situacao
            and (plano is None or s.plano is plano)
            and s.data_nascimento <= limite
        ]
        return self.rng.choice(candidatos)

    def contato(self, pessoa: Segurado | Requerente) -> Contato:
        rng, partes = self.rng, pessoa.nome.split()
        feminino = pessoa.sexo == "F"
        idade = self.dia.year - pessoa.data_nascimento.year
        if idade < 25:
            civil = "SOLTEIRA" if feminino else "SOLTEIRO"
        else:
            civil = rng.choice(
                ["CASADA", "DIVORCIADA", "VIÚVA", "SOLTEIRA"]
                if feminino
                else ["CASADO", "DIVORCIADO", "VIÚVO", "SOLTEIRO"]
            )
        return Contato(
            rg=f"{rng.randint(1_000_000, 29_999_999)}",
            endereco=f"{rng.choice(_LOGRADOUROS)}, {rng.randint(10, 2999)}",
            bairro=rng.choice(_BAIRROS),
            cep=f"78{rng.randint(0, 899):03d}-{rng.randint(0, 999):03d}",
            telefone=f"(65) 90000-{self.numero:04d}",
            email=f"{_ascii(partes[0])}.{_ascii(partes[-1])}{self.numero}@example.com",
            estado_civil=civil,
        )

    def executivo(self, s: Segurado) -> bool:
        return s.orgao_sigla not in set(self.p.poder_civil) - {"Executivo"}

    def termo(self, s: Segurado | Requerente, c: Contato) -> _Documento:
        pagina = fm.termo_de_consentimento(s.nome, s.cpf, s.sexo, c, s.municipio, self.dia)
        return _Documento("termo-lgpd", "Termo de Ciência e Consentimento (DOC-37)", [pagina])


def _ascii(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()


def _o(s: Segurado | Requerente, feminino: str, masculino: str) -> str:
    return feminino if s.sexo == "F" else masculino


def _padrao(x: _Contexto, s: Segurado, c: Contato, pedido: str) -> _Documento:
    pagina = fm.requerimento_padrao(s, c, pedido, x.dia, executivo=x.executivo(s))
    return _Documento("requerimento", "Requerimento Padrão (DOC-33)", [pagina])


def pensao(x: _Contexto) -> _Montado:
    # O instituidor é um aposentado da massa, com a matrícula dele; quem pede é novo.
    falecido = x.segurado(A.INATIVO, Plano.FINANCEIRO)
    obito = x.dia - timedelta(days=x.rng.randint(20, 150))
    conjuge = x.rng.random() < 0.75
    sexo = ("M" if falecido.sexo == "F" else "F") if conjuge else x.rng.choice("FM")
    primeiro = x.rng.choice(x.p.nomes.femininos if sexo == "F" else x.p.nomes.masculinos)
    sobrenome = f"{x.rng.choice(x.p.nomes.sobrenomes)} {falecido.nome.split()[-1]}"
    if conjuge:
        nascimento = falecido.data_nascimento + timedelta(days=x.rng.randint(-2500, 2500))
        qualidade = "CÔNJUGE"
    else:
        # De 19 a 20 anos: ainda tem direito e assina o próprio requerimento.
        ano = x.dia.year - x.rng.randint(19, 20)
        nascimento = date(ano, x.rng.randint(1, 12), x.rng.randint(1, 28))
        qualidade = "FILHA" if sexo == "F" else "FILHO"
    # Base abaixo de 10^8: fora da massa, que sorteia a partir daí, e da demonstração (000000…).
    r = Requerente(
        f"{primeiro} {sobrenome}".upper(),
        cpf_ficticio(10**7 + x.numero),
        nascimento,
        sexo,
        falecido.municipio,
    )
    c = x.contato(r)
    quem = _o(falecido, "da servidora aposentada", "do servidor aposentado")
    falecida = _o(falecido, "falecida", "falecido")
    if conjuge:
        parente = _o(falecido, "Minha esposa", "Meu marido")
    else:
        parente = _o(falecido, "Minha mãe", "Meu pai")
    texto = x.rng.choice(
        [
            f"Venho requerer a pensão por morte na qualidade de {qualidade.lower()} {quem} "
            f"{falecido.nome.title()}, matrícula {falecido.matricula}, {falecida} em "
            f"{obito:%d/%m/%Y}. Envio o requerimento e o termo assinados; os demais documentos "
            "levo ao protocolo.",
            f"Boa tarde. {parente} {falecido.nome.title()} faleceu em {obito:%d/%m/%Y} e quero "
            "dar entrada na pensão. Segue o requerimento preenchido.",
        ]
    )
    requerimento = fm.requerimento_pensao(r, c, x.dia, falecido, obito, qualidade)
    documentos = [
        _Documento(
            "requerimento", "Requerimento para Auxílio Pensão por Morte (DOC-35)", [requerimento]
        ),
        x.termo(r, c),
    ]
    return _Montado(S.MTP03, falecido.matricula, r.cpf, texto, documentos)


def ctc(x: _Contexto) -> _Montado:
    s = x.segurado(A.ATIVO, idade_minima=40)
    segunda_via = x.rng.random() < 0.3
    c = x.contato(s)
    texto = (
        "Perdi a minha Certidão de Tempo de Contribuição e preciso da 2ª via para o INSS. "
        "Segue o requerimento."
        if segunda_via
        else x.rng.choice(
            [
                "Solicito a Certidão de Tempo de Contribuição (1ª via) para levar ao INSS. "
                "Segue o requerimento preenchido.",
                "Preciso da CTC do meu tempo no Estado para pedir aposentadoria no INSS. "
                "Mando o requerimento em anexo.",
            ]
        )
    )
    pagina = fm.requerimento_ctc(s, c, x.dia, segunda_via=segunda_via)
    documento = _Documento(
        "requerimento", "Requerimento de Certidão de Tempo de Contribuição (DOC-34)", [pagina]
    )
    return _Montado(S.MTP05, s.matricula, s.cpf, texto, [documento])


def revisao(x: _Contexto) -> _Montado:
    s = x.segurado(A.INATIVO)
    c = x.contato(s)
    pedido = x.rng.choice(
        [
            "a revisão do meu benefício de aposentadoria, pois o valor dos proventos não "
            "considerou a gratificação incorporada informada no ato de aposentadoria.",
            "a revisão da minha aposentadoria para inclusão do tempo de serviço averbado antes "
            "da concessão, que não constou no cálculo.",
            "a revisão do benefício quanto à paridade, já que o reajuste concedido aos ativos do "
            "meu cargo não foi aplicado aos meus proventos.",
        ]
    )
    texto = f"Peço {pedido} O requerimento padrão e o termo seguem em anexo."
    return _Montado(S.MTP08, s.matricula, s.cpf, texto, [_padrao(x, s, c, pedido), x.termo(s, c)])


def isencao_ir(x: _Contexto) -> _Montado:
    s = x.segurado(x.rng.choice([A.INATIVO, A.INATIVO, A.PENSIONISTA]), idade_minima=40)
    c = x.contato(s)
    inicio = x.dia - timedelta(days=x.rng.randint(60, 900))
    portador = _o(s, "portadora", "portador")
    texto = x.rng.choice(
        [
            "Quero pedir a isenção do imposto de renda sobre os meus proventos, por ser "
            f"{portador} de doença especificada em lei desde {inicio:%m/%Y}. Mando o "
            "requerimento assinado.",
            "Fui diagnosticad"
            f"{_o(s, 'a', 'o')} com doença grave e solicito a isenção do IR. Segue o requerimento "
            "de benefícios tributários e o termo de consentimento.",
        ]
    )
    pagina = fm.requerimento_tributario(s, c, x.dia, inicio)
    documentos = [
        _Documento(
            "requerimento",
            "Requerimento de Benefícios Tributários sobre Proventos (DOC-38)",
            [pagina],
        ),
        x.termo(s, c),
    ]
    return _Montado(S.OUTROS, s.matricula, s.cpf, texto, documentos)


def _pericia(x: _Contexto, finalidade: str, texto: str, s: Segurado) -> _Montado:
    c = x.contato(s)
    pagina = fm.requerimento_pericia(s, c, x.dia, finalidade)
    documento = _Documento("requerimento", "Requerimento de Perícia Médica (DOC-36)", [pagina])
    return _Montado(S.MTP01, s.matricula, s.cpf, texto, [documento])


def incapacidade(x: _Contexto) -> _Montado:
    s = x.segurado(A.ATIVO, idade_minima=35)
    texto = (
        "Estou afastad"
        f"{_o(s, 'a', 'o')} por licença médica há mais de dois anos e o médico indicou a "
        "aposentadoria por incapacidade permanente. Envio o requerimento de perícia médica."
    )
    return _pericia(x, fm.PERICIAS[0], texto, s)


def pcd(x: _Contexto) -> _Montado:
    s = x.segurado(A.ATIVO, idade_minima=45)
    texto = (
        "Sou pessoa com deficiência e quero me aposentar pela regra da aposentadoria da pessoa "
        "com deficiência. Peço a avaliação pericial; segue o requerimento."
    )
    return _pericia(x, fm.PERICIAS[1], texto, s)


def averbacao(x: _Contexto) -> _Montado:
    s = x.segurado(A.ATIVO, idade_minima=35)
    c = x.contato(s)
    inicio = date(s.data_nascimento.year + x.rng.randint(18, 24), x.rng.randint(1, 12), 1)
    fim = inicio + timedelta(days=x.rng.randint(700, 3000))
    pedido = (
        f"a averbação do tempo de contribuição ao Regime Geral (INSS) de {inicio:%m/%Y} a "
        f"{fim:%m/%Y}, prestado na iniciativa privada, conforme CTC emitida pelo INSS."
    )
    texto = f"Solicito {pedido} Mando o requerimento; a CTC do INSS envio em seguida."
    return _Montado(S.MTP04, s.matricula, s.cpf, texto, [_padrao(x, s, c, pedido)])


def prova_de_vida(x: _Contexto) -> _Montado:
    s = x.segurado(x.rng.choice([A.INATIVO, A.PENSIONISTA]), idade_minima=80)
    c = x.contato(s)
    acamado = _o(s, "acamada", "acamado")
    pedido = (
        f"a realização da prova de vida por visita técnica, por estar {acamado} e sem condições "
        "de comparecer à sede do MTPrev, conforme declaração médica."
    )
    texto = x.rng.choice(
        [
            f"Sou filho(a) e cuido de {s.nome.title()}, que não sai de casa. Pedimos a visita "
            "técnica para a prova de vida. Segue o requerimento assinado.",
            f"Solicito {pedido}",
        ]
    )
    return _Montado(S.MTP06, s.matricula, s.cpf, texto, [_padrao(x, s, c, pedido), x.termo(s, c)])


def censo(x: _Contexto) -> _Montado:
    s = x.segurado(x.rng.choice([A.INATIVO, A.PENSIONISTA]))
    c = x.contato(s)
    pedido = (
        "a atualização dos meus dados cadastrais no Censo Previdenciário, pois não consegui "
        "concluir pelo aplicativo e mudei de endereço."
    )
    texto = (
        "Tentei fazer o censo pelo celular e não deu certo. Mando o requerimento com meus dados."
    )
    return _Montado(S.MTP07, s.matricula, s.cpf, texto, [_padrao(x, s, c, pedido)])


def documentacao(x: _Contexto) -> _Montado:
    s = x.segurado(x.rng.choice([A.ATIVO, A.INATIVO]))
    c = x.contato(s)
    pedido = x.rng.choice(
        [
            "a emissão da Declaração de Tempo de Contribuição para o INSS.",
            "a cópia integral do meu processo de aposentadoria.",
            "a emissão da Declaração de Dependentes Previdenciários.",
        ]
    )
    texto = f"Solicito {pedido} Segue o requerimento padrão."
    return _Montado(S.MTP09, s.matricula, s.cpf, texto, [_padrao(x, s, c, pedido)])


Modelo = Callable[[_Contexto], _Montado]
MODELOS: tuple[Modelo, ...] = (
    pensao, ctc, revisao, isencao_ir, incapacidade, pcd, averbacao, prova_de_vida, censo,
    documentacao,
)  # fmt: skip


def _gravar(documentos: list[_Documento], pasta: Path, rng: random.Random) -> list[Arquivo]:
    """Cada documento num arquivo, digitalizado ou fotografado; às vezes tudo num PDF só, como
    quem passa o maço inteiro no scanner."""
    if len(documentos) > 1 and rng.random() < 0.35:
        paginas = [folha.digitalizada(p, rng) for d in documentos for p in d.paginas]
        descricao = " + ".join(d.descricao for d in documentos) + ", digitalizados juntos"
        paginas[0].save(pasta / "documentos.pdf", "PDF", resolution=DPI, save_all=True,
                        append_images=paginas[1:])  # fmt: skip
        return [Arquivo("documentos.pdf", "pdf", descricao)]
    arquivos = []
    for d in documentos:
        formato = rng.choices(["pdf", "jpg", "png"], weights=[5, 3, 2])[0]
        nome = f"{d.nome}.{formato}"
        if formato == "jpg":
            folha.fotografada(d.paginas[0], rng).save(pasta / nome, "JPEG", quality=80)
            arquivos.append(Arquivo(nome, formato, f"{d.descricao}, fotografado"))
            continue
        paginas = [folha.digitalizada(p, rng) for p in d.paginas]
        if formato == "pdf":
            paginas[0].save(pasta / nome, "PDF", resolution=DPI, save_all=True,
                            append_images=paginas[1:])  # fmt: skip
        else:
            paginas[0].save(pasta / nome, "PNG", dpi=(DPI, DPI))
        arquivos.append(Arquivo(nome, formato, f"{d.descricao}, digitalizado"))
    return arquivos


def gerar_casos(p: Parametros, destino: Path, quantos: int = 60) -> list[Caso]:
    """Escreve os arquivos em `destino/<caso>/` e o `casos.jsonl`; os modelos se alternam, e
    cada `quantos` múltiplo de len(MODELOS) traz todos na mesma proporção."""
    rng = random.Random(p.semente + 2)
    massa = gerar_segurados(p)
    casos: list[Caso] = []
    for numero in range(1, quantos + 1):
        modelo = MODELOS[(numero - 1) % len(MODELOS)]
        dia = date(2026, 1, 5) + timedelta(days=rng.randrange(330))
        montado = modelo(_Contexto(p, rng, massa, numero, dia))
        identificador = f"CASO-{numero:03d}"
        pasta = destino / identificador
        pasta.mkdir(parents=True, exist_ok=True)
        arquivos = _gravar(montado.documentos, pasta, rng)
        casos.append(
            Caso(
                identificador,
                montado.servico,
                modelo.__name__,
                montado.matricula,
                montado.cpf,
                montado.texto,
                dia,
                arquivos,
            )
        )
    linhas = [json.dumps(asdict(c), ensure_ascii=False, default=str) for c in casos]
    (destino / "casos.jsonl").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return casos

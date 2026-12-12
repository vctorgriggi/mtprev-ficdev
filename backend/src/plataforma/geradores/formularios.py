"""Os formulários do MTPrev que os casos preenchem, com os campos e a ordem dos originais do
acervo: Requerimento Padrão (MTPREV-DOC-33), CTC (DOC-34), Pensão por Morte (DOC-35), Perícia
Médica (DOC-36), Termo de Ciência e Consentimento (DOC-37) e Benefícios Tributários (DOC-38)."""

from dataclasses import dataclass
from datetime import date

from PIL import Image

from plataforma.contratos.enums import SituacaoSegurado
from plataforma.contratos.segurado import Segurado
from plataforma.geradores.folha import Folha

MESES = (
    "janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
    "outubro", "novembro", "dezembro",
)  # fmt: skip
DIPREV = "Diretoria de Previdência - DIPREV"
CPMP = "Coordenadoria de Perícia Médica Previdenciária – CPMP"
PERICIAS = (
    "Aposentadoria ou reforma por incapacidade permanente",
    "Avaliação e comprovação da deficiência",
    "Revisão de aposentadoria por incapacidade permanente ou reforma",
    "Isenção da contribuição previdenciária",
    "Reversão de aposentadoria por incapacidade permanente",
    "Isenção de imposto de renda",
)


@dataclass(frozen=True)
class Requerente:
    """Quem pede sem ser da massa (na pensão, o dependente do falecido)."""

    nome: str
    cpf: str
    data_nascimento: date
    sexo: str
    municipio: str


@dataclass(frozen=True)
class Contato:
    """O que o formulário pede e a massa não tem."""

    rg: str
    endereco: str
    bairro: str
    cep: str
    telefone: str
    email: str
    estado_civil: str


def data_extenso(dia: date, cidade: str = "Cuiabá/MT") -> str:
    return f"{cidade}, {dia.day:02d} de {MESES[dia.month - 1]} de {dia.year}."


def cpf_formatado(cpf: str) -> str:
    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def _nacionalidade(sexo: str) -> str:
    return "BRASILEIRA" if sexo == "F" else "BRASILEIRO"


def _identificacao_curta(f: Folha, s: Segurado, c: Contato) -> None:
    """O bloco do DOC-36 e do DOC-38: requerente e, à parte, o vínculo."""
    f.texto("Identificação do(a) requerente:", negrito=True)
    f.campos(("Nome completo:", s.nome))
    f.campos(("Data de nasc:", f"{s.data_nascimento:%d/%m/%Y}"), ("CPF n.º:", cpf_formatado(s.cpf)))
    f.campos(("Endereço:", c.endereco))
    f.campos(("Bairro:", c.bairro), ("Cidade:", s.municipio))
    f.campos(("UF:", "MT"), ("CEP:", c.cep))
    f.campos(("E-mail:", c.email.upper()), ("Fone:", c.telefone))
    f.espaco(6)
    f.texto("Identificação do vínculo:", negrito=True)
    f.campos(("Cargo:", s.cargo or ""))
    f.campos(("Matrícula:", s.matricula), ("Órgão de lotação:", s.orgao_sigla))


def requerimento_padrao(
    s: Segurado, c: Contato, pedido: str, dia: date, *, executivo: bool, instituidor: str = ""
) -> Image.Image:
    f = Folha()
    f.cabecalho()
    f.titulo("REQUERIMENTO PADRÃO")
    f.texto("AO EXCELENTÍSSIMO SENHOR DIRETOR PRESIDENTE DO MTPREV;", negrito=True)
    f.espaco(8)
    f.texto("IDENTIFICAÇÃO DO(A) REQUERENTE (LETRA DE FORMA)", negrito=True)
    f.campos(("NOME COMPLETO", s.nome))
    f.campos(("NACIONALIDADE", _nacionalidade(s.sexo)), ("ESTADO CIVIL", c.estado_civil))
    f.campos(
        ("DATA DE NASC.", f"{s.data_nascimento:%d/%m/%Y}"),
        ("RG N.º", c.rg),
        ("ÓRGÃO EMISSOR", "SSP/MT"),
    )
    f.campos(("CPF N.º", cpf_formatado(s.cpf)), ("MATRÍCULA", s.matricula))
    f.campos(("ENDEREÇO", c.endereco))
    f.campos(("BAIRRO", c.bairro), ("CIDADE", s.municipio))
    f.campos(("UF", "MT"), ("CEP", c.cep), ("FONE", c.telefone))
    f.campos(("E-MAIL", c.email.upper()))
    f.campos(("CARGO", s.cargo or ""), ("ÓRGÃO DE LOTAÇÃO", s.orgao_sigla))
    f.opcoes(
        ("APOSENTADO", s.situacao is SituacaoSegurado.INATIVO),
        ("PENSIONISTA", s.situacao is SituacaoSegurado.PENSIONISTA),
    )
    f.opcoes(("EXECUTIVO", executivo), ("OUTROS", not executivo))
    f.campos(("NOME DO GERADOR DO BENEFÍCIO", instituidor))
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
    f.assinatura(data_extenso(dia, "Cuiabá"), s.nome, "Assinatura do(a) Requerente")
    return f.concluir()


def requerimento_pensao(
    r: Requerente, c: Contato, dia: date, falecido: Segurado, obito: date, qualidade: str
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
        ("ESTADO CIVIL", c.estado_civil),
        ("DATA DE NASCIMENTO", f"{r.data_nascimento:%d/%m/%Y}"),
    )
    f.campos(("CPF N.º", cpf_formatado(r.cpf)), ("RG N.º", c.rg), ("ÓRGÃO EXP.", "SSP/MT"))
    f.campos(("ENDEREÇO", c.endereco))
    f.campos(("BAIRRO", c.bairro))
    f.campos(("CIDADE", r.municipio), ("UF", "MT"), ("CEP", c.cep))
    f.campos(("TELEFONE", c.telefone), ("TELEFONE", ""))
    f.campos(("E-MAIL", c.email.upper()))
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
    f.assinatura(data_extenso(dia), r.nome, "Assinatura do(a) Requerente")
    return f.concluir()


def requerimento_ctc(s: Segurado, c: Contato, dia: date, *, segunda_via: bool) -> Image.Image:
    f = Folha()
    f.cabecalho()
    f.titulo("REQUERIMENTO DE", "CERTIDÃO DE TEMPO DE CONTRIBUIÇÃO (CTC)")
    f.texto("1. TIPO DE SOLICITAÇÃO", negrito=True)
    f.opcoes(("1ª Via", not segunda_via), ("2ª Via por Extravio", segunda_via), ("Revisão", False))
    f.texto("2. DADOS DO REQUERENTE", negrito=True)
    f.campos(("Nome Completo:", s.nome))
    f.campos(("Matrícula:", s.matricula), ("CPF:", cpf_formatado(s.cpf)))
    f.campos(
        ("RG:", c.rg),
        ("Órgão Exp.:", "SSP/MT"),
        ("Data Nasc.:", f"{s.data_nascimento:%d/%m/%Y}"),
    )
    f.opcoes(("M", s.sexo == "M"), ("F", s.sexo == "F"))
    f.campos(("E-mail:", c.email.upper()))
    f.campos(("1. Telefone/Celular:", c.telefone), ("2. Telefone/Celular:", ""))
    f.espaco()
    f.texto("3. DESTINAÇÃO DA CTC (Obrigatório - Marque apenas uma opção)", negrito=True)
    f.texto("(Informe o regime onde você irá solicitar a sua aposentadoria)", tamanho=16)
    f.opcoes(("Regime Geral de Previdência Social (INSS) – CNPJ: 29.979.036/0001-40", True))
    f.opcoes(("Regime Próprio (RPPS) Estadual", False))
    f.opcoes(("Regime Próprio (RPPS) Municipal", False))
    f.opcoes(("Regime Próprio (RPPS) Federal", False))
    f.espaco(40)
    f.assinatura(data_extenso(dia), s.nome, "Assinatura do(a) Requerente")
    return f.concluir()


def requerimento_pericia(s: Segurado, c: Contato, dia: date, finalidade: str) -> Image.Image:
    f = Folha()
    f.cabecalho(DIPREV, CPMP)
    f.titulo("REQUERIMENTO")
    f.texto("AO EXCELENTÍSSIMO SENHOR DIRETOR PRESIDENTE DO MTPREV;", negrito=True)
    f.espaco(8)
    _identificacao_curta(f, s, c)
    f.espaco(6)
    f.texto(
        "Vem mui respeitosamente solicitar de Vossa Excelência avaliação médica pericial para "
        "instrução de processo de concessão de:"
    )
    for opcao in PERICIAS:
        f.opcoes((opcao, opcao == finalidade))
    f.espaco()
    f.texto("Nestes termos, pede deferimento.")
    f.espaco()
    f.assinatura(data_extenso(dia), s.nome, "Assinatura do(a) Requerente")
    return f.concluir()


def requerimento_tributario(s: Segurado, c: Contato, dia: date, inicio: date) -> Image.Image:
    f = Folha()
    f.cabecalho(
        "Diretoria de Benefícios Previdenciários – DIPREV",
        "Superintendência de Concessão de Benefícios – SCB",
        CPMP,
    )
    f.titulo("REQUERIMENTO DE BENEFÍCIOS TRIBUTÁRIOS SOBRE PROVENTOS")
    f.texto("AO EXCELENTÍSSIMO SENHOR DIRETOR PRESIDENTE DO MTPREV;", negrito=True)
    f.espaco(8)
    _identificacao_curta(f, s, c)
    f.opcoes(
        ("Aposentado", s.situacao is SituacaoSegurado.INATIVO),
        ("Pensionista", s.situacao is SituacaoSegurado.PENSIONISTA),
    )
    f.texto(
        "Vem, respeitosamente, à presença de Vossa Excelência requerer a realização de avaliação "
        "médica pericial para fins de instrução de processo de concessão de:"
    )
    f.opcoes(
        (
            "Isenção de Imposto de Renda e Imunidade da Contribuição Previdenciária (até limite "
            "máximo dos benefícios do RGPS).",
            True,
        )
    )
    f.campos(("Data de início pleiteada:", f"{inicio:%d/%m/%Y}"))
    f.campos(("Documento comprobatório da data de início:", "LAUDO MÉDICO E EXAMES DA ÉPOCA"))
    f.texto("Das Responsabilidades do Requerente", negrito=True, tamanho=17)
    f.texto(
        "Reconheço ser de minha responsabilidade realizar o agendamento da perícia no prazo de "
        "até 05 (cinco) dias, contados da data do protocolo.",
        tamanho=16,
    )
    f.texto("AUTORIZAÇÃO PARA REVELAÇÃO DO DIAGNÓSTICO MÉDICO", negrito=True, tamanho=17)
    f.opcoes(("Autorizo", True), ("Não autorizo", False))
    f.texto("Nestes termos, pede deferimento.")
    f.assinatura(
        data_extenso(dia, s.municipio.title()), s.nome, "Assinatura por extenso do requerente"
    )
    return f.concluir()


def termo_de_consentimento(
    nome: str, cpf: str, sexo: str, c: Contato, municipio: str, dia: date
) -> Image.Image:
    f = Folha()
    f.cabecalho()
    f.titulo("TERMO DE CIÊNCIA E CONSENTIMENTO", "DE USO DE DADOS PESSOAIS")
    f.texto("Eu,")
    f.preenchido(f"{nome}, {_nacionalidade(sexo)}, {c.estado_civil}")
    f.texto(f"inscrito(a) no CPF sob o n.º {cpf_formatado(cpf)}, residente e domiciliado(a) à")
    f.preenchido(f"{c.endereco}, {c.bairro}, {municipio}-MT")
    f.texto(
        "declaro estar ciente de que os dados pessoais fornecidos serão tratados em conformidade "
        "com a Lei Geral de Proteção de Dados Pessoais (LGPD) - Lei n.º 13.709/2018. "
        "Compreendo que:"
    )
    for item in (
        "1. Finalidade do Tratamento: os dados serão usados para os fins previdenciários deste "
        "requerimento.",
        "2. Compartilhamento: os dados poderão ser compartilhados com outros órgãos públicos, "
        "quando necessário à execução do serviço.",
        "3. Segurança: serão adotadas medidas para proteger os dados contra acesso não autorizado.",
        "4. Direitos do Titular: posso pedir acesso, correção e exclusão dos dados e revogar este "
        "consentimento, por solicitação formal.",
        "5. Retenção: os dados ficam guardados pelo prazo necessário, respeitados os prazos "
        "legais.",
    ):
        f.texto(item, tamanho=17)
    f.espaco()
    f.texto(
        "Declaro que li e compreendi as informações acima e consinto, de forma livre e "
        "inequívoca, com o tratamento dos meus dados pessoais nos termos indicados."
    )
    f.espaco(30)
    f.assinatura(data_extenso(dia, "Cuiabá"), nome, "Assinatura do requerente/Representante legal")
    return f.concluir()

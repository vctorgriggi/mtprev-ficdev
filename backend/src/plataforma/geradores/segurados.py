import random
from datetime import date, timedelta

from plataforma.contratos.enums import Plano, SituacaoSegurado
from plataforma.contratos.segurado import Segurado
from plataforma.geradores.parametros import Carreira, Parametros
from plataforma.geradores.sorteio import escalar, sortear

# Os pensionistas civis vêm todos lançados sob o MTPrev no DRAA, sem o Poder do instituidor.
ORGAO_PENSIONISTA_CIVIL = "MTPREV"


def cpf_ficticio(base: int) -> str:
    """Nove dígitos de `base` mais dois verificadores, o segundo errado de propósito: o contrato
    `Segurado` recusa CPF que possa existir."""
    numeros = [int(c) for c in f"{base:09d}"]
    for tamanho in (9, 10):
        soma = sum(n * peso for n, peso in zip(numeros, range(tamanho + 1, 1, -1), strict=False))
        numeros.append(soma * 10 % 11 % 10)
    numeros[10] = (numeros[10] + 1) % 10
    return "".join(map(str, numeros))


def total(p: Parametros, escala: float = 1.0) -> int:
    return sum(escalar(n, escala) for por in p.massa.values() for n in por.values())


def _nascimento(
    p: Parametros, rng: random.Random, plano: Plano, situacao: SituacaoSegurado
) -> date:
    faixas = p.idade[situacao]
    menor, maior = sortear(rng, dict(zip(faixas.faixas, faixas.de(plano), strict=True)))
    idade = rng.randint(menor, maior)
    aniversario = p.data_base.replace(year=p.data_base.year - idade)
    return aniversario - timedelta(days=rng.randrange(365))


def _lotacao(
    p: Parametros, rng: random.Random, plano: Plano, situacao: SituacaoSegurado
) -> tuple[str, str | None]:
    """(órgão, cargo). Pensionista não tem cargo."""
    pensionista = situacao is SituacaoSegurado.PENSIONISTA
    if plano is Plano.MILITAR:
        orgao = sortear(rng, p.orgao_militar)
        return orgao, None if pensionista else rng.choice(p.cargos[orgao])
    if pensionista:
        return ORGAO_PENSIONISTA_CIVIL, None
    match sortear(rng, p.carreira_civil):
        case Carreira.PROFESSOR_EDUCACAO_BASICA:
            orgao = "SEDUC"
        case Carreira.PROFESSOR_ENSINO_SUPERIOR:
            orgao = "UNEMAT"
        case Carreira.MAGISTRADO_MEMBRO:
            poderes = {k: v for k, v in p.poder_civil.items() if k in p.cargo_membro}
            orgao = sortear(rng, poderes)
            return orgao, p.cargo_membro[orgao]
        case Carreira.DEMAIS_SERVIDORES:
            poder = sortear(rng, p.poder_civil)
            orgao = sortear(rng, p.orgao_executivo) if poder == "Executivo" else poder
    return orgao, rng.choice(p.cargos.get(orgao, p.cargos["administracao"]))


def gerar_segurados(p: Parametros, escala: float = 1.0) -> list[Segurado]:
    """A massa do DRAA na proporção `escala` (1 = 1:1), em ordem aleatória: a matrícula não
    entrega o plano nem a situação."""
    rng = random.Random(p.semente)
    grupos = [
        (plano, situacao)
        for plano, por in p.massa.items()
        for situacao, n in por.items()
        for _ in range(escalar(n, escala))
    ]
    rng.shuffle(grupos)
    # Base de nove dígitos a partir de 10^8: única por pessoa e longe dos CPFs da demonstração.
    bases = rng.sample(range(10**8, 10**9), len(grupos))
    pesos_municipio = {m.nome: m.pop for m in p.municipios}
    segurados = []
    for numero, ((plano, situacao), base) in enumerate(zip(grupos, bases, strict=True), start=1):
        feminino = rng.random() < p.prob_feminino[plano][situacao]
        primeiro = rng.choice(p.nomes.femininos if feminino else p.nomes.masculinos)
        orgao, cargo = _lotacao(p, rng, plano, situacao)
        segurados.append(
            Segurado(
                matricula=f"{p.prefixo_matricula}{numero:06d}",
                # Em letra de forma, como os formulários do MTPrev pedem e o órgão registra.
                nome=" ".join([primeiro, *rng.sample(p.nomes.sobrenomes, 2)]).upper(),
                cpf=cpf_ficticio(base),
                data_nascimento=_nascimento(p, rng, plano, situacao),
                sexo="F" if feminino else "M",
                plano=plano,
                situacao=situacao,
                orgao_sigla=orgao,
                cargo=cargo,
                municipio=sortear(rng, pesos_municipio),
            )
        )
    return segurados

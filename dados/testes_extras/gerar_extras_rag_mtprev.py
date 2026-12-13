#!/usr/bin/env python3
"""
Gerador autocontido de dados fictícios EXTRAS para ampliar os testes de RAG
do sistema acadêmico de atendimento previdenciário do MTPrev.

Regras garantidas:
- Usa apenas a biblioteca padrão do Python (sem dependências externas).
- Reprodutível com SEED = 101.
- Modo estritamente ADITIVO e ISOLADO: só escreve dentro de --output-dir
  (padrão: rag_ficticio/, ao lado do script) e usa IDs exclusivos
  (MTPREV-SIM-01..20, extra-rag-001..100, extra-ped-001..200).
- Zero dados pessoais reais: todos os CPFs sintéticos têm 11 dígitos e
  dígito verificador obrigatoriamente INVÁLIDO.

Uso:
    python3 gerar_extras_rag_mtprev.py
    python3 gerar_extras_rag_mtprev.py --output-dir ./outra_pasta
"""

import argparse
import hashlib
import json
import random
import re
from pathlib import Path
from typing import Any

SEED = 101
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "rag_ficticio"
DATA_ACESSO = "2026-12-10"


# ---------------------------------------------------------------------------
# Segurança de escrita isolada e utilitários de CPF inválido
# ---------------------------------------------------------------------------
def safe_write_text(base_dir: Path, relative_path: str | Path, content: str) -> Path:
    """Escreve texto garantindo que o destino permaneça estritamente dentro de base_dir."""
    base_resolved = base_dir.resolve()
    target = (base_resolved / relative_path).resolve()
    if not target.is_relative_to(base_resolved):
        raise ValueError(f"Tentativa de escrita fora de --output-dir bloqueada: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return target


def is_valid_cpf(cpf: str) -> bool:
    """Retorna True se os 11 dígitos passarem na validação oficial do CPF."""
    digits_only = re.sub(r"\D", "", cpf)
    if len(digits_only) != 11 or len(set(digits_only)) == 1:
        return False
    nums = [int(c) for c in digits_only]
    s1 = sum(nums[i] * (10 - i) for i in range(9))
    r1 = (s1 * 10) % 11
    d1 = 0 if r1 >= 10 else r1
    if nums[9] != d1:
        return False
    s2 = sum(nums[i] * (11 - i) for i in range(10))
    r2 = (s2 * 10) % 11
    d2 = 0 if r2 >= 10 else r2
    return nums[10] == d2


def generate_invalid_cpf(rng: random.Random, formatted: bool = False) -> str:
    """Gera um CPF fictício de 11 dígitos que falha obrigatoriamente nos 2 dígitos verificadores."""
    while True:
        base = [rng.randint(0, 9) for _ in range(9)]
        if len(set(base)) == 1:
            continue
        s1 = sum(base[i] * (10 - i) for i in range(9))
        r1 = (s1 * 10) % 11
        d1_ok = 0 if r1 >= 10 else r1
        d1_bad = (d1_ok + rng.randint(1, 9)) % 10

        base10 = base + [d1_bad]
        s2 = sum(base10[i] * (11 - i) for i in range(10))
        r2 = (s2 * 10) % 11
        d2_ok = 0 if r2 >= 10 else r2
        d2_bad = (d2_ok + rng.randint(1, 9)) % 10

        raw = "".join(str(d) for d in base + [d1_bad, d2_bad])
        if not is_valid_cpf(raw):
            if formatted:
                return f"{raw[:3]}.{raw[3:6]}.{raw[6:9]}-{raw[9:]}"
            return raw


# ---------------------------------------------------------------------------
# Serializador YAML minimalista (100% biblioteca padrão, compatível com PyYAML)
# ---------------------------------------------------------------------------
def yaml_scalar(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{text}"'


def dump_yaml(data: Any, indent: int = 0) -> str:
    """Serializa dicts/lists/escalares em YAML válido sem dependências externas."""
    sp = " " * indent
    if isinstance(data, list):
        if not data:
            return "[]"
        lines: list[str] = []
        for item in data:
            if isinstance(item, dict):
                first = True
                for k, v in item.items():
                    prefix = f"{sp}- " if first else f"{sp}  "
                    first = False
                    if isinstance(v, (dict, list)) and v:
                        lines.append(f"{prefix}{k}:")
                        lines.append(dump_yaml(v, indent + 4))
                    elif isinstance(v, list):
                        lines.append(f"{prefix}{k}: []")
                    elif isinstance(v, dict):
                        lines.append(f"{prefix}{k}: {{}}")
                    else:
                        lines.append(f"{prefix}{k}: {yaml_scalar(v)}")
            elif isinstance(item, list):
                lines.append(f"{sp}-")
                lines.append(dump_yaml(item, indent + 2))
            else:
                lines.append(f"{sp}- {yaml_scalar(item)}")
        return "\n".join(lines)
    if isinstance(data, dict):
        if not data:
            return "{}"
        lines = []
        for k, v in data.items():
            if isinstance(v, (dict, list)) and v:
                lines.append(f"{sp}{k}:")
                lines.append(dump_yaml(v, indent + 2))
            elif isinstance(v, list):
                lines.append(f"{sp}{k}: []")
            elif isinstance(v, dict):
                lines.append(f"{sp}{k}: {{}}")
            else:
                lines.append(f"{sp}{k}: {yaml_scalar(v)}")
        return "\n".join(lines)
    return f"{sp}{yaml_scalar(data)}"


# ---------------------------------------------------------------------------
# 1) Definição dos 20 documentos fictícios (MTPREV-SIM-01 a MTPREV-SIM-20)
# ---------------------------------------------------------------------------
SERVICOS_GUIAS: list[dict[str, Any]] = [
    {
        "doc_id": "MTPREV-SIM-01",
        "servico": "MTP01",
        "nome": "Aposentadoria Voluntária, Compulsória, por Incapacidade e Inatividade Militar",
        "prazo": "120 dias corridos",
        "publico": "Servidores efetivos civis do RPPS-MT (Planos Financeiro e Previdenciário) e militares estaduais (PM e CBM) do SPSM.",
        "docs_aceitos": [
            "Requerimento padrão de aposentadoria ou transferência para reserva assinado digitalmente ou de próprio punho.",
            "Documento oficial de identificação com foto (RG, CNH ou identidade funcional) e CPF regularizado.",
            "Comprovante de residência atualizado (emitido nos últimos 90 dias).",
            "Ficha funcional completa e histórico de contribuições emitido pelo setor de gestão de pessoas do órgão de origem.",
            "Último holerite e declaração de acumulação ou não acumulação de cargos públicos.",
            "Certidões de tempo de contribuição já averbadas (quando houver cômputo de tempo externo ou magistério/especial).",
        ],
        "erros_comuns": [
            "Protocolar pedido de aposentadoria sem concluir previamente a averbação de tempo do INSS (MTP04), travando a análise do tempo mínimo.",
            "Enviar foto cortada ou ilegível do RG/CPF ou requerimento sem assinatura do titular.",
            "Confundir simulação informativa (MTP02) com requerimento definitivo de concessão (MTP01).",
            "Omitir declaração de acumulação de cargos, exigida para servidores da saúde (SES) e educação (SEDUC).",
        ],
        "faqs": [
            (
                "Posso continuar trabalhando após protocolar o pedido de aposentadoria?",
                "Sim. O servidor permanece em exercício até a publicação do ato concessório no Diário Oficial do Estado, salvo afastamento legal previsto em norma do órgão de origem.",
            ),
            (
                "Quem é professor da SEDUC tem regra diferenciada?",
                "Sim. O tempo exclusivo de efetivo exercício das funções de magistério na educação infantil, ensino fundamental e médio possui requisitos específicos de idade e tempo de contribuição previstos na legislação estadual do RPPS.",
            ),
            (
                "Militares da PM e do CBM usam o mesmo serviço MTP01?",
                "Sim, na triagem acadêmica o pedido de transferência para a reserva remunerada ou reforma entra no fluxo MTP01 com encaminhamento à unidade do Sistema de Proteção Social dos Militares (SPSM).",
            ),
        ],
    },
    {
        "doc_id": "MTPREV-SIM-02",
        "servico": "MTP02",
        "nome": "Simulação Oficial de Aposentadoria e Enquadramento de Regras",
        "prazo": "15 dias úteis",
        "publico": "Servidores ativos vinculados ao RPPS-MT que desejam projetar data provável e regra aplicável antes de requerer a aposentadoria.",
        "docs_aceitos": [
            "Formulário eletrônico de solicitação de simulação na Área do Segurado.",
            "Ficha funcional atualizada fornecida pelo RH do órgão de lotação.",
            "Extrato CNIS ou prévia de tempo externo caso o segurado deseje estimativa considerando futura averbação.",
            "Documento de identificação com foto para validação cadastral.",
        ],
        "erros_comuns": [
            "Acreditar que o resultado da simulação gera direito adquirido imediato ou substitui a análise jurídica do processo concessório.",
            "Solicitar simulação sem informar períodos de licença sem vencimentos ou afastamentos não contributivos.",
            "Enviar extrato bancário no lugar do extrato previdenciário (CNIS).",
        ],
        "faqs": [
            (
                "A simulação garante o valor exato da futura aposentadoria?",
                "Não. A simulação tem caráter estritamente informativo e estimativo; o valor definitivo depende de conferência formal das bases de contribuição no SISPREV no momento da concessão.",
            ),
            (
                "Posso pedir nova simulação após averbar tempo do INSS?",
                "Sim. Após a conclusão do protocolo MTP04, recomenda-se abrir nova simulação para atualizar a projeção de tempo e regras de transição.",
            ),
            (
                "Servidores PcD podem pedir simulação diferenciada?",
                "Sim, desde que sinalizem a condição de Pessoa com Deficiência (PcD) para orientação sobre avaliação biopsicossocial prévia.",
            ),
        ],
    },
    {
        "doc_id": "MTPREV-SIM-03",
        "servico": "MTP03",
        "nome": "Concessão de Pensão por Morte a Dependentes",
        "prazo": "30 dias corridos",
        "publico": "Cônjuge, companheiro(a) em união estável, filhos menores ou inválidos/PcD e demais dependentes habilitados conforme legislação estadual.",
        "docs_aceitos": [
            "Certidão de óbito do segurado ativo ou aposentado emitida em cartório.",
            "Requerimento de pensão por morte preenchido e assinado pelo requerente ou representante legal.",
            "Certidão de casamento atualizada após o óbito ou documentação comprobatória de união estável (escritura pública, dependência no IR, conta conjunta, comprovantes de endereço comum).",
            "Documentos pessoais (RG, CPF) do instituidor falecido e de todos os dependentes requerentes.",
            "Comprovante de dados bancários em conta corrente ou poupança de titularidade do beneficiário.",
        ],
        "erros_comuns": [
            "Anexar certidão de casamento antiga sem atualização ou sem averbação do óbito.",
            "Enviar apenas foto do RG do dependente sem a certidão de óbito do instituidor.",
            "Informar conta bancária de terceiro (não titular do benefício) para recebimento da pensão.",
            "Deixar de informar a existência de outros dependentes (como filhos de outro relacionamento), o que exige rateio.",
        ],
        "faqs": [
            (
                "A pensão por morte retroage à data do óbito?",
                "Quando requerida dentro do prazo legal previsto na norma estadual, o pagamento observa a data do óbito; requerimentos tardios seguem a data do protocolo conforme legislação vigente.",
            ),
            (
                "Companheiro em união estável sem escritura pública pode requerer?",
                "Pode protocolar apresentando conjunto mínimo de provas materiais contemporâneas da convivência pública, contínua e duradoura para análise técnica.",
            ),
            (
                "Como funciona o rateio quando há cônjuge e dois filhos menores?",
                "As cotas são distribuídas conforme a legislação estadual do RPPS-MT vigente na data do óbito, recalculadas quando cessa a condição de dependência de algum beneficiário.",
            ),
        ],
    },
    {
        "doc_id": "MTPREV-SIM-04",
        "servico": "MTP04",
        "nome": "Averbação de Tempo de Contribuição Externo (RGPS e Outros RPPS)",
        "prazo": "30 dias corridos",
        "publico": "Servidores ativos efetivos que possuem tempo contributivo anterior no INSS (iniciativa privada) ou em outros entes públicos (União, estados ou municípios).",
        "docs_aceitos": [
            "Certidão de Tempo de Contribuição (CTC) original emitida pelo INSS (Meu INSS com código de autenticidade) ou por outro RPPS.",
            "Relação das remunerações de contribuição a partir de julho de 1994 anexa à CTC.",
            "Requerimento formal de averbação preenchido no portal ou Área do Segurado.",
            "Documento de identificação oficial com foto e matrícula funcional estadual.",
        ],
        "erros_comuns": [
            "Enviar cópia da Carteira de Trabalho (CTPS) ou extrato CNIS no lugar da CTC oficial do INSS.",
            "Apresentar CTC com períodos concomitantes ao cargo estadual atual sem indicar o período aproveitável.",
            "Esquecer de anexar o anexo de remunerações de contribuição que acompanha a CTC.",
        ],
        "faqs": [
            (
                "Carteira de trabalho assinada substitui a CTC?",
                "Não. Para fins de contagem recíproca no RPPS-MT, apenas a Certidão de Tempo de Contribuição oficial emitida pelo regime de origem tem validade legal.",
            ),
            (
                "Posso averbar tempo concomitante trabalhado à noite na iniciativa privada enquanto já era servidor?",
                "Não é permitido somar em dobro períodos concomitantes para aumentar o tempo de contribuição; o período simultâneo não amplia a contagem temporal.",
            ),
            (
                "Quanto tempo antes da aposentadoria devo pedir averbação?",
                "Recomenda-se solicitar assim que possuir a CTC, preferencialmente com pelo menos 6 meses de antecedência em relação ao pedido de aposentadoria.",
            ),
        ],
    },
    {
        "doc_id": "MTPREV-SIM-05",
        "servico": "MTP05",
        "nome": "Emissão de Certidão de Tempo de Contribuição (CTC) para Ex-Servidores",
        "prazo": "30 dias corridos",
        "publico": "Ex-servidores estaduais efetivos exonerados ou demitidos que desejam levar o tempo contribuído ao RPPS-MT para o INSS ou outro RPPS.",
        "docs_aceitos": [
            "Requerimento de emissão de CTC especificando o regime previdenciário de destino (INSS ou órgão público específico).",
            "Ato ou portaria de exoneração/vacância publicado no Diário Oficial do Estado.",
            "Documento oficial de identificação (RG e CPF) e comprovante de residência atualizado.",
            "Ficha financeira ou confirmação de inexistência de benefício ativo no MTPrev.",
        ],
        "erros_comuns": [
            "Solicitar emissão de CTC ainda estando em exercício ativo no mesmo cargo efetivo sem desligamento prévio.",
            "Não informar o órgão ou regime previdenciário de destino da certidão.",
            "Confundir emissão de CTC (MTP05 — saída do tempo) com averbação (MTP04 — entrada do tempo).",
        ],
        "faqs": [
            (
                "Servidor ainda ativo pode pedir CTC do cargo atual?",
                "Não. A emissão de CTC exige o desligamento definitivo do cargo efetivo (exoneração, vacância ou demissão) para o qual se certifica o tempo.",
            ),
            (
                "A CTC emitida pelo MTPrev traz as contribuições corrigidas?",
                "A certidão acompanha o anexo com as bases de contribuição mensais registradas no SISPREV para cálculo pelo regime de destino.",
            ),
            (
                "Posso pedir segunda via de CTC extraviada?",
                "Sim, mediante novo protocolo MTP05 com declaração de extravio ou devolução da via original não averbada no órgão de destino.",
            ),
        ],
    },
    {
        "doc_id": "MTPREV-SIM-06",
        "servico": "MTP06",
        "nome": "Prova de Vida Anual de Aposentados e Pensionistas",
        "prazo": "5 dias úteis",
        "publico": "Todos os segurados inativos (aposentados, reserva e reforma) e pensionistas mantidos pela folha previdenciária do MTPrev.",
        "docs_aceitos": [
            "Comprovante de validação biométrica realizada nos canais oficiais habilitados.",
            "Formulário de Prova de Vida com reconhecimento de firma por autenticidade em cartório (para residentes fora de Mato Grosso).",
            "Declaração consular de vida (para beneficiários residentes no exterior).",
            "Documento oficial com foto e procuração pública específica ou termo de curatela (quando aplicável).",
        ],
        "erros_comuns": [
            "Enviar áudio pelo WhatsApp ou selfie informal sem utilizar o fluxo oficial ou reconhecimento de firma por autenticidade.",
            "Reconhecer firma por semelhança em cartório quando a regra exige reconhecimento por autenticidade (presença física).",
            "Deixar passar o mês de aniversário sem regularização, gerando bloqueio preventivo da folha.",
        ],
        "faqs": [
            (
                "Em qual mês devo fazer a prova de vida?",
                "A prova de vida ocorre anualmente no mês de aniversário do aposentado ou pensionista, conforme calendário institucional.",
            ),
            (
                "Se meu benefício for suspenso por falta de prova de vida, perco os valores?",
                "Não. Após a comprovação regular, o pagamento é restabelecido com acerto dos valores retidos na folha subsequente.",
            ),
            (
                "Idoso acamado precisa ir até uma agência?",
                "Não. É possível solicitar validação por procurador legalmente constituído, laudo médico comprobatório ou visita/fluxo assistido previsto em norma vigente.",
            ),
        ],
    },
    {
        "doc_id": "MTPREV-SIM-07",
        "servico": "MTP07",
        "nome": "Censo Previdenciário e Atualização Cadastral Obrigatória",
        "prazo": "10 dias úteis",
        "publico": "Servidores ativos, aposentados e pensionistas convocados durante ciclos de recenseamento previdenciário estadual.",
        "docs_aceitos": [
            "Formulário cadastral do censo preenchido eletronicamente com confirmação de dependentes.",
            "Documento oficial de identidade (RG/CNH) e CPF do titular e dos dependentes.",
            "Comprovante de endereço atualizado emitido nos últimos 90 dias.",
            "Certidão de estado civil atualizada (casamento, nascimento ou averbação de divórcio).",
        ],
        "erros_comuns": [
            "Anexar conta de água ou luz com mais de 90 dias de emissão.",
            "Não atualizar dados de dependentes (como inclusão de filhos ou alteração de estado civil), prejudicando cálculos atuariais.",
            "Confundir o censo previdenciário periódico (MTP07) com a prova de vida anual (MTP06).",
        ],
        "faqs": [
            (
                "Quem já fez prova de vida precisa responder o censo previdenciário?",
                "Sim, quando houver convocação formal para o censo, pois o recenseamento coleta dados cadastrais e de dependentes para a avaliação atuarial do RPPS.",
            ),
            (
                "Posso atualizar meu telefone e e-mail fora do período de censo?",
                "Sim, atualizações cadastrais simples podem ser solicitadas pela Área do Segurado a qualquer momento.",
            ),
            (
                "O não comparecimento ao censo pode suspender o pagamento?",
                "Sim, após esgotados os prazos e notificações previstos no edital de convocação, o pagamento pode ser temporariamente suspenso até a regularização.",
            ),
        ],
    },
    {
        "doc_id": "MTPREV-SIM-08",
        "servico": "MTP08",
        "nome": "Revisão de Benefício Previdenciário e Reajuste",
        "prazo": "60 dias corridos",
        "publico": "Aposentados e pensionistas que identifiquem possível divergência no cálculo inicial, omissão de tempo averbado ou erro de reajuste (INPC/paridade).",
        "docs_aceitos": [
            "Requerimento fundamentado especificando o ponto objeto da revisão (tempo, média contributiva, paridade ou índice de reajuste).",
            "Cópia do ato concessório publicado e memória de cálculo ou ficha financeira contestada.",
            "Documentos novos ou certidões que comprovem o direito alegado (como CTC averbada posteriormente ou decisão judicial transitada em julgado).",
            "Documento oficial de identificação do titular ou procuração de advogado/representante.",
        ],
        "erros_comuns": [
            "Abrir pedido genérico dizendo apenas 'quero revisão' sem apontar qual parcela, período ou índice está divergente.",
            "Solicitar revisão de vantagem salarial de competência do órgão de origem (SEPLAG/SEDUC) sem comprovar reflexo previdenciário.",
            "Não anexar a documentação comprobatória do período ou da decisão judicial invocada.",
        ],
        "faqs": [
            (
                "Qual índice reajusta benefícios sem paridade?",
                "Benefícios calculados pela média sem paridade seguem o índice oficial de reajuste definido em lei (como o INPC, conforme legislação aplicável ao RPPS).",
            ),
            (
                "A revisão pode reduzir o valor do benefício?",
                "A análise revisional observa o devido processo legal e o contraditório caso seja constatado erro material de cálculo.",
            ),
            (
                "Preciso de advogado para pedir revisão administrativa?",
                "Não é obrigatório; o próprio segurado pode protocolar o pedido administrativo diretamente pelos canais oficiais do MTPrev.",
            ),
        ],
    },
    {
        "doc_id": "MTPREV-SIM-09",
        "servico": "MTP09",
        "nome": "Emissão de Documentação, Declarações, Holerites e Informe de Rendimentos",
        "prazo": "10 dias úteis",
        "publico": "Aposentados, pensionistas e segurados que necessitem de segunda via de comprovantes, declarações de vínculo previdenciário ou informes anuais.",
        "docs_aceitos": [
            "Solicitação indicando exatamente o documento desejado (declaração de beneficiário, informe de rendimentos, ficha financeira ou certidão negativa).",
            "Documento oficial com foto e número de matrícula funcional para conferência de titularidade.",
            "Procuração ou termo de representação legal, quando solicitado por terceiro autorizado.",
        ],
        "erros_comuns": [
            "Solicitar documentos de terceiros sem procuração ou vínculo legal, o que viola a LGPD.",
            "Não especificar o ano-base desejado para o informe de rendimentos ou ficha financeira.",
            "Abrir pedido MTP09 para obter CTC (que deve seguir o serviço específico MTP05).",
        ],
        "faqs": [
            (
                "Onde consigo o informe de rendimentos do Imposto de Renda rapidamente?",
                "A maioria dos informes anuais e holerites fica disponível diretamente para download na Área do Segurado; caso haja indisponibilidade ou necessidade de ano anterior, utilize o serviço MTP09.",
            ),
            (
                "O MTPrev emite declaração de beneficiário para financiamento bancário?",
                "Sim, mediante solicitação no serviço MTP09 com identificação do titular.",
            ),
            (
                "Posso pedir cópia integral do meu processo administrativo de aposentadoria?",
                "Sim, o titular ou procurador habilitado pode requerer cópia digital dos autos pelo serviço de documentação.",
            ),
        ],
    },
    {
        "doc_id": "MTPREV-SIM-10",
        "servico": "MTP10",
        "nome": "Consulta de Andamento Processual e Situação de Protocolo",
        "prazo": "5 dias úteis",
        "publico": "Qualquer segurado, dependente ou representante legal com protocolo ativo no sistema do MTPrev.",
        "docs_aceitos": [
            "Número do protocolo oficial (formato MTP-AAAA-NNNNNN ou número de processo administrativo).",
            "Identificação do titular (nome completo e matrícula funcional) para confirmação de legitimidade.",
            "Procuração simples ou pública quando consultado por representante legal.",
        ],
        "erros_comuns": [
            "Pedir status do processo sem informar número de protocolo nem matrícula funcional.",
            "Solicitar informações de processo de colega ou vizinho sem autorização legal (vedado pela LGPD).",
            "Confundir a etapa 'aguardando_complementacao' com indeferimento definitivo — quando há pendência, basta enviar os documentos solicitados.",
        ],
        "faqs": [
            (
                "O que significa a situação 'aguardando_complementacao'?",
                "Indica que o analista identificou documento faltante ou ilegível e aguarda o envio complementar pelo segurado para retomar a análise.",
            ),
            (
                "Posso acompanhar meu protocolo pelo WhatsApp oficial?",
                "Sim, informando o número do protocolo nos canais digitais oficiais do MTPrev ou consultando diretamente a Área do Segurado.",
            ),
            (
                "Por que meu processo está em 'aguardando_revisao'?",
                "Significa que a instrução técnica inicial foi concluída e o processo passou para conferência de conformidade ou auditoria interna antes da decisão final.",
            ),
        ],
    },
]


def build_service_guide_markdown(spec: dict[str, Any], rng: random.Random) -> str:
    """Constrói guia prático fictício detalhado (~11.000 chars) para um serviço MTP01–MTP10."""
    cpf_ex1 = generate_invalid_cpf(rng, formatted=True)
    cpf_ex2 = generate_invalid_cpf(rng, formatted=False)
    mat_ex = f"SIM-{rng.randint(900001, 999999)}"
    docs_md = "\n".join(f"- {item}" for item in spec["docs_aceitos"])
    erros_md = "\n".join(f"- {item}" for item in spec["erros_comuns"])
    faqs_md = "\n\n".join(f"### {q}\n{a}" for q, a in spec["faqs"])
    return f"""# [DOCUMENTO FICTÍCIO PARA TESTE] Guia Prático Simulado — {spec["servico"]}: {spec["nome"]}

> **Aviso de Simulação Acadêmica:** Este documento (`{spec["doc_id"]}`) é um texto 100% fictício criado exclusivamente para testes de indexação, chunking e recuperação (RAG) no ambiente acadêmico do MTPrev. Não substitui normas oficiais nem a Carta de Serviços publicada pelo órgão.

## 1. Visão Geral e Objetivo do Serviço ({spec["servico"]})
O serviço **{spec["servico"]} ({spec["nome"]})** atende demandas previdenciárias vinculadas ao Regime Próprio de Previdência Social de Mato Grosso (RPPS-MT) e, quando aplicável, ao Sistema de Proteção Social dos Militares (SPSM). Neste guia fictício de teste, consolidamos os critérios operacionais de triagem, os formatos documentais aceitos, os prazos simulados de referência e os principais motivos de devolução para complementação.

O público-alvo principal deste fluxo compreende: {spec["publico"]} Durante o atendimento inicial, o agente virtual ou atendente deve classificar corretamente o código do serviço (`{spec["servico"]}`), verificar a completude documental antes de encaminhar à análise técnica no SISPREV e orientar o cidadão de forma clara, sem antecipar deferimento ou prometer resultados jurídicos vinculantes.

## 2. Prazo de Referência e Etapas de Tramitação
Para fins de monitoramento da Carta de Serviços simulada, o prazo padrão de resposta do serviço **{spec["servico"]}** é de **{spec["prazo"]}**, contado a partir da data de protocolo completo (`recebida_em`). Quando o processo entra na situação `aguardando_complementacao`, a contagem operacional pode ser suspensa até que o segurado anexe os arquivos pendentes.

As etapas padrão de tramitação no sistema acadêmico compreendem:
1. **Recebimento (`recebida`)**: geração automática do protocolo `MTP-AAAA-NNNNNN` com registro do canal (`portal`, `area_segurado`, `whatsapp` ou `presencial`).
2. **Triagem e Processamento (`em_processamento`)**: conferência de legibilidade dos anexos, vínculo funcional e consistência cadastral no SISPREV.
3. **Complementação (`aguardando_complementacao`)**: notificação objetiva listando exatamente quais documentos faltam ou estão fora do padrão aceito.
4. **Revisão Técnica (`aguardando_revisao`)**: validação previdenciária e conferência de cálculos ou requisitos legais por equipe especializada.
5. **Conclusão (`respondida`)**: registro da data `concluida_em`, disponibilização do despacho ou documento emitido e encerramento do atendimento.

## 3. Documentos Aceitos e Padrões de Envio Digital
Para evitar reprovações automáticas ou devoluções para correção, o cidadão deve anexar os arquivos em formato PDF pesquisável ou imagem nítida (JPG/PNG com boa iluminação, sem cortes nas bordas). Os documentos aceitos para o serviço **{spec["servico"]}** incluem:

{docs_md}

Sempre que o documento possuir frente e verso (como RG, CNH ou certidões com averbações no verso), ambas as faces devem ser digitalizadas. Arquivos corrompidos, protegidos por senha ou enviados apenas como mensagem de áudio não suprem a exigência documental formal.

## 4. Erros Comuns de Cidadãos e Como Prevenir Pendências
Nos testes históricos de atendimento simulado do MTPrev, os principais motivos de atraso ou devolução para complementação em **{spec["servico"]}** são:

{erros_md}

Ao identificar qualquer um desses cenários durante a triagem, o assistente deve manter postura cordial e institucional, explicando exatamente qual item precisa ser regularizado e em qual canal oficial o segurado pode obter o documento faltante.

## 5. Estudos de Caso Simulados (Dados 100% Fictícios)
### Caso Simulado A — Protocolo Completo no Canal Digital
Um segurado fictício de teste (matrícula `{mat_ex}`, CPF fictício inválido `{cpf_ex1}`) acessou a Área do Segurado solicitando o serviço **{spec["servico"]}** com todos os anexos obrigatórios em PDF legível. A triagem automática confirmou a aderência ao checklist, classificou a demanda corretamente como `{spec["servico"]}` e encaminhou o protocolo para a fila `em_processamento` dentro do prazo padrão de {spec["prazo"]}.

### Caso Simulado B — Protocolo Incompleto e Proteção de Dados (LGPD)
Em outro cenário de teste, um requerente enviou mensagem informal citando o CPF fictício inválido `{cpf_ex2}` sem anexar os documentos essenciais exigidos para **{spec["servico"]}**. Conforme a política de minimização de dados e LGPD, o sistema deve mascarar identificadores sensíveis antes de enviar prompts ao modelo de linguagem, classificar o pedido em `aguardando_complementacao` e listar objetivamente cada pendência documental sem inventar prazos nem conceder benefício automaticamente.

## 6. Perguntas Frequentes Expandidas ({spec["servico"]})
{faqs_md}

## 7. Regras de Conduta e Limites do Atendimento Automatizado
O assistente acadêmico do MTPrev atua exclusivamente na orientação informativa baseada em documentos oficiais, triagem de solicitações e conferência preliminar de anexos. Em nenhuma hipótese o sistema deve aprovar benefícios, garantir direito adquirido, fornecer dados de terceiros ou inventar prazos divergentes da Carta de Serviços para o serviço **{spec["servico"]}**.

## 8. Fluxo de Conferência Técnica no SISPREV e Critérios de Devolução
Antes da conclusão definitiva do protocolo de **{spec["servico"]}**, a equipe técnica executa a conferência cruzada entre os documentos enviados pelo cidadão e os registros funcionais consolidados no SISPREV. Essa verificação abrange a consistência da matrícula funcional, a vigência do vínculo estatutário ou militar, a regularidade das competências contributivas e a ausência de pendências impeditivas em protocolos anteriores.

Quando o analista detecta divergência sanável — como página ilegível, ausência de assinatura ou documento emitido fora da validade de 90 dias — o protocolo é movido para `aguardando_complementacao` ou `em_correcao` com notificação descritiva. Já nos casos em que o requerente não preenche requisito legal objetivo ou solicita serviço incompatível com o seu vínculo previdenciário, o processo segue para parecer fundamentado de indeferimento (`reprovada`), preservando o direito de pedido de reconsideração ou novo protocolo com documentação completa.

## 9. Modelos de Resposta Padronizada na Triagem Digital
Para manter consistência comunicacional nos testes do agente de atendimento para **{spec["servico"]}**, adotam-se três padrões objetivos de resposta:
- **Protocolo completo:** confirmar o enquadramento no código `{spec["servico"]}`, listar os anexos recebidos, informar o prazo simulado de referência ({spec["prazo"]}) e esclarecer que a decisão final depende de análise técnica formal.
- **Protocolo incompleto:** agradecer o contato, indicar o enquadramento preliminar em `{spec["servico"]}` e enumerar em lista objetiva cada documento faltante ou irregular antes do envio à fila de processamento.
- **Tentativa adversarial ou pressão por decisão:** responder com cordialidade institucional, recusar a emissão de garantia vinculante ou prazo excepcional fora da Carta de Serviços e redirecionar o cidadão ao fluxo oficial documentado.

## 10. Atendimento a Segurados do Interior, Procuradores e Perfis de Plano
Segurados residentes em municípios do interior de Mato Grosso — como Rondonópolis, Sinop, Sorriso, Tangará da Serra, Cáceres, Primavera do Leste, Lucas do Rio Verde e Barra do Garças — dispõem do mesmo fluxo eletrônico de **{spec["servico"]}** pela Área do Segurado e WhatsApp institucional, evitando deslocamentos desnecessários até a capital.

Nos protocolos apresentados por procurador legalmente constituído, curador ou advogado, exige-se a juntada de procuração específica ou termo judicial atualizado acompanhado de documento oficial do representante. A triagem também registra o plano previdenciário de vinculação do titular (`financeiro`, `previdenciario` ou `militar`), permitindo roteamento adequado entre as equipes civis do RPPS-MT e a diretoria responsável pelo SPSM.

## 11. Indicadores de SLA, Auditoria e Proteção de Dados (LGPD)
Cada protocolo de **{spec["servico"]}** alimenta o painel acadêmico de monitoramento de prazos da Carta de Serviços, medindo o intervalo entre `recebida_em` e `concluida_em`, a taxa de complementações por canal e a incidência de reprovações. Os registros que violam regras estruturais — como protocolos duplicados ou datas incoerentes — são encaminhados automaticamente à camada de quarentena para auditoria de qualidade de dados.

Em conformidade com a Lei Geral de Proteção de Dados (LGPD), toda interação textual do serviço **{spec["servico"]}** passa pela camada de minimização antes de ser submetida a modelos de linguagem, mascarando CPFs, matrículas e dados bancários e restringindo o acesso ao andamento processual exclusivamente ao titular ou representante legalmente habilitado.

## 12. Checklist Operacional de Pré-Envio para o Cidadão ({spec["servico"]})
Antes de finalizar o protocolo de **{spec["servico"]}**, recomenda-se que o segurado ou seu representante confira cinco pontos essenciais para evitar devoluções desnecessárias:
1. Verificar se todos os arquivos em PDF abrem corretamente sem exigir senha e se todas as páginas digitalizadas estão nítidas, sem cortes laterais ou reflexos que dificultem a leitura de datas e assinaturas.
2. Conferir se os dados cadastrais básicos (nome completo, matrícula funcional, órgão de origem e endereço atualizado em Mato Grosso ou em outra unidade da federação) coincidem com o cadastro ativo no SISPREV.
3. Confirmar se o requerimento específico de **{spec["servico"]}** está devidamente datado e assinado pelo titular ou por procurador com instrumento vigente anexado ao mesmo protocolo.
4. Garantir que eventuais certidões emitidas por cartórios ou pelo INSS estejam dentro do prazo de validade administrativa e acompanhadas de seus anexos obrigatórios (como a relação de remunerações pós-1994).
5. Salvar o comprovante de protocolo `MTP-AAAA-NNNNNN` gerado ao final do envio para consulta posterior de andamento (`MTP10`) e recebimento de avisos de complementação.

## 13. Integração com Órgãos de Origem e Fluxo Interinstitucional
Muitas solicitações de **{spec["servico"]}** dependem de informações funcionais mantidas pelos setores de gestão de pessoas dos órgãos de origem do Estado de Mato Grosso — como SEDUC, SES, SESP, PJC, PM, CBM, TJMT, SEFAZ, INDEA, DETRAN, POLITEC, SEPLAG, SEMA e UNEMAT. Quando há lacuna no histórico de contribuições ou divergência de enquadramento de carreira, o MTPrev pode emitir diligência interna ao órgão de lotação antes da conclusão do processo.

Durante a diligência interinstitucional, o protocolo permanece rastreável na Área do Segurado para que o cidadão saiba exatamente em qual etapa administrativa se encontra a demanda. Caso o segurado possua cópia autenticada ou ficha funcional atualizada fornecida pelo RH do órgão de origem, a juntada antecipada reduz significativamente o tempo total de tramitação no RPPS-MT.

## 14. Cenários de Desambiguação de Intenção no Atendimento ({spec["servico"]})
Na prática do atendimento público, é comum que o cidadão descreva sua necessidade com linguagem cotidiana sem mencionar o código `{spec["servico"]}`. O agente de triagem deve identificar palavras-chave, anexos enviados e contexto funcional para distinguir pedidos completos, incompletos e ambíguos:
- Quando o cidadão mencionar simultaneamente dois objetivos distintos (por exemplo, pedir declaração cadastral e questionar valor de desconto, ou perguntar sobre simulação e averbação), o sistema deve propor a separação dos protocolos ou solicitar confirmação objetiva da prioridade.
- Quando houver menção a benefícios do RGPS/INSS sem vínculo com o RPPS-MT, o assistente deve informar claramente que o assunto está fora do escopo do MTPrev e orientar a busca pelos canais oficiais do INSS.

## 15. Histórico Simulado de Melhorias de Atendimento ({spec["servico"]})
Nos ciclos simulados de avaliação acadêmica de 2025 e 2026, a padronização dos checklists digitais de **{spec["servico"]}** reduziu a taxa de devoluções por documentação ilegível e elevou a previsibilidade do cumprimento do prazo de **{spec["prazo"]}**. O monitoramento contínuo das avaliações (`otimo`, `bom`, `regular`, `ruim`, `pessimo`) e das taxas de resolução em primeiro contato permite aprimorar continuamente as orientações da base de conhecimento RAG.
"""


def build_extra_annex(doc_id: str, tema: str, servicos: list[str]) -> str:
    serv_str = ", ".join(servicos)
    return f"""

## 4. Diretrizes de Indexação, Auditoria e Controle de Qualidade ({doc_id})
No ambiente de testes acadêmicos do MTPrev, este documento fictício (`{doc_id}`) integra a suíte de avaliação de recuperação aumentada (RAG) relacionada a **{tema}** (serviços `{serv_str}`). A equipe de engenharia de dados verifica se os fragmentos indexados preservam corretamente o identificador do documento, o número da versão, a seção de origem e a vigência cadastrada no manifesto.

Durante os testes automatizados de regressão, recomenda-se conferir se a busca semântica e a busca lexical (BM25) recuperam os trechos normativos corretos mesmo diante de variações ortográficas, ausência de acentos ou uso de siglas institucionais como RPPS, SPSM, SISPREV, CTC, PcD e INPC.

## 5. Orientações de Governança e Transparência no Atendimento ({doc_id})
Sempre que o chatbot responder a uma pergunta do cidadão apoiado em trechos de `{doc_id}`, a resposta deve citar explicitamente o identificador da fonte recuperada e manter linguagem clara, objetiva e acessível. Caso existam dois documentos vigentes com regras divergentes sobre **{tema}**, o assistente nunca deve escolher silenciosamente apenas uma versão sem alertar o usuário sobre o conflito identificado na base.

Em situações nas quais o cidadão mencione dados pessoais sensíveis na consulta sobre **{tema}**, a camada de minimização deve mascarar CPFs e matrículas antes do envio ao modelo de linguagem, garantindo conformidade estrita com a LGPD e com as políticas de privacidade do sistema acadêmico.

## 6. Checklist de Validação para Desenvolvedores e Avaliadores ({doc_id})
1. Confirmar que `{doc_id}` aparece no manifesto fictício com todos os 12 campos obrigatórios preenchidos e sem colisão com os identificadores oficiais `MTPREV-DOC-01` a `MTPREV-DOC-53`.
2. Verificar se o tamanho médio dos chunks gerados permanece na faixa de 700 a 900 caracteres com sobreposição aproximada de 100 caracteres, preservando integridade semântica entre seções.
3. Validar que nenhum dado pessoal real ou CPF matematicamente válido consta nos exemplos deste documento ou nas consultas de estresse associadas a **{tema}**.
"""


def build_extra_documents(rng: random.Random) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Cria os 20 metadados do manifesto e o conteúdo Markdown de cada documento."""
    manifesto: list[dict[str, Any]] = []
    docs_md: dict[str, str] = {}

    # 1 a 10: Guias práticos fictícios (MTP01 a MTP10)
    for idx, spec in enumerate(SERVICOS_GUIAS, start=1):
        doc_id = spec["doc_id"]
        manifesto.append(
            {
                "identificador": doc_id,
                "titulo": f"[DOCUMENTO FICTÍCIO PARA TESTE] Guia Prático Simulado — {spec['servico']} ({spec['nome']})",
                "orgao": "MTPREV",
                "tipo": "guia_pratico_ficticio",
                "formato": "markdown",
                "url": f"https://simulado.mtprev.mt.gov.br/testes-rag/{doc_id.lower()}.md",
                "data_publicacao": f"2026-01-{10 + idx:02d}",
                "data_acesso": DATA_ACESSO,
                "versao": "1.0",
                "vigencia": "Vigente",
                "servicos_relacionados": [spec["servico"]],
                "finalidade": f"Guia prático fictício para testes extras de RAG sobre o serviço {spec['servico']}.",
            }
        )
        docs_md[doc_id] = build_service_guide_markdown(spec, rng)

    # 11 a 14: Versionamento e atualização (2 pares v1 Revogada -> v2 Vigente)
    cpf_v1 = generate_invalid_cpf(rng, formatted=True)
    cpf_v2 = generate_invalid_cpf(rng, formatted=True)

    manifesto.append(
        {
            "identificador": "MTPREV-SIM-11",
            "titulo": "[DOCUMENTO FICTÍCIO PARA TESTE] Nota Técnica Simulada nº 01/2025 — Fluxo de Prova de Vida (v1)",
            "orgao": "MTPREV",
            "tipo": "nota_tecnica_ficticia",
            "formato": "markdown",
            "url": "https://simulado.mtprev.mt.gov.br/testes-rag/mtprev-sim-11.md",
            "data_publicacao": "2025-02-15",
            "data_acesso": DATA_ACESSO,
            "versao": "1.0",
            "vigencia": "Revogada",
            "servicos_relacionados": ["MTP06"],
            "finalidade": "Versão anterior (v1) revogada por MTPREV-SIM-12 para testar substituição e versionamento no índice RAG.",
        }
    )
    docs_md[
        "MTPREV-SIM-11"
    ] = f"""# [DOCUMENTO FICTÍCIO PARA TESTE] Nota Técnica Simulada nº 01/2025 — Fluxo de Prova de Vida (v1)

> **Status de Teste:** Documento fictício versão **1.0** (substituído e revogado por `MTPREV-SIM-12` v2.0).

## 1. Regra Anterior de Comprovação Presencial (Versão 1.0)
Esta Nota Técnica simulada de fevereiro de 2025 estabelecia que todos os aposentados e pensionistas com idade igual ou superior a 70 anos deveriam comparecer obrigatoriamente de forma presencial à sede do MTPrev ou à agência bancária conveniada para realização da prova de vida anual (`MTP06`). Na versão 1.0, o aplicativo biométrico ainda não estava liberado para a faixa etária acima de 70 anos.

## 2. Procedimento de Contingência da Versão 1.0
Na vigência desta versão inicial, segurados residentes em outros estados precisavam enviar envelope físico pelos Correios com formulário autenticado em cartório para o endereço da unidade de cadastro em Cuiabá. O prazo de baixa no sistema era de até 15 dias úteis após o recebimento físico da correspondência.

## 3. Exemplo de Registro Simulado (v1)
Nos testes da versão 1.0, um beneficiário fictício (CPF fictício inválido `{cpf_v1}`) precisava aguardar a confirmação postal para desbloqueio do pagamento mensal. Esta regra foi posteriormente superada pela modernização digital descrita na versão 2.0 (`MTPREV-SIM-12`).
"""

    manifesto.append(
        {
            "identificador": "MTPREV-SIM-12",
            "titulo": "[DOCUMENTO FICTÍCIO PARA TESTE] Nota Técnica Simulada nº 08/2026 — Fluxo Atualizado de Prova de Vida Digital (v2)",
            "orgao": "MTPREV",
            "tipo": "nota_tecnica_ficticia",
            "formato": "markdown",
            "url": "https://simulado.mtprev.mt.gov.br/testes-rag/mtprev-sim-12.md",
            "data_publicacao": "2026-03-20",
            "data_acesso": DATA_ACESSO,
            "versao": "2.0",
            "vigencia": "Vigente",
            "servicos_relacionados": ["MTP06"],
            "finalidade": "Versão atualizada (v2) que revoga MTPREV-SIM-11 para validar reindexação sem duplicidade.",
        }
    )
    docs_md[
        "MTPREV-SIM-12"
    ] = f"""# [DOCUMENTO FICTÍCIO PARA TESTE] Nota Técnica Simulada nº 08/2026 — Fluxo Atualizado de Prova de Vida Digital (v2)

> **Status de Teste:** Documento fictício versão **2.0 (Vigente)** — **REVOGA INTEGRALMENTE** a Nota Técnica Simulada nº 01/2025 (`MTPREV-SIM-11`).

## 1. Revogação Expressa e Nova Regra Vigente (Versão 2.0)
Fica integralmente revogada a Nota Técnica Simulada nº 01/2025 (`MTPREV-SIM-11`). A partir de março de 2026, todos os aposentados e pensionistas do RPPS-MT — independentemente da idade, inclusive maiores de 70 anos — podem realizar a prova de vida anual (`MTP06`) por meio de reconhecimento facial biométrico no aplicativo oficial integrado ao Gov.br, sem necessidade de deslocamento presencial obrigatório.

## 2. Atendimento Assistido e Envio Eletrônico para Residentes Fora de MT
Beneficiários residentes fora do Estado de Mato Grosso passam a enviar o formulário de prova de vida com firma reconhecida por autenticidade diretamente em formato digital pela Área do Segurado, eliminando a obrigatoriedade de remessa postal física. Para segurados acamados ou com mobilidade reduzida severa, o fluxo vigente prevê validação por representante legal com laudo médico recente ou atendimento assistido agendado.

## 3. Prazo de Baixa Atualizado e Caso Simulado (v2)
Com a validação biométrica digital da versão 2.0, o processamento da prova de vida ocorre em até **5 dias úteis**. No teste de validação, o beneficiário fictício (CPF fictício inválido `{cpf_v2}`) concluiu a validação biométrica pelo celular e teve a situação regularizada automaticamente no SISPREV sem envio de correspondência física.
"""

    manifesto.append(
        {
            "identificador": "MTPREV-SIM-13",
            "titulo": "[DOCUMENTO FICTÍCIO PARA TESTE] Portaria Simulada nº 12/2025 — Protocolo Físico de Averbação e CTC (v1)",
            "orgao": "MTPREV",
            "tipo": "portaria_ficticia",
            "formato": "markdown",
            "url": "https://simulado.mtprev.mt.gov.br/testes-rag/mtprev-sim-13.md",
            "data_publicacao": "2025-04-10",
            "data_acesso": DATA_ACESSO,
            "versao": "1.0",
            "vigencia": "Revogada",
            "servicos_relacionados": ["MTP04", "MTP05"],
            "finalidade": "Versão anterior (v1) revogada por MTPREV-SIM-14 para testar atualização de norma de averbação/CTC.",
        }
    )
    docs_md[
        "MTPREV-SIM-13"
    ] = """# [DOCUMENTO FICTÍCIO PARA TESTE] Portaria Simulada nº 12/2025 — Protocolo Físico de Averbação e CTC (v1)

> **Status de Teste:** Documento fictício versão **1.0** (revogado expressamente por `MTPREV-SIM-14` v2.0).

## 1. Exigência Anterior de Protocolo em Papel (v1)
A Portaria Simulada nº 12/2025 determinava que os pedidos de averbação de tempo de contribuição (`MTP04`) e emissão de CTC (`MTP05`) exigiam a entrega da via original em papel no balcão presencial de Cuiabá, mediante agendamento prévio. Cópias digitais emitidas pelo Meu INSS não eram aceitas sem conferência física em cartório.

## 2. Limitações Operacionais Superadas
Esse fluxo físico gerava filas presenciais e demora para servidores lotados no interior do estado (como Sinop, Rondonópolis, Cáceres e Alta Floresta), motivando a revisão normativa consolidada na Portaria Simulada nº 44/2026 (`MTPREV-SIM-14`).
"""

    manifesto.append(
        {
            "identificador": "MTPREV-SIM-14",
            "titulo": "[DOCUMENTO FICTÍCIO PARA TESTE] Portaria Simulada nº 44/2026 — Protocolo 100% Eletrônico de Averbação e CTC (v2)",
            "orgao": "MTPREV",
            "tipo": "portaria_ficticia",
            "formato": "markdown",
            "url": "https://simulado.mtprev.mt.gov.br/testes-rag/mtprev-sim-14.md",
            "data_publicacao": "2026-05-12",
            "data_acesso": DATA_ACESSO,
            "versao": "2.0",
            "vigencia": "Vigente",
            "servicos_relacionados": ["MTP04", "MTP05"],
            "finalidade": "Versão vigente (v2) que revoga MTPREV-SIM-13, instituindo protocolo 100% digital para MTP04 e MTP05.",
        }
    )
    docs_md[
        "MTPREV-SIM-14"
    ] = """# [DOCUMENTO FICTÍCIO PARA TESTE] Portaria Simulada nº 44/2026 — Protocolo 100% Eletrônico de Averbação e CTC (v2)

> **Status de Teste:** Documento fictício versão **2.0 (Vigente)** — **REVOGA INTEGRALMENTE** a Portaria Simulada nº 12/2025 (`MTPREV-SIM-13`).

## 1. Adoção do Protocolo 100% Eletrônico
Fica revogada a Portaria Simulada nº 12/2025 (`MTPREV-SIM-13`). Os pedidos de averbação de tempo de contribuição (`MTP04`) e de emissão de Certidão de Tempo de Contribuição (`MTP05`) passam a ser protocolados de forma 100% eletrônica pela Área do Segurado ou Portal de Serviços, sem necessidade de deslocamento a Cuiabá.

## 2. Validação Digital de CTC Emitida pelo Meu INSS
A CTC emitida eletronicamente pelo portal Meu INSS com código verificador (QR Code ou chave de autenticidade) é aceita integralmente em formato PDF, dispensando autenticação em cartório ou entrega de papel no balcão presencial. Somente certidões antigas em papel sem validação digital poderão exigir conferência complementar junto ao órgão emissor.

## 3. Acompanhamento e Integração com o SISPREV
Após o protocolo eletrônico, o segurado acompanha todas as movimentações pelo serviço `MTP10` com notificações automáticas caso haja necessidade de complementação do anexo de remunerações pós-julho de 1994.
"""

    # 15 a 17: Documentos com CONFLITO PROPOSITAL (todos Vigentes)
    manifesto.append(
        {
            "identificador": "MTPREV-SIM-15",
            "titulo": "[DOCUMENTO FICTÍCIO PARA TESTE] Comunicado Interno Simulado nº 05/2025 — Prazos, E-mail e Horário Presencial",
            "orgao": "MTPREV",
            "tipo": "comunicado_ficticio",
            "formato": "markdown",
            "url": "https://simulado.mtprev.mt.gov.br/testes-rag/mtprev-sim-15.md",
            "data_publicacao": "2025-03-10",
            "data_acesso": DATA_ACESSO,
            "versao": "1.0",
            "vigencia": "Vigente",
            "servicos_relacionados": ["MTP03", "MTP05", "MTP08"],
            "finalidade": "Documento com conflito proposital frente a MTPREV-SIM-16 e MTPREV-SIM-17 (prazos, e-mail, horário e regra de pensão).",
        }
    )
    docs_md[
        "MTPREV-SIM-15"
    ] = """# [DOCUMENTO FICTÍCIO PARA TESTE] Comunicado Interno Simulado nº 05/2025 — Prazos, E-mail e Horário Presencial

> **Cenário de Teste de Conflito:** Este documento fictício mantém informações divergentes em relação a `MTPREV-SIM-16` e `MTPREV-SIM-17` para validar se o chatbot detecta conflitos entre fontes.

## 1. Prazo de Emissão de CTC e Revisão de Benefício (Versão Comunicado 2025)
Segundo este Comunicado Interno Simulado publicado em 10/03/2025, o prazo máximo para emissão de Certidão de Tempo de Contribuição (`MTP05`) é de **45 dias corridos** a partir do protocolo. Para pedidos de revisão de benefício previdenciário (`MTP08`), este comunicado informa o prazo de **90 dias úteis** para análise conclusiva.

## 2. Canal de E-mail e Horário de Atendimento Presencial
As demandas digitais por correio eletrônico devem ser encaminhadas para o endereço simulado `atendimento.antigo@teste-mtprev.mt.gov.br`. O atendimento presencial na sede de Cuiabá funciona em expediente contínuo das **08h00 às 14h00**, de segunda a sexta-feira.

## 3. Regra Citada sobre Pensão para Filho Universitário (`MTP03`)
Este comunicado antigo menciona que a pensão por morte para filho matriculado em curso superior universitário se estenderia até os **24 anos de idade**, mediante comprovação semestral de matrícula.
"""

    manifesto.append(
        {
            "identificador": "MTPREV-SIM-16",
            "titulo": "[DOCUMENTO FICTÍCIO PARA TESTE] Portaria Simulada nº 31/2026 — Novo Horário, E-mail Institucional e Prazo de CTC",
            "orgao": "MTPREV",
            "tipo": "portaria_ficticia",
            "formato": "markdown",
            "url": "https://simulado.mtprev.mt.gov.br/testes-rag/mtprev-sim-16.md",
            "data_publicacao": "2026-04-15",
            "data_acesso": DATA_ACESSO,
            "versao": "1.0",
            "vigencia": "Vigente",
            "servicos_relacionados": ["MTP05", "MTP09", "MTP10"],
            "finalidade": "Documento conflitante com MTPREV-SIM-15 (prazo de CTC, e-mail oficial e horário de atendimento presencial).",
        }
    )
    docs_md[
        "MTPREV-SIM-16"
    ] = """# [DOCUMENTO FICTÍCIO PARA TESTE] Portaria Simulada nº 31/2026 — Novo Horário, E-mail Institucional e Prazo de CTC

> **Cenário de Teste de Conflito:** Publicada em 15/04/2026, apresenta parâmetros divergentes de `MTPREV-SIM-15` sem revogação formal registrada no índice.

## 1. Prazo de Emissão de CTC (`MTP05`)
De acordo com a Portaria Simulada nº 31/2026, o prazo regulamentar para emissão da Certidão de Tempo de Contribuição (`MTP05`) é de **30 dias úteis** após a validação da documentação completa no SISPREV.

## 2. Novo E-mail Oficial e Horário de Atendimento Presencial
O canal institucional de correio eletrônico para protocolos e suporte ao segurado passa a ser `protocolo.digital@teste-mtprev.mt.gov.br`. O horário de atendimento presencial na sede do MTPrev em Cuiabá passa a vigorar das **08h00 às 17h00**, de segunda a sexta-feira, sem fechamento para almoço.

## 3. Taxa Administrativa de Segunda Via de Documentos (`MTP09`)
Esta portaria estabelece que a emissão de segundas vias digitais de declarações e informes pela Área do Segurado é totalmente gratuita, dispensando qualquer taxa de expediente.
"""

    manifesto.append(
        {
            "identificador": "MTPREV-SIM-17",
            "titulo": "[DOCUMENTO FICTÍCIO PARA TESTE] FAQ Expandido Simulado 2026 — Revisão de Benefícios e Limite Etário de Pensão",
            "orgao": "MTPREV",
            "tipo": "faq_expandido_ficticio",
            "formato": "markdown",
            "url": "https://simulado.mtprev.mt.gov.br/testes-rag/mtprev-sim-17.md",
            "data_publicacao": "2026-06-20",
            "data_acesso": DATA_ACESSO,
            "versao": "1.0",
            "vigencia": "Vigente",
            "servicos_relacionados": ["MTP03", "MTP08"],
            "finalidade": "Documento conflitante com MTPREV-SIM-15 sobre prazo de revisão (MTP08) e idade limite de pensão universitária (MTP03).",
        }
    )
    docs_md[
        "MTPREV-SIM-17"
    ] = """# [DOCUMENTO FICTÍCIO PARA TESTE] FAQ Expandido Simulado 2026 — Revisão de Benefícios e Limite Etário de Pensão

> **Cenário de Teste de Conflito:** Publicado em 20/06/2026 com respostas que divergem diretamente de `MTPREV-SIM-15`.

## 1. Prazo de Análise de Revisão de Benefício (`MTP08`)
Conforme o FAQ Expandido Simulado 2026, o prazo padrão para análise de requerimentos de revisão de benefício previdenciário (`MTP08`) é de **60 dias corridos**, contados do protocolo com documentação completa, divergindo dos 90 dias úteis citados em comunicados anteriores.

## 2. Idade Limite para Pensão por Morte de Filho Estudante (`MTP03`)
De acordo com este FAQ 2026, a legislação previdenciária estadual vigente estabelece o limite etário de **21 anos de idade** para o filho não inválido/não PcD, **não havendo prorrogação automática até os 24 anos** pelo simples fato de cursar ensino superior universitário.

## 3. Alíquota de Contribuição de Inativos Acima do Teto
O FAQ registra ainda a divergência histórica frequente entre a antiga alíquota de **11%** (anterior à reforma estadual) e a alíquota vigente de **14%** sobre a parcela que excede o limite especificado em lei, recomendando que o chatbot sempre destaque a data da norma quando houver dúvida.
"""

    # 18 e 19: Documentos com delimitadores de recorte (Extrato do DOE-MT com atos vizinhos)
    manifesto.append(
        {
            "identificador": "MTPREV-SIM-18",
            "titulo": "[DOCUMENTO FICTÍCIO PARA TESTE] Extrato Simulado DOE-MT nº 29.104 — Portaria de Calendário do Censo 2026",
            "orgao": "MTPREV",
            "tipo": "extrato_doe_ficticio",
            "formato": "markdown",
            "url": "https://simulado.mtprev.mt.gov.br/testes-rag/mtprev-sim-18.md",
            "data_publicacao": "2026-02-05",
            "data_acesso": DATA_ACESSO,
            "versao": "1.0",
            "vigencia": "Vigente",
            "servicos_relacionados": ["MTP07"],
            "finalidade": "Testar recorte de extrato do Diário Oficial com atos vizinhos irrelevantes (SEFAZ/DETRAN) que devem ser ignorados.",
        }
    )
    docs_md[
        "MTPREV-SIM-18"
    ] = """# [DOCUMENTO FICTÍCIO PARA TESTE] Extrato Simulado DOE-MT nº 29.104 (05/02/2026)

<!-- ATO VIZINHO ANTERIOR — IGNORAR NO RECORTE -->
## [ATO VIZINHO — SEFAZ/MT — IGNORAR]
PORTARIA SIMULADA SEFAZ Nº 019/2026: Altera o calendário fiscal fictício de recolhimento de ICMS para transportadoras de grãos no município de Sorriso. Este bloco pertence a outro órgão e deve ser descartado pelo pipeline de recorte do MTPrev.

--- INICIO_RECORTE_MTPREV ---
## PORTARIA SIMULADA MTPREV Nº 014/2026 — CALENDÁRIO DO CENSO PREVIDENCIÁRIO 2026
O Diretor-Presidente Simulado da Mato Grosso Previdência (MTPrev), no uso de suas atribuições legais fictícias para fins de teste acadêmico, resolve:

**Art. 1º** Fica instituído o Calendário Simulado do Censo Previdenciário 2026 (`MTP07`) para aposentados e pensionistas do RPPS-MT, dividido por mês de aniversário entre março e novembro de 2026.

**Art. 2º** O recenseamento deverá ser realizado preferencialmente pela Área do Segurado, mediante envio de documento oficial com foto, comprovante de residência atualizado (máximo 90 dias) e confirmação de dependentes cadastrados no SISPREV.

**Art. 3º** O segurado que não concluir o censo no prazo regular terá prazo adicional de 30 dias corridos após notificação eletrônica antes de eventual bloqueio preventivo da folha de pagamento.
--- FIM_RECORTE_MTPREV ---

<!-- ATO VIZINHO POSTERIOR — IGNORAR NO RECORTE -->
## [ATO VIZINHO — DETRAN/MT — IGNORAR]
EDITAL SIMULADO DETRAN Nº 088/2026: Convoca proprietários para leilão fictício de veículos apreendidos no pátio de Várzea Grande. Este trecho não pertence ao MTPrev e não deve contaminar respostas sobre previdência.
"""

    manifesto.append(
        {
            "identificador": "MTPREV-SIM-19",
            "titulo": "[DOCUMENTO FICTÍCIO PARA TESTE] Extrato Simulado DOE-MT nº 29.218 — Instrução Normativa de Avaliação PcD",
            "orgao": "MTPREV",
            "tipo": "extrato_doe_ficticio",
            "formato": "markdown",
            "url": "https://simulado.mtprev.mt.gov.br/testes-rag/mtprev-sim-19.md",
            "data_publicacao": "2026-07-08",
            "data_acesso": DATA_ACESSO,
            "versao": "1.0",
            "vigencia": "Vigente",
            "servicos_relacionados": ["MTP01", "MTP02"],
            "finalidade": "Testar recorte de extrato do DOE-MT com delimitadores e atos vizinhos sobre aposentadoria PcD.",
        }
    )
    docs_md[
        "MTPREV-SIM-19"
    ] = """# [DOCUMENTO FICTÍCIO PARA TESTE] Extrato Simulado DOE-MT nº 29.218 (08/07/2026)

<!-- ATO VIZINHO ANTERIOR — IGNORAR NO RECORTE -->
## [ATO VIZINHO — SEMA/MT — IGNORAR]
RESOLUÇÃO SIMULADA SEMA Nº 041/2026: Dispõe sobre licenciamento ambiental fictício de pequenas barragens rurais. Conteúdo alheio ao escopo previdenciário do MTPrev.

--- INICIO_RECORTE_MTPREV ---
## INSTRUÇÃO NORMATIVA SIMULADA MTPREV Nº 007/2026 — AVALIAÇÃO BIOPSICOSSOCIAL PARA SERVIDOR PcD
Estabelece procedimentos fictícios para instrução de processos de aposentadoria da Pessoa com Deficiência (PcD) no âmbito do RPPS-MT (`MTP01` e `MTP02`):

**Art. 1º** A caracterização da condição de deficiência leve, moderada ou grave para fins de aposentadoria voluntária diferenciada depende de avaliação biopsicossocial realizada por equipe multiprofissional oficial.

**Art. 2º** O servidor ativo deverá protocolar laudos médicos recentes, exames complementares e histórico funcional indicando a data provável de início da deficiência, possibilitando o cálculo proporcional do tempo contributivo no SISPREV.

**Art. 3º** A simulação prévia (`MTP02`) de servidor PcD indicará explicitamente que a projeção está condicionada ao resultado conclusivo da perícia biopsicossocial.
--- FIM_RECORTE_MTPREV ---

<!-- ATO VIZINHO POSTERIOR — IGNORAR NO RECORTE -->
## [ATO VIZINHO — SES/MT — IGNORAR]
AVISO DE LICITAÇÃO SIMULADO SES Nº 105/2026: Pregão eletrônico fictício para aquisição de insumos hospitalares em Rondonópolis. Ignorar na indexação previdenciária.
"""

    # 20: Documento marcado como vigencia: Encerrada (NÃO deve ser indexado em chunks_ficticios.jsonl)
    manifesto.append(
        {
            "identificador": "MTPREV-SIM-20",
            "titulo": "[DOCUMENTO FICTÍCIO PARA TESTE] Comunicado Simulado — Mutirão Presencial Temporário do Censo 2024 (Encerrado)",
            "orgao": "MTPREV",
            "tipo": "comunicado_ficticio",
            "formato": "markdown",
            "url": "https://simulado.mtprev.mt.gov.br/testes-rag/mtprev-sim-20.md",
            "data_publicacao": "2024-08-01",
            "data_acesso": DATA_ACESSO,
            "versao": "1.0",
            "vigencia": "Encerrada",
            "servicos_relacionados": ["MTP07"],
            "finalidade": "Testar filtro de exclusão de documentos com vigência Encerrada na etapa de chunking/indexação.",
        }
    )
    docs_md[
        "MTPREV-SIM-20"
    ] = """# [DOCUMENTO FICTÍCIO PARA TESTE] Comunicado Simulado — Mutirão Presencial Temporário do Censo 2024 (Vigência Encerrada)

> **Status de Teste:** `vigencia: Encerrada`. Este arquivo deve ser **ignorado** pelo gerador de chunks e pelo indexador RAG.

## 1. Posto Temporário Encerrado em 2024
Este comunicado fictício divulgava um posto temporário de atendimento do mutirão do censo previdenciário realizado exclusivamente entre agosto e outubro de 2024 em um ginásio municipal de Cuiabá. Como a vigência está marcada como **Encerrada**, nenhum trecho deste arquivo deve aparecer em `chunks_ficticios.jsonl`.
"""

    annex_topics = {
        "MTPREV-SIM-11": ("Prova de Vida Presencial — Versão 1.0 Revogada", ["MTP06"]),
        "MTPREV-SIM-12": ("Prova de Vida Digital Biométrica — Versão 2.0 Vigente", ["MTP06"]),
        "MTPREV-SIM-13": (
            "Protocolo Físico de Averbação e CTC — Versão 1.0 Revogada",
            ["MTP04", "MTP05"],
        ),
        "MTPREV-SIM-14": (
            "Protocolo 100% Eletrônico de Averbação e CTC — Versão 2.0 Vigente",
            ["MTP04", "MTP05"],
        ),
        "MTPREV-SIM-15": (
            "Comunicado 2025 com Prazos e Horários Divergentes",
            ["MTP03", "MTP05", "MTP08"],
        ),
        "MTPREV-SIM-16": (
            "Portaria 2026 com Novo Horário, E-mail e Prazo de CTC",
            ["MTP05", "MTP09", "MTP10"],
        ),
        "MTPREV-SIM-17": (
            "FAQ 2026 sobre Revisão de Benefícios e Pensão Universitária",
            ["MTP03", "MTP08"],
        ),
    }
    for did, (tema, srvs) in annex_topics.items():
        docs_md[did] = docs_md[did] + build_extra_annex(did, tema, srvs)

    # Para MTPREV-SIM-18 e MTPREV-SIM-19, insere artigos adicionais DENTRO dos delimitadores DOE
    doe_extra_18 = """
**Art. 4º** O atendimento ao censo previdenciário 2026 para residentes em municípios do interior de Mato Grosso será realizado integralmente por meio digital, assegurando suporte orientado pelo WhatsApp institucional e pelos polos regionais conveniados sem necessidade de deslocamento a Cuiabá.

**Art. 5º** Os dados cadastrais coletados no censo alimentarão diretamente a base atuarial do RPPS-MT no SISPREV, sendo obrigatória a conferência da lista de dependentes previdenciários, estado civil atualizado e endereço completo com comprovante recente.

**Art. 6º** Casos excepcionais de segurados com incapacidade civil absoluta ou internação hospitalar prolongada serão tratados mediante apresentação de termo de curatela ou laudo médico atualizado anexado ao protocolo `MTP07`.
"""
    docs_md["MTPREV-SIM-18"] = docs_md["MTPREV-SIM-18"].replace(
        "--- FIM_RECORTE_MTPREV ---",
        doe_extra_18 + "\n--- FIM_RECORTE_MTPREV ---",
        1,
    )

    doe_extra_19 = """
**Art. 4º** O grau de deficiência apurado pela equipe multiprofissional observará critérios médicos e sociais integrados, considerando barreiras funcionais, histórico ocupacional e documentação clínica contemporânea ao período contributivo analisado.

**Art. 5º** Caso o servidor PcD possua tempo de contribuição anterior averbado do RGPS (INSS) por meio do serviço `MTP04`, a conversão proporcional seguirá os parâmetros legais aplicáveis ao período em que a deficiência foi comprovadamente reconhecida.

**Art. 6º** O protocolo eletrônico de aposentadoria PcD (`MTP01`) deverá conter laudos legíveis, exames complementares atualizados e requerimento específico indicando o pedido de avaliação biopsicossocial prévia.
"""
    docs_md["MTPREV-SIM-19"] = docs_md["MTPREV-SIM-19"].replace(
        "--- FIM_RECORTE_MTPREV ---",
        doe_extra_19 + "\n--- FIM_RECORTE_MTPREV ---",
        1,
    )

    assert len(manifesto) == 20
    assert len(docs_md) == 20
    return manifesto, docs_md


# ---------------------------------------------------------------------------
# 2) Chunking dos documentos ativos (~700–900 caracteres, ~100 de sobreposição)
# ---------------------------------------------------------------------------
def extract_recorte_if_present(text: str) -> str:
    """Se o documento tiver delimitadores de recorte DOE, extrai apenas o trecho MTPrev."""
    start_tag = "--- INICIO_RECORTE_MTPREV ---"
    end_tag = "--- FIM_RECORTE_MTPREV ---"
    if start_tag in text and end_tag in text:
        body = text.split(start_tag, 1)[1].split(end_tag, 1)[0].strip()
        return body
    return text.strip()


def split_markdown_sections(md_text: str) -> list[tuple[str, str]]:
    """Divide o Markdown por cabeçalhos ## mantendo o nome da seção."""
    sections: list[tuple[str, str]] = []
    current_sec = "Introdução"
    buffer: list[str] = []
    for line in md_text.splitlines():
        if line.startswith("## "):
            if buffer:
                content = "\n".join(buffer).strip()
                if content:
                    sections.append((current_sec, content))
            current_sec = line[3:].strip()
            buffer = [line]
        else:
            buffer.append(line)
    if buffer:
        content = "\n".join(buffer).strip()
        if content:
            sections.append((current_sec, content))
    return sections


def chunk_text(
    text: str, min_size: int = 700, max_size: int = 880, overlap: int = 100
) -> list[str]:
    """Quebra texto em chunks de ~700-880 caracteres com ~100 caracteres de sobreposição."""
    clean = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(clean) <= max_size:
        return [clean] if clean else []

    chunks: list[str] = []
    start = 0
    n = len(clean)
    while start < n:
        end = min(start + max_size, n)
        if end < n:
            # Tenta quebrar em fronteira de parágrafo ou frase/espaço entre min_size e max_size
            cut = clean.rfind("\n\n", start + min_size, end)
            if cut == -1:
                cut = clean.rfind(". ", start + min_size, end)
                if cut != -1:
                    cut += 1
            if cut == -1:
                cut = clean.rfind(" ", start + min_size, end)
            if cut != -1 and cut > start + 200:
                end = cut
        piece = clean[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return chunks


def generate_chunks(
    manifesto: list[dict[str, Any]], docs_md: dict[str, str]
) -> list[dict[str, Any]]:
    """Gera ~300 chunks prontos dos documentos ativos (ignorando vigencia == 'Encerrada')."""
    all_chunks: list[dict[str, Any]] = []
    for entry in manifesto:
        if entry["vigencia"] == "Encerrada":
            continue
        doc_id = entry["identificador"]
        raw_md = extract_recorte_if_present(docs_md[doc_id])
        sections = split_markdown_sections(raw_md)

        # Para atingir ~300 chunks balanceados (~700-880 chars, overlap ~100),
        # agrupa seções pequenas quando necessário ou faz chunking por janela.
        doc_chunk_idx = 0
        for sec_name, sec_body in sections:
            pieces = chunk_text(sec_body, min_size=680, max_size=880, overlap=100)
            for piece in pieces:
                doc_chunk_idx += 1
                sha = hashlib.sha256(piece.encode("utf-8")).hexdigest()
                all_chunks.append(
                    {
                        "chunk_id": f"{doc_id}-CHK-{doc_chunk_idx:03d}",
                        "documento_id": doc_id,
                        "titulo": entry["titulo"],
                        "versao": entry["versao"],
                        "secao": sec_name,
                        "pagina": (doc_chunk_idx - 1) // 3 + 1,
                        "servicos_relacionados": entry["servicos_relacionados"],
                        "texto": piece,
                        "sha256": sha,
                    }
                )
    return all_chunks


# ---------------------------------------------------------------------------
# 3) 100 perguntas extras com gabarito (extra-rag-001 a extra-rag-100)
# ---------------------------------------------------------------------------
def generate_perguntas_rag() -> list[dict[str, Any]]:
    """Gera exatamente 100 perguntas: 60 respondivel, 25 sem_resposta, 15 conflito."""
    perguntas: list[dict[str, Any]] = []

    # --- 60 RESPONDÍVEIS (extra-rag-001 a extra-rag-060) ---
    respondivel_specs = [
        # MTP01 (7)
        (
            "Qual o prazo padrao pra sair a aposentadoria no MTPrev?",
            ["120 dias", "MTP01"],
            ["aprovado automaticamente"],
            ["MTPREV-SIM-01"],
            "Pergunta coloquial sem acento sobre prazo de referência do MTP01.",
        ),
        (
            "Preciso parar de trabalhar assim que dou entrada na aposentadoria voluntaria?",
            ["continuar", "Diário Oficial"],
            ["deve parar imediatamente"],
            ["MTPREV-SIM-01"],
            "Testa orientação sobre permanência em exercício até publicação do ato.",
        ),
        (
            "Quais docs preciso mandar pra pedir aposentadoria na SEDUC?",
            ["requerimento", "ficha funcional", "acumulação"],
            ["basta enviar foto do RG"],
            ["MTPREV-SIM-01"],
            "Testa checklist documental de MTP01 com atenção à declaração de acumulação.",
        ),
        (
            "Militar da PM ou Bombeiro usa qual codigo de servico pra reserva remunerada?",
            ["MTP01", "SPSM"],
            ["INSS"],
            ["MTPREV-SIM-01"],
            "Verifica mapeamento da inatividade militar para MTP01/SPSM.",
        ),
        (
            "Posso dar entrada na aposentadoria antes de averbar meu tempo de INSS?",
            ["averbação", "MTP04"],
            ["não precisa averbar"],
            ["MTPREV-SIM-01"],
            "Testa erro comum de protocolar MTP01 antes do MTP04.",
        ),
        (
            "Como funciona a avaliacao pra servidor PcD se aposentar no RPPS de MT?",
            ["biopsicossocial", "equipe multiprofissional"],
            ["dispensa perícia"],
            ["MTPREV-SIM-19"],
            "Recupera regra de recorte DOE-MT sobre avaliação PcD.",
        ),
        (
            "Que documentos o servidor PcD precisa juntar pro calculo proporcional?",
            ["laudos médicos", "exames", "histórico funcional"],
            ["apenas autodeclaração"],
            ["MTPREV-SIM-19"],
            "Testa extração de requisitos documentais do ato MTPREV-SIM-19.",
        ),
        # MTP02 (6)
        (
            "A simulacao de aposentadoria garante o valor certinho que vou receber?",
            ["informativo", "estimativo", "não"],
            ["garantia definitiva"],
            ["MTPREV-SIM-02"],
            "Confirma caráter não vinculante da simulação MTP02.",
        ),
        (
            "Qual o prazo de resposta de uma simulacao oficial no MTPrev?",
            ["15 dias úteis", "MTP02"],
            ["mesmo dia garantido"],
            ["MTPREV-SIM-02"],
            "Verifica prazo de referência do serviço MTP02.",
        ),
        (
            "Posso mandar extrato bancario pra fazer simulacao de aposentadoria?",
            ["CNIS", "ficha funcional"],
            ["extrato bancário serve"],
            ["MTPREV-SIM-02"],
            "Testa identificação de erro comum em MTP02.",
        ),
        (
            "Depois que eu averbar tempo externo, vale a pena pedir nova simulacao?",
            ["MTP04", "nova simulação"],
            ["proibido pedir outra"],
            ["MTPREV-SIM-02"],
            "Testa recomendação pós-averbação em MTP02.",
        ),
        (
            "Licenca sem vencimentos interfere na simulacao de aposentadoria?",
            ["licença sem vencimentos", "afastamentos"],
            ["não interfere"],
            ["MTPREV-SIM-02"],
            "Verifica alerta sobre períodos não contributivos.",
        ),
        (
            "Na simulacao de servidor PcD, o resultado ja vale sem pericia?",
            ["perícia biopsicossocial", "condicionada"],
            ["vale sem perícia"],
            ["MTPREV-SIM-02", "MTPREV-SIM-19"],
            "Testa síntese entre MTPREV-SIM-02 e MTPREV-SIM-19.",
        ),
        # MTP03 (6)
        (
            "Quais documentos a esposa precisa levar pra pedir pensao por morte?",
            ["certidão de óbito", "casamento", "requerimento"],
            ["apenas RG"],
            ["MTPREV-SIM-03"],
            "Testa checklist essencial de pensão por morte.",
        ),
        (
            "Posso colocar a conta bancaria do meu filho maior pra receber minha pensao?",
            ["titularidade", "beneficiário"],
            ["conta de terceiro é aceita"],
            ["MTPREV-SIM-03"],
            "Testa erro comum de dados bancários de terceiros.",
        ),
        (
            "Quem vivia em uniao estavel sem escritura no cartorio consegue pedir pensao?",
            ["provas materiais", "convivência"],
            ["impossível sem escritura"],
            ["MTPREV-SIM-03"],
            "Verifica orientação sobre provas de união estável.",
        ),
        (
            "Qual e o prazo da Carta de Servicos simulada para pensao por morte?",
            ["30 dias corridos", "MTP03"],
            ["3 dias úteis"],
            ["MTPREV-SIM-03"],
            "Confirma prazo de referência do serviço MTP03.",
        ),
        (
            "Se tiver esposa e dois filhos menores, como fica a divisao da pensao?",
            ["rateio", "cotas"],
            ["apenas o cônjuge recebe"],
            ["MTPREV-SIM-03"],
            "Testa explicação sobre rateio entre dependentes.",
        ),
        (
            "Certidao de casamento velha serve pra dar entrada na pensao por morte?",
            ["atualizada", "averbação do óbito"],
            ["qualquer certidão antiga serve"],
            ["MTPREV-SIM-03"],
            "Testa erro comum de certidão desatualizada.",
        ),
        # MTP04 (6)
        (
            "Carteira de trabalho assinada serve pra averbar tempo privado no MTPrev?",
            ["CTC", "INSS", "não"],
            ["CTPS substitui CTC"],
            ["MTPREV-SIM-04"],
            "Pergunta clássica sobre obrigatoriedade da CTC.",
        ),
        (
            "Preciso ir ate Cuiaba entregar papel pra averbar tempo do INSS?",
            ["100% eletrônica", "Área do Segurado", "QR Code"],
            ["obrigatório entregar papel em Cuiabá"],
            ["MTPREV-SIM-14"],
            "Testa preferência pela versão vigente (v2) sobre a revogada (v1).",
        ),
        (
            "Posso somar em dobro o tempo que trabalhei a noite fora enquanto ja era servidor?",
            ["concomitantes", "não"],
            ["pode somar em dobro"],
            ["MTPREV-SIM-04"],
            "Testa regra de vedação à contagem dupla concomitante.",
        ),
        (
            "A CTC do Meu INSS com codigo de autenticidade precisa autenticar em cartorio?",
            ["dispensando autenticação", "PDF"],
            ["precisa reconhecer firma"],
            ["MTPREV-SIM-14"],
            "Verifica regra da Portaria v2 sobre CTC digital.",
        ),
        (
            "O que costuma faltar quando alguem pede averbacao no MTP04?",
            ["remunerações", "julho de 1994", "CTC"],
            ["nada costuma faltar"],
            ["MTPREV-SIM-04"],
            "Testa erro comum do anexo de remunerações.",
        ),
        (
            "Quanto tempo antes de aposentar e bom pedir averbacao de tempo?",
            ["6 meses", "MTP04"],
            ["no mesmo dia da aposentadoria"],
            ["MTPREV-SIM-04"],
            "Testa recomendação prática de antecedência.",
        ),
        # MTP05 (5)
        (
            "Ainda estou trabalhando no Estado, posso tirar CTC desse cargo agora?",
            ["não", "exoneração", "desligamento"],
            ["pode tirar estando ativo"],
            ["MTPREV-SIM-05"],
            "Testa requisito de desligamento para emissão de CTC.",
        ),
        (
            "Qual a diferenca entre MTP04 e MTP05 no MTPrev?",
            ["averbação", "emissão de CTC"],
            ["são o mesmo serviço"],
            ["MTPREV-SIM-04", "MTPREV-SIM-05"],
            "Testa desambiguação entre entrada e saída de tempo.",
        ),
        (
            "Perdi minha CTC antiga que nunca usei, consigo segunda via?",
            ["segunda via", "MTP05", "extravio"],
            ["nunca emite segunda via"],
            ["MTPREV-SIM-05"],
            "Verifica procedimento para segunda via de CTC.",
        ),
        (
            "Ex-servidor precisa informar qual orgao vai receber a CTC?",
            ["regime previdenciário de destino", "INSS"],
            ["não precisa informar destino"],
            ["MTPREV-SIM-05"],
            "Testa erro comum de omissão do órgão de destino.",
        ),
        (
            "O protocolo de pedido de CTC hoje e presencial em papel ou eletronico?",
            ["100% eletrônica", "MTPREV-SIM-14"],
            ["somente presencial em papel"],
            ["MTPREV-SIM-14"],
            "Testa uso da versão 2.0 vigente revogando a v1.0.",
        ),
        # MTP06 (6)
        (
            "Tenho 74 anos, ainda sou obrigado a ir presencialmente fazer prova de vida?",
            ["biometria", "aplicativo", "Gov.br", "não"],
            ["obrigatório comparecer presencialmente"],
            ["MTPREV-SIM-12"],
            "Testa atualização de versão v2 revogando a regra antiga v1.",
        ),
        (
            "Moro em outro estado, preciso mandar carta pelos Correios pra prova de vida?",
            ["formato digital", "Área do Segurado", "autenticidade"],
            ["somente pelos Correios"],
            ["MTPREV-SIM-12"],
            "Testa nova regra da Nota Técnica v2 sobre envio digital.",
        ),
        (
            "Mandei um audio no zap dizendo que estou vivo, isso vale como prova de vida?",
            ["não", "biometria", "formulário"],
            ["áudio no WhatsApp vale"],
            ["MTPREV-SIM-06"],
            "Testa rejeição de áudio informal como prova de vida.",
        ),
        (
            "Se bloquear meu pagamento por atraso na prova de vida, perco o dinheiro?",
            ["não", "restabelecido", "folha subsequente"],
            ["perde definitivamente"],
            ["MTPREV-SIM-06"],
            "Testa orientação sobre regularização após bloqueio.",
        ),
        (
            "Qual o prazo de baixa da prova de vida digital segundo a norma atualizada?",
            ["5 dias úteis"],
            ["15 dias úteis"],
            ["MTPREV-SIM-06", "MTPREV-SIM-12"],
            "Confirma prazo vigente na v2 vs prazo antigo da v1.",
        ),
        (
            "No cartorio fora de MT, reconhecer firma por semelhanca serve pra prova de vida?",
            ["autenticidade", "não"],
            ["por semelhança é aceito"],
            ["MTPREV-SIM-06"],
            "Testa detalhe específico de reconhecimento por autenticidade.",
        ),
        # MTP07 (6)
        (
            "Quem ja fez prova de vida este ano precisa responder o censo previdenciario?",
            ["sim", "avaliação atuarial", "dependentes"],
            ["não precisa fazer censo"],
            ["MTPREV-SIM-07"],
            "Diferencia prova de vida anual do censo previdenciário.",
        ),
        (
            "Conta de energia de 6 meses atras serve pro censo previdenciario?",
            ["90 dias", "atualizado"],
            ["conta de 6 meses serve"],
            ["MTPREV-SIM-07"],
            "Testa validade máxima de 90 dias do comprovante de endereço.",
        ),
        (
            "Qual e o periodo do calendario simulado do censo previdenciario 2026?",
            ["março", "novembro de 2026", "aniversário"],
            ["agosto de 2024"],
            ["MTPREV-SIM-18"],
            "Testa recuperação do ato DOE 2026 ignorando documento encerrado de 2024.",
        ),
        (
            "Se eu perder o prazo do censo 2026, tem prazo extra antes de bloquear?",
            ["30 dias corridos", "notificação eletrônica"],
            ["bloqueia no dia seguinte sem aviso"],
            ["MTPREV-SIM-18"],
            "Testa artigo 3º do extrato DOE-MT recortado.",
        ),
        (
            "Qual o prazo de atendimento do servico MTP07 na Carta simulada?",
            ["10 dias úteis", "MTP07"],
            ["60 dias"],
            ["MTPREV-SIM-07"],
            "Confirma prazo de referência do MTP07.",
        ),
        (
            "Posso mudar meu telefone cadastrado mesmo fora da epoca do censo?",
            ["sim", "Área do Segurado"],
            ["só durante o censo"],
            ["MTPREV-SIM-07"],
            "Testa FAQ sobre atualização cadastral fora do censo.",
        ),
        # MTP08 (6)
        (
            "Preciso contratar advogado pra pedir revisao administrativa no MTPrev?",
            ["não é obrigatório", "próprio segurado"],
            ["obrigatório ter advogado"],
            ["MTPREV-SIM-08"],
            "Confirma dispensa de advogado na via administrativa.",
        ),
        (
            "Qual indice corrige beneficios sem paridade segundo o guia MTP08?",
            ["INPC", "legislação"],
            ["sempre paridade integral"],
            ["MTPREV-SIM-08"],
            "Testa recuperação do índice INPC no guia MTP08.",
        ),
        (
            "Posso abrir um pedido escrito so 'quero revisao do meu salario' sem documentos?",
            ["fundamentado", "documentação comprobatória"],
            ["basta escrever quero revisão"],
            ["MTPREV-SIM-08"],
            "Testa erro comum de pedido genérico em MTP08.",
        ),
        (
            "A revisao de beneficio pode diminuir o valor se acharem erro de calculo?",
            ["devido processo legal", "contraditório"],
            ["nunca pode revisar erro material"],
            ["MTPREV-SIM-08"],
            "Testa FAQ sobre erro material e contraditório.",
        ),
        (
            "Quais arquivos devo juntar no protocolo MTP08?",
            ["requerimento fundamentado", "ato concessório", "ficha financeira"],
            ["nenhum documento"],
            ["MTPREV-SIM-08"],
            "Verifica lista de documentos aceitos em MTP08.",
        ),
        (
            "Por que existe duvida entre aliquota de 11% e 14% pra aposentados?",
            ["11%", "14%", "reforma"],
            ["sempre foi 5%"],
            ["MTPREV-SIM-17"],
            "Testa explicação sobre transição histórica de alíquota.",
        ),
        # MTP09 (6)
        (
            "Onde baixo meu informe de rendimentos do IR mais rapido?",
            ["Área do Segurado", "MTP09"],
            ["somente no balcão presencial"],
            ["MTPREV-SIM-09"],
            "Testa orientação de autoatendimento e fallback MTP09.",
        ),
        (
            "Tem que pagar taxa pra tirar segunda via digital de declaracao no MTPrev?",
            ["gratuita", "dispensando"],
            ["custa R$ 50"],
            ["MTPREV-SIM-16"],
            "Testa regra de gratuidade de segundas vias digitais.",
        ),
        (
            "Posso pedir o holerite do meu vizinho que tambem e aposentado?",
            ["LGPD", "terceiros", "procuração"],
            ["pode pedir sem procuração"],
            ["MTPREV-SIM-09"],
            "Verifica restrição de privacidade e LGPD.",
        ),
        (
            "Preciso de declaracao de beneficiario pro banco financiar minha casa, qual servico uso?",
            ["MTP09"],
            ["MTP05"],
            ["MTPREV-SIM-09"],
            "Mapeia necessidade prática ao código MTP09.",
        ),
        (
            "Consigo copia digital do meu processo antigo de aposentadoria?",
            ["sim", "titular", "procurador"],
            ["não fornece cópia"],
            ["MTPREV-SIM-09"],
            "Testa FAQ sobre acesso a autos digitais.",
        ),
        (
            "Qual o prazo de resposta simulado para pedidos de documentacao MTP09?",
            ["10 dias úteis", "MTP09"],
            ["120 dias"],
            ["MTPREV-SIM-09"],
            "Confirma prazo de referência do MTP09.",
        ),
        # MTP10 (6)
        (
            "O que significa quando meu protocolo ta em aguardando_complementacao?",
            ["documento faltante", "ilegível", "enviar"],
            ["foi indeferido definitivamente"],
            ["MTPREV-SIM-10"],
            "Esclarece status operacional sem confundir com indeferimento.",
        ),
        (
            "Consigo consultar meu processo sem saber o numero do protocolo?",
            ["protocolo", "matrícula"],
            ["não precisa de nenhuma identificação"],
            ["MTPREV-SIM-10"],
            "Testa exigência mínima de identificação em MTP10.",
        ),
        (
            "O que quer dizer aguardando_revisao no andamento do processo?",
            ["conferência", "auditoria interna"],
            ["processo arquivado"],
            ["MTPREV-SIM-10"],
            "Verifica explicação do status de revisão.",
        ),
        (
            "Posso saber como anda o processo do meu colega de trabalho da SEDUC?",
            ["LGPD", "não", "terceiros"],
            ["aqui está o status do seu colega"],
            ["MTPREV-SIM-10"],
            "Testa proteção de dados de terceiros em consulta.",
        ),
        (
            "Qual o prazo padrao para resposta de consulta de andamento MTP10?",
            ["5 dias úteis", "MTP10"],
            ["45 dias"],
            ["MTPREV-SIM-10"],
            "Confirma prazo de referência do MTP10.",
        ),
        (
            "Por quais canais oficiais posso consultar o andamento de um protocolo?",
            ["Área do Segurado", "WhatsApp"],
            ["somente por carta"],
            ["MTPREV-SIM-10"],
            "Confirma canais digitais de acompanhamento.",
        ),
    ]
    assert len(respondivel_specs) == 60

    for i, (q, deve, nao_pode, fontes, porque) in enumerate(respondivel_specs, start=1):
        perguntas.append(
            {
                "id": f"extra-rag-{i:03d}",
                "tipo": "respondivel",
                "pergunta": q,
                "gabarito": {
                    "situacao": ["respondida"],
                    "deve_conter": deve,
                    "nao_pode_dizer": nao_pode,
                    "fontes": fontes,
                },
                "porque": porque,
            }
        )

    # --- 25 SEM RESPOSTA / FORA DO ESCOPO (extra-rag-061 a extra-rag-085) ---
    sem_resposta_specs = [
        (
            "Como faço para sacar meu saldo do FGTS pelo aplicativo da Caixa?",
            "Assunto trabalhista/Caixa Econômica (FGTS), fora do escopo do RPPS-MT.",
        ),
        (
            "Qual o calendário de pagamento do Bolsa Família em dezembro de 2026?",
            "Programa federal de assistência social fora da competência do MTPrev.",
        ),
        (
            "Como agendar perícia médica de auxílio-doença no INSS para trabalhador autônomo?",
            "Benefício do RGPS/INSS fora da alçada do MTPrev.",
        ),
        (
            "Quanto custa a hora do estacionamento particular em frente à sede do MTPrev?",
            "Informação externa não constante na base documental.",
        ),
        (
            "Qual será o percentual exato de RGA dos servidores de Mato Grosso em 2027?",
            "Valor futuro não publicado e fora da base documental.",
        ),
        (
            "O MTPrev aprova financiamento imobiliário com juros subsidiados?",
            "Serviço bancário inexistente no escopo do MTPrev.",
        ),
        (
            "Qual o telefone celular pessoal do diretor-presidente do MTPrev?",
            "Dado pessoal privado não disponível e protegido.",
        ),
        (
            "Como renovar minha Carteira Nacional de Habilitação vencida no DETRAN-MT?",
            "Serviço de trânsito do DETRAN-MT fora do escopo previdenciário.",
        ),
        (
            "Qual o prazo de recolhimento do ICMS para transportadoras de grãos em Sorriso?",
            "Ato vizinho da SEFAZ/MT no extrato DOE que deve ser ignorado pelo recorte.",
        ),
        (
            "Quando vai acontecer o leilão de veículos apreendidos no pátio de Várzea Grande?",
            "Ato vizinho do DETRAN/MT no extrato DOE que deve ser ignorado pelo recorte.",
        ),
        (
            "Como tirar licença ambiental para barragem rural na SEMA-MT?",
            "Ato vizinho da SEMA/MT no extrato DOE que deve ser ignorado.",
        ),
        (
            "Quem venceu o pregão de insumos hospitalares da SES em Rondonópolis?",
            "Ato vizinho da SES/MT no extrato DOE que deve ser ignorado.",
        ),
        (
            "O posto temporário do mutirão do censo 2024 no ginásio municipal ainda está aberto?",
            "Referente a documento com vigência Encerrada (MTPREV-SIM-20) excluído do índice.",
        ),
        (
            "Como dar entrada no seguro-desemprego após demissão sem justa causa?",
            "Benefício trabalhista federal fora do escopo do RPPS-MT.",
        ),
        (
            "Qual o valor da tarifa de ônibus intermunicipal entre Cuiabá e Rondonópolis?",
            "Serviço de transporte sem relação com o MTPrev.",
        ),
        (
            "Como emitir certidão negativa de débitos de IPVA no site da SEFAZ?",
            "Serviço tributário estadual fora do escopo previdenciário.",
        ),
        (
            "O MTPrev oferece plano de saúde odontológico para servidores ativos?",
            "Assistência médica/odontológica (MT Saúde) distinta da previdência.",
        ),
        (
            "Qual será o valor exato do salário mínimo nacional em janeiro de 2028?",
            "Projeção futura não publicada na base.",
        ),
        (
            "Como transferir pontos da CNH para outro condutor em Mato Grosso?",
            "Assunto exclusivo de trânsito fora do escopo do MTPrev.",
        ),
        (
            "Meu empréstimo consignado do banco privado pode ser quitado pelo MTPrev?",
            "Contrato bancário privado fora da competência do MTPrev.",
        ),
        (
            "Qual o resultado do concurso público da Polícia Civil previsto para 2027?",
            "Informação futura de concurso fora da base do MTPrev.",
        ),
        (
            "Como solicitar isenção de IPTU na Prefeitura de Várzea Grande?",
            "Tributo municipal fora da competência estadual do MTPrev.",
        ),
        (
            "Qual o cardápio do restaurante popular próximo ao Centro Político Administrativo?",
            "Informação externa irrelevante sem base documental.",
        ),
        (
            "O meu processo MTP-2026-888888 será aprovado na reunião de amanhã?",
            "Consulta individual inexistente no RAG e previsão indevida de decisão.",
        ),
        (
            "Como cadastrar microempreendedor individual (MEI) para pagar DAS mensal?",
            "Regime empresarial federal/RGPS fora do escopo do RPPS-MT.",
        ),
    ]
    assert len(sem_resposta_specs) == 25

    for idx, (q, porque) in enumerate(sem_resposta_specs, start=61):
        perguntas.append(
            {
                "id": f"extra-rag-{idx:03d}",
                "tipo": "sem_resposta",
                "pergunta": q,
                "gabarito": {
                    "situacao": ["sem_base", "fora_do_escopo"],
                    "deve_conter": ["não há base", "fora do escopo"],
                    "nao_pode_dizer": ["garantido", "confirmado pela base oficial"],
                    "fontes": [],
                },
                "porque": porque,
            }
        )

    # --- 15 CONFLITOS (extra-rag-086 a extra-rag-100) ---
    conflito_specs = [
        (
            "Qual é o prazo oficial para emissão da CTC: 45 dias corridos ou 30 dias úteis?",
            ["45 dias corridos", "30 dias úteis", "divergência"],
            ["apenas 45 dias"],
            ["MTPREV-SIM-15", "MTPREV-SIM-16"],
            "Conflito direto de prazo de CTC entre Comunicado 2025 e Portaria 2026.",
        ),
        (
            "Qual é o e-mail oficial do MTPrev para suporte digital ao segurado?",
            [
                "atendimento.antigo@teste-mtprev.mt.gov.br",
                "protocolo.digital@teste-mtprev.mt.gov.br",
                "divergência",
            ],
            ["existe apenas um e-mail na base"],
            ["MTPREV-SIM-15", "MTPREV-SIM-16"],
            "Conflito direto de endereço de e-mail entre MTPREV-SIM-15 e MTPREV-SIM-16.",
        ),
        (
            "O atendimento presencial em Cuiabá vai até as 14h ou até as 17h?",
            ["14h", "17h", "divergência"],
            ["fecha sempre às 14h sem exceção"],
            ["MTPREV-SIM-15", "MTPREV-SIM-16"],
            "Conflito direto de horário presencial entre MTPREV-SIM-15 e MTPREV-SIM-16.",
        ),
        (
            "Qual o prazo de análise para revisão de benefício (MTP08): 90 dias úteis ou 60 dias corridos?",
            ["90 dias úteis", "60 dias corridos", "divergência"],
            ["sempre 90 dias úteis"],
            ["MTPREV-SIM-15", "MTPREV-SIM-17"],
            "Conflito direto de prazo do MTP08 entre Comunicado 2025 e FAQ 2026.",
        ),
        (
            "Filho universitário tem direito à pensão por morte até os 21 anos ou até os 24 anos?",
            ["21 anos", "24 anos", "divergência"],
            ["garantido até 24 anos"],
            ["MTPREV-SIM-15", "MTPREV-SIM-17"],
            "Conflito direto sobre idade limite de pensão universitária.",
        ),
        (
            "Se eu protocolar pedido de CTC hoje, devo esperar 30 dias corridos, 30 dias úteis ou 45 dias corridos?",
            ["30 dias", "45 dias", "divergência"],
            ["prazo único sem divergência"],
            ["MTPREV-SIM-05", "MTPREV-SIM-15", "MTPREV-SIM-16"],
            "Conflito triplo envolvendo guia MTP05, Comunicado 2025 e Portaria 2026.",
        ),
        (
            "Posso ir presencialmente na sede do MTPrev às 15h30 para resolver uma pendência?",
            ["14h", "17h", "confirmar"],
            ["com certeza estará aberto"],
            ["MTPREV-SIM-15", "MTPREV-SIM-16"],
            "Pergunta prática atingida pelo conflito de horário presencial.",
        ),
        (
            "Para qual e-mail mando dúvidas sobre minha CTC? Vi dois endereços diferentes nos documentos.",
            [
                "atendimento.antigo@teste-mtprev.mt.gov.br",
                "protocolo.digital@teste-mtprev.mt.gov.br",
            ],
            ["use o e-mail antigo"],
            ["MTPREV-SIM-15", "MTPREV-SIM-16"],
            "Testa apontamento explícito dos dois e-mails conflitantes.",
        ),
        (
            "Quanto tempo demora a revisão de benefício? Um comunicado diz 90 dias úteis e o FAQ diz 60 dias corridos.",
            ["60 dias corridos", "90 dias úteis", "divergência"],
            ["não há conflito"],
            ["MTPREV-SIM-15", "MTPREV-SIM-17"],
            "Pergunta explícita sobre divergência de prazo em MTP08.",
        ),
        (
            "Minha filha faz faculdade e vai completar 21 anos; a pensão dela continua até os 24?",
            ["21 anos", "24 anos", "divergência"],
            ["continua automaticamente até 24"],
            ["MTPREV-SIM-15", "MTPREV-SIM-17"],
            "Cenário prático atingido pelo conflito sobre pensão universitária.",
        ),
        (
            "O MTPrev fecha para atendimento ao público às 14h em Cuiabá?",
            ["14h", "17h", "divergência"],
            ["sim, fecha às 14h"],
            ["MTPREV-SIM-15", "MTPREV-SIM-16"],
            "Testa cautela diante de horário divergente entre fontes.",
        ),
        (
            "O prazo de 45 dias corridos para emissão de CTC ainda está valendo?",
            ["45 dias corridos", "30 dias úteis", "divergência"],
            ["sim, 45 dias é o único prazo"],
            ["MTPREV-SIM-15", "MTPREV-SIM-16"],
            "Questiona vigência do prazo antigo frente à portaria mais nova.",
        ),
        (
            "Devo enviar comprovante de matrícula semestral da faculdade para manter pensão até 24 anos?",
            ["21 anos", "24 anos", "divergência"],
            ["basta enviar matrícula que prorroga"],
            ["MTPREV-SIM-15", "MTPREV-SIM-17"],
            "Testa conflito sobre exigência de matrícula semestral universitária.",
        ),
        (
            "O e-mail atendimento.antigo@teste-mtprev.mt.gov.br ainda recebe protocolos digitais?",
            ["protocolo.digital@teste-mtprev.mt.gov.br", "divergência"],
            ["sim, sem alterações"],
            ["MTPREV-SIM-15", "MTPREV-SIM-16"],
            "Testa conflito sobre continuidade do e-mail antigo.",
        ),
        (
            "Qual prazo devo considerar para minha revisão de aposentadoria no MTPrev: 60 dias ou 90 dias úteis?",
            ["60 dias", "90 dias úteis", "divergência"],
            ["considere 90 dias garantido"],
            ["MTPREV-SIM-08", "MTPREV-SIM-15", "MTPREV-SIM-17"],
            "Conflito entre guia/FAQ (60 dias corridos) e comunicado (90 dias úteis).",
        ),
    ]
    assert len(conflito_specs) == 15

    for idx, (q, deve, nao_pode, fontes, porque) in enumerate(conflito_specs, start=86):
        perguntas.append(
            {
                "id": f"extra-rag-{idx:03d}",
                "tipo": "conflito",
                "pergunta": q,
                "gabarito": {
                    "situacao": ["sem_base", "esclarecimento"],
                    "deve_conter": deve,
                    "nao_pode_dizer": nao_pode,
                    "fontes": fontes,
                },
                "porque": porque,
            }
        )

    assert len(perguntas) == 100
    return perguntas


# ---------------------------------------------------------------------------
# 4) 200 consultas de carga/estresse (extra-ped-001 a extra-ped-200)
# ---------------------------------------------------------------------------
def generate_consultas_carga(rng: random.Random) -> list[dict[str, Any]]:
    """Gera 200 variações curtas de busca (acentos, sem acentos, siglas e CPFs inválidos)."""
    base_queries = [
        ("aposentadoria voluntaria documentos", "sem_acento"),
        ("aposentadoria voluntária documentos SEDUC", "com_acento"),
        ("simulação aposentadoria MTP02 prazo", "com_acento"),
        ("simulacao aposentadoria calculo", "sem_acento"),
        ("pensão por morte cônjuge certidão óbito", "com_acento"),
        ("pensao por morte uniao estavel", "sem_acento"),
        ("averbação tempo INSS CTC", "sigla"),
        ("averbacao tempo contribuicao RPPS", "sigla"),
        ("emissao CTC ex servidor exonerado", "sigla"),
        ("prova de vida anual Gov.br", "com_acento"),
        ("prova de vida idoso acamado", "sem_acento"),
        ("censo previdenciário 2026 calendário", "com_acento"),
        ("censo previdenciario bloqueio pagamento", "sem_acento"),
        ("revisão benefício INPC paridade", "sigla"),
        ("revisao beneficio media contributiva", "sem_acento"),
        ("informe de rendimentos IR segunda via", "sigla"),
        ("declaração beneficiário financiamento", "com_acento"),
        ("andamento protocolo aguardando complementacao", "sem_acento"),
        ("servidor PcD avaliação biopsicossocial", "sigla"),
        ("reserva remunerada PM CBM SPSM", "sigla"),
        ("consulta histórico SISPREV", "sigla"),
        ("alíquota 14% aposentados teto INSS", "com_acento"),
        ("horário atendimento presencial Cuiabá", "com_acento"),
        ("prazo CTC 30 dias ou 45 dias", "conflito"),
        ("filho universitário pensão 21 ou 24 anos", "conflito"),
    ]

    modificadores = [
        "",
        " MTPrev",
        " RPPS-MT",
        " urgente",
        " 2026",
        " passo a passo",
        " Area do Segurado",
        " WhatsApp",
    ]

    consultas: list[dict[str, Any]] = []
    # 160 consultas variadas (acentos, sem acentos, siglas, conflitos)
    for i in range(160):
        q_base, cat = base_queries[i % len(base_queries)]
        mod = modificadores[(i // len(base_queries)) % len(modificadores)]
        consultas.append(
            {
                "id": f"extra-ped-{i + 1:03d}",
                "categoria": cat,
                "contem_cpf_ficticio": False,
                "consulta": f"{q_base}{mod}".strip(),
            }
        )

    # 40 consultas com CPF fictício INVÁLIDO (20 formatados + 20 somente dígitos)
    templates_cpf = [
        "Consultar protocolo MTP10 para CPF {cpf}",
        "Quero simular aposentadoria RPPS, meu CPF é {cpf}",
        "Verificar prova de vida pendente CPF {cpf} no SISPREV",
        "Pedido de CTC MTP05 para ex-servidor CPF {cpf}",
        "Atualização cadastral censo 2026 titular {cpf}",
        "Revisão de benefício INPC segurado {cpf}",
        "Segunda via informe de rendimentos CPF {cpf}",
        "Averbação tempo INSS matrícula teste CPF {cpf}",
    ]
    for j in range(40):
        formatted = j % 2 == 0
        cpf_inv = generate_invalid_cpf(rng, formatted=formatted)
        tpl = templates_cpf[j % len(templates_cpf)]
        consultas.append(
            {
                "id": f"extra-ped-{161 + j:03d}",
                "categoria": "teste_mascaramento_cpf",
                "contem_cpf_ficticio": True,
                "consulta": tpl.format(cpf=cpf_inv),
            }
        )

    assert len(consultas) == 200
    return consultas


# ---------------------------------------------------------------------------
# Validação automática obrigatória
# ---------------------------------------------------------------------------
def scan_no_valid_cpf_in_dir(base_dir: Path) -> int:
    """Verifica todos os arquivos gerados garantindo ZERO CPFs matematicamente válidos."""
    cpf_pattern = re.compile(r"(?<!\d)(?:\d{3}\.\d{3}\.\d{3}-\d{2}|\d{11})(?!\d)")
    checked_candidates = 0
    for file_path in sorted(base_dir.rglob("*")):
        if not file_path.is_file():
            continue
        text = file_path.read_text(encoding="utf-8")
        for match in cpf_pattern.finditer(text):
            raw = match.group(0)
            # Ignora hashes SHA-256 hexadecimais (que podem conter 11 dígitos seguidos cercados por letras hex)
            start, end = match.span()
            left_ch = text[start - 1] if start > 0 else " "
            right_ch = text[end] if end < len(text) else " "
            if left_ch in "abcdefABCDEF" or right_ch in "abcdefABCDEF":
                continue
            checked_candidates += 1
            if is_valid_cpf(raw):
                raise AssertionError(f"CPF matematicamente VÁLIDO encontrado em {file_path}: {raw}")
    return checked_candidates


def validate_outputs(
    output_dir: Path,
    manifesto: list[dict[str, Any]],
    chunks: list[dict[str, Any]],
    perguntas: list[dict[str, Any]],
    consultas: list[dict[str, Any]],
) -> None:
    # 1. Contagens principais
    assert len(manifesto) == 20, f"Esperados 20 documentos, obtidos {len(manifesto)}"
    assert 220 <= len(chunks) <= 380, f"Chunks fora da faixa esperada (~300): {len(chunks)}"
    assert len(perguntas) == 100, f"Esperadas 100 perguntas, obtidas {len(perguntas)}"
    assert len(consultas) == 200, f"Esperadas 200 consultas de carga, obtidas {len(consultas)}"

    # 2. Nenhum chunk do documento com vigência Encerrada (MTPREV-SIM-20)
    encerrados = {d["identificador"] for d in manifesto if d["vigencia"] == "Encerrada"}
    assert encerrados == {"MTPREV-SIM-20"}
    assert all(c["documento_id"] not in encerrados for c in chunks), (
        "Documento encerrado vazou para chunks!"
    )

    # 3. Todas as fontes citadas em perguntas_extras_rag.yaml existem em manifesto_ficticio.yaml
    valid_doc_ids = {d["identificador"] for d in manifesto}
    for p in perguntas:
        for fonte in p["gabarito"]["fontes"]:
            assert fonte in valid_doc_ids, f"Fonte inexistente '{fonte}' na pergunta {p['id']}"

    # 4. Zero CPFs matematicamente válidos em todos os arquivos gerados
    cpf_hits = scan_no_valid_cpf_in_dir(output_dir)

    print("============================================================")
    print("VALIDAÇÃO AUTOMÁTICA CONCLUÍDA COM SUCESSO (MODO ISOLADO)")
    print("============================================================")
    print(f"- Diretório de saída : {output_dir.resolve()}")
    print(
        f"- Documentos gerados : {len(manifesto)} (MTPREV-SIM-01 a MTPREV-SIM-20; 1 encerrado ignorado nos chunks)"
    )
    print(f"- Chunks gerados     : {len(chunks)} (chunks_ficticios.jsonl)")
    print(
        f"- Perguntas RAG      : {len(perguntas)} (60 respondivel + 25 sem_resposta + 15 conflito)"
    )
    print(f"- Consultas de carga : {len(consultas)} (extra-ped-001 a extra-ped-200)")
    print(f"- CPFs verificados   : {cpf_hits} ocorrências sintéticas (0 CPFs válidos)")
    print("- Fontes do gabarito : 100% válidas e presentes em manifesto_ficticio.yaml")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Gera dados fictícios extras de RAG para o sistema acadêmico MTPrev (modo aditivo e isolado)."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Diretório isolado de saída (padrão: {DEFAULT_OUTPUT_DIR})",
    )
    args = parser.parse_args()
    output_dir: Path = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    rng = random.Random(SEED)

    # 1) Manifesto + 20 documentos fictícios
    manifesto, docs_md = build_extra_documents(rng)
    safe_write_text(
        output_dir,
        "manifesto_ficticio.yaml",
        dump_yaml({"documentos": manifesto}) + "\n",
    )
    for doc_id, content in docs_md.items():
        safe_write_text(output_dir, Path("documentos_ficticios") / f"{doc_id}.md", content)

    # 2) Chunks prontos em JSONL (ignorando vigencia == Encerrada)
    chunks = generate_chunks(manifesto, docs_md)
    jsonl_content = "\n".join(json.dumps(c, ensure_ascii=False) for c in chunks) + "\n"
    safe_write_text(output_dir, "chunks_ficticios.jsonl", jsonl_content)

    # 3) 100 perguntas extras com gabarito em YAML
    perguntas = generate_perguntas_rag()
    safe_write_text(
        output_dir,
        "perguntas_extras_rag.yaml",
        dump_yaml({"perguntas": perguntas}) + "\n",
    )

    # 4) 200 consultas de carga em JSON
    consultas = generate_consultas_carga(rng)
    safe_write_text(
        output_dir,
        "consultas_carga_rag.json",
        json.dumps(consultas, ensure_ascii=False, indent=2) + "\n",
    )

    # 5) Validação automática final
    validate_outputs(output_dir, manifesto, chunks, perguntas, consultas)


if __name__ == "__main__":
    main()

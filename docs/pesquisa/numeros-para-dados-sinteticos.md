# Números reais para calibrar o gerador de dados sintéticos (MTPrev)

Todo número abaixo foi lido em documento aberto em 2026-12-08 (data de acesso de todas as fontes). Valor calculado leva a marca **derivado** com a conta. Nenhum dado de pessoa real entra no gerador: nomes, CPFs, endereços e telefones vêm do Faker.

## Fontes

| ID | Documento | URL |
|---|---|---|
| S1 | TCE-MT, Processo 1915584/2024 (Contas de Governo 2024), relatório técnico da gestão previdenciária, doc. 602420/2025 | https://www.tce.mt.gov.br/processo/documento/1915584/2024/602420/2025 |
| S2 | TCE-MT, Processo 1915584/2024, doc. 597378/2025: resposta do MTPrev ao Ofício 001/2025/6ªSECEX, com Avaliação Atuarial 2025 (data-base 30/09/2024): Plano Previdenciário PDF pp.56–156, Plano Financeiro pp.157–255, Militar (SPSM) pp.256–334, Nota Técnica 01/2025/DASIS pp.335–342, DRAA 2025 pp.343–436 | https://www.tce.mt.gov.br/processo/documento/1915584/2024/597378/2025 |
| S3 | SEPLAG-MT, Boletim de Indicadores de Pessoal 2024 (Poder Executivo, ref. nov/2024, fonte SEAP/NG39), cópia do Wayback Machine | https://web.archive.org/web/2025id_/https://seplag.mt.gov.br/images/files/BOLETIMDEINDICADORESDEPESSOAL202428032025182617.pdf |
| S4 | MTPrev, Relatório Analítico RAG 2025 | https://www.mtprev.mt.gov.br/documents/d/mt-prev/relatorio_analitico_rag-2025 |
| S5 | MTPrev, Relatório de Governança Corporativa, 3º trimestre 2026 | https://www.mtprev.mt.gov.br/documents/5342163/79733123/3%C2%BA+trimestre+2026+-+Relat%C3%B3rio+de+Governan%C3%A7a+Corporativa.pdf/087f7074-6521-c1db-4024-6cc2d524655f?version=1.0 |
| S6 | MTPrev, Relatório de Governança Corporativa 2025, 4º trimestre | https://www.mtprev.mt.gov.br/documents/5342163/74013617/Relat%C3%B3rio+de+Governan%C3%A7a+Corporativa+2025+-+4%C2%BA+Trimestre.pdf/b4d4117a-76df-8f2f-c91f-ed45c462b35d?version=1.1 |
| S7 | LC estadual 612/2019, texto original (DOE-MT 28/01/2019 nº 27431); alterações posteriores não conferidas | https://storage.al.mt.gov.br/api/v1/download/default/385883 |
| S8 | IBGE, API de agregados, tabela 6579 (estimativas de população), variável 9324, período 2026 | https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos/-1/variaveis/9324?localidades=N6[N3[51]] |
| S9 | Faker, repositório oficial `joke2k/faker`, branch master, `faker/providers/*/pt_BR/__init__.py`; release mais recente v40.69.0 (2026-12-02) | https://github.com/joke2k/faker/tree/master/faker/providers |
| S10 | Ministério da Previdência, API CADPREV, tabela DRAA_ESTATISTICA, ente "Governo do Estado do Mato Grosso": a mesma massa de S1/S2 (§1.1 e §1.2) em JSON, exercícios 2015–2026, conferida em 2026-12-16 (exercício 2025 = data-base 30/09/2024). É o conjunto real das camadas (`rpps_segurados`) | https://apicadprev.trabalho.gov.br/DRAA_ESTATISTICA?sg_uf=MT&no_ente=Governo%20do%20Estado%20do%20Mato%20Grosso |

Contexto que afeta a leitura dos números (S1, S2): o RPPS-MT tem segregação de massas (Lei 11.643/2021). O **Plano Financeiro** cobre ingresso até 31/12/2013 e benefícios concedidos até 31/12/2017. O **Plano Previdenciário** cobre ingresso desde 01/01/2014 e benefícios desde 01/01/2018. Os militares (PM e CBM) estão no **SPSM**, também gerido pelo MTPrev. As alíquotas são 14% do servidor e 28% patronal (S2, PDF p.80, Quadro 3).

---

## 1. População segurada

### 1.1 Massa por plano (data-base 30/09/2024)

| Item | Valor | Ano | Fonte | Observação |
|---|---|---|---|---|
| Previdenciário: ativos / aposentados / pensionistas | 12.970 / 3.471 / 1.634 (total 18.075) | 2024 | S2, PDF p.81, Quadro 4; S1, PDF p.14 | Mais 1.491 afastados ou cedidos (S2, Quadro 5) |
| Financeiro: ativos / aposentados / pensionistas | 28.913 / 22.556 / 4.786 (total 56.255) | 2024 | S2, PDF p.181, Quadro 4; S1, PDF p.14 | Mais 3.852 afastados |
| Militar (SPSM): ativos / inativos / pensionistas | 8.398 / 3.985 / 1.658 (total 14.041) | 2024 | S2, PDF p.276 | A p.334 cita 1.361 pensionistas, que coincide com o nº de instituidores (p.306) |
| Civil (Prev + Fin) | 41.883 / 26.027 / 6.420 | 2024 | **derivado**: 12.970+28.913; 3.471+22.556; 1.634+4.786 | |
| Total RPPS (civil + militar) | 50.281 / 30.012 / 8.078 (total 88.371) | 2024 | **derivado**: soma das três linhas acima | |
| Razão ativos/inativos | Prev 2,54; Fin 1,06 | 2024 | S1, PDF p.15 | Em 2021 eram 2,75 e 1,14 |
| Déficit atuarial | Prev R$ 1.709.857.030,82; Fin R$ 35.869.464.922,00; SPSM R$ 24.528.004.026,43 | 2025 | S1, PDF p.21 | |

### 1.2 Série histórica 2021–2024 (data-base 30/09 de cada ano)

| Plano / grupo | 2021 | 2022 | 2023 | 2024 | Fonte |
|---|---|---|---|---|---|
| Prev ativos | 11.828 | 12.245 | 12.389 | 12.970 | S1, PDF p.14 |
| Prev aposentados | 3.205 | 3.433 | 3.416 | 3.471 | idem |
| Prev pensionistas | 1.099 | 1.567 | 1.646 | 1.634 | idem |
| Fin ativos | 30.284 | 29.589 | 28.554 | 28.913 | idem |
| Fin aposentados | 22.286 | 22.621 | 22.667 | 22.556 | idem |
| Fin pensionistas | 4.236 | 4.640 | 4.690 | 4.786 | idem |

Inconsistência na fonte: a nota da tabela em S1 diz "data-base 30/09/2023" para as avaliações de 2025, mas as próprias avaliações (S2) dizem 30/09/2024.

### 1.3 Posição recente, só Poder Executivo

| Data | Financeiro (apos. / pens. / ativos) | Previdenciário (apos. / pens. / ativos) | Militar (inativos / pens. / ativos) | Fonte |
|---|---|---|---|---|
| dez/2025 | 21.349 / 4.483 / 23.567 | 2.902 / 1.432 / 11.919 | 4.155 / 1.708 / 8.334 | S6, p.6 |
| set/2026 | 21.486 / 4.644 / 22.987 | 2.910 / 1.438 / 13.719 | 4.217 / 1.720 / 9.135 | S5, p.6 |

Estes números cobrem só o Executivo e não somam com 1.1.

### 1.4 Sexo

| Grupo | F / M | % feminino | Ano | Fonte |
|---|---|---|---|---|
| Prev ativos | 7.422 / 5.548 | 57,22% (**derivado**) | 2024 | S2, PDF p.110, Quadro 21 |
| Fin ativos | 16.575 / 12.338 | 57,33% (**derivado**) | 2024 | S2, PDF p.207 |
| Civil ativos | 23.997 / 17.886 | 57,30% (**derivado**: 23.997/41.883) | 2024 | S2 |
| Prev aposentados | 2.205 / 1.266 | | 2024 | S2, PDF p.112, Quadro 26 |
| Fin aposentados | 17.720 / 4.836 | | 2024 | S2, PDF p.209 |
| Civil aposentados | 19.925 / 6.102 | 76,56% (**derivado**) | 2024 | S2 |
| Prev pensionistas | 1.013 / 621 | | 2024 | S2, PDF p.113, Quadro 28 |
| Fin pensionistas | 3.449 / 1.337 | | 2024 | S2, PDF p.210 |
| Civil pensionistas | 4.462 / 1.958 | 69,50% (**derivado**) | 2024 | S2 |
| Militar ativos | 764 / 7.634 | 9,10% (**derivado**) | 2024 | S2, PDF p.303 |
| Militar inativos | 216 / 3.769 | 5,42% (**derivado**) | 2024 | S2, PDF p.305 |
| Militar pensionistas | 1.471 / 187 | 88,72% (**derivado**) | 2024 | S2, PDF p.306 |
| Executivo, efetivos | 21.431 / 22.648 | 48,62% (**derivado**: 21.431/44.079) | nov/2024 | S3, PDF p.17, Tab.06 |
| Executivo, todos os ativos (com temporários) | 54.991 / 34.979 | 61% | nov/2024 | S3, PDF p.17, Tab.05 |

### 1.5 Faixa etária dos ativos (contagens)

| Faixa | Prev | Fin | Militar | Fonte |
|---|---|---|---|---|
| ≤25 | 94 | 0 | 71 | S2: Prev PDF pp.110–111 (Quadro 23); Fin PDF p.208; Mil PDF p.304 |
| 26–30 | 839 | 5 | 707 | idem |
| 31–35 | 2.476 | 612 | 2.360 | idem |
| 36–40 | 3.510 | 2.652 | 1.859 | idem |
| 41–45 | 2.695 | 5.047 | 1.500 | idem |
| 46–50 | 1.660 | 6.302 | 1.466 | idem |
| 51–55 | 898 | 5.771 | 386 | idem |
| 56–60 | 475 | 4.299 | 43 | idem |
| 61–65 | 219 | 2.340 | 5 | idem |
| 66–75 | 103 | 1.849 | 1 | idem |
| >75 | 1 | 36 | 0 | idem |

Executivo, efetivos por idade (S3, PDF pp.24–25, Tab.10/11, nov/2024): ≤20: 3; 21–30: 1.655; 31–40: 12.402; 41–50: 17.120; 51–60: 9.941; 61–70: 2.749; >70: 209 (soma 44.079, **derivado**).

### 1.6 Por Poder e órgão (DRAA 2025, data-base 30/09/2024)

| Poder (órgãos no DRAA) | Ativos | % | Aposentados | % | Fonte |
|---|---|---|---|---|---|
| Executivo (SEGES + MTPREV) | 36.945 | 88,21% | 24.424 | 93,84% | S2, DRAA: Prev PDF pp.351–352, Fin pp.378–379; **derivado** (soma dos dois planos) |
| Judiciário (TJMT) | 3.544 | 8,46% | 1.054 | 4,05% | idem |
| Ministério Público (PGJ) | 464 | 1,11% | 119 | 0,46% | idem |
| TCE-MT | 405 | 0,97% | 180 | 0,69% | idem |
| Defensoria (DPE-MT) | 325 | 0,78% | 12 | 0,05% | idem |
| Legislativo (ALMT) | 200 | 0,48% | 238 | 0,91% | idem |
| **Total civil** | 41.883 | | 26.027 | | **derivado** |

Observações:
- Os 6.420 pensionistas civis estão todos lançados sob o MTPREV, então o DRAA não permite reparti-los por Poder.
- Erro na fonte: o DRAA (S2, PDF pp.343–344) classifica a ALMT como "Judiciário" e o TJ como "Legislativo". Este documento usa a classificação correta.
- Uma linha da PGJ tem valores inconsistentes entre si.

Efetivos do Executivo por órgão (S3, nov/2024, soma 44.079 **derivado**):

| Órgão | Efetivos | Órgão | Efetivos | Órgão | Efetivos |
|---|---|---|---|---|---|
| SEDUC | 17.948 | SEPLAG | 519 | SEDEC | 64 |
| PM | 6.627 | SEMA | 479 | AGER | 61 |
| SESP | 4.473 | SETASC | 315 | IPEM | 57 |
| PJC | 3.154 | SINFRA | 201 | JUCEMAT | 48 |
| SES | 2.898 | PGE | 200 | INTERMAT | 43 |
| UNEMAT | 1.353 | SECITECI | 167 | NOVA CHANCE | 38 |
| CBM | 1.280 | CASA CIVIL | 153 | SEAF | 37 |
| SEFAZ | 1.060 | CGE | 143 | MT SAUDE | 20 |
| INDEA | 879 | MTPREV | 89 | SECOM | 10 |
| DETRAN | 853 | SECEL | 86 | FAPEMAT | 10 |
| POLITEC | 810 | | | ERMAT | 4 |

Outros números do Executivo:
- Tab.01 (S3, PDF p.13): efetivo 39.144; efetivo comissionado 4.935; exclusivamente comissionado + eletivo 1.693; temporário 44.198; aposentado 28.318; pensionista 7.632; total 125.920.
- Tab.04 (S3, PDF p.17): 89.970 ativos. A SEDUC tem 55.623, dos quais 37.656 temporários.
- MTPrev: 248 pessoas na força de trabalho em dez/2024 (S2, Nota Técnica DASIS, PDF p.341).

### 1.7 Carreira e cargo

| Grupo | Valor | Ano | Fonte | Observação |
|---|---|---|---|---|
| Civil ativos: demais servidores | 30.186 (72,07%) | 2024 | S2, DRAA (pp.351–352, 378–379); **derivado** | |
| Civil ativos: professor da educação básica | 10.577 (25,25%) | 2024 | idem | |
| Civil ativos: magistrados e membros | 664 (1,59%) | 2024 | idem | |
| Civil ativos: professor de ensino superior | 456 (1,09%) | 2024 | idem | |
| Prev ativos: professor / não professor | 4.025 / 8.945 | 2024 | S2, PDF p.110, Quadro 22 | |
| Fin ativos: professor / não professor | 6.552 / 22.361 | 2024 | S2, PDF p.207 | |

Efetivos do Executivo por categoria (S3, PDF p.15, Tab.02, nov/2024):

| Categoria | Efetivos |
|---|---|
| Prof. Educação Básica | 17.971 |
| Carreira Militar | 8.331 |
| Prof. Sistema Penitenciário | 3.180 |
| Polícia Civil | 3.139 |
| Prof. do SUS | 2.906 |
| Prof. Área Meio | 1.218 |
| Prof. Desenv. Econômico Social | 1.124 |
| Prof. Sistema Nacional de Trânsito | 860 |
| Prof. INDEA | 853 |
| Prof. Sistema Socioeducativo | 723 |
| Professor Educação Superior | 691 |
| Polícia Técnica | 679 |
| Prof. Técnico Educação Superior | 677 |
| Grupo TAF | 527 |
| Prof. Meio Ambiente | 388 |
| Ag. Adm. Fazendária | 156 |
| Prof. CEPROTEC | 124 |
| Procurador do Estado | 111 |
| Auditor do Estado | 98 |
| Gestores | 93 |
| PCCS/92 | 19 |

Total da tabela: 44.079. As categorias listadas somam 43.868; as não listadas aqui somam 211 (**derivado**).

---

## 2. Remuneração, base de contribuição e benefício

| Item | Valor | Ano | Fonte | Observação |
|---|---|---|---|---|
| Rem. média dos ativos: Prev / Fin / Mil | R$ 9.220,94 / R$ 12.750,20 / R$ 11.663,43 | 2024 | S2, PDF p.81, p.181, p.276 | Folhas: Prev R$ 119.595.530,21; Fin R$ 368.646.603,01 |
| Rem. média dos ativos civis (ponderada) | R$ 11.657,29 | 2024 | **derivado**: (119.595.530,21 + 368.646.603,01) / 41.883 | |
| Rem. média por sexo, ativos (F / M) | Prev R$ 8.002,63 / R$ 10.850,75; Fin R$ 11.301,83 / R$ 14.695,96 | 2024 | S2, PDF p.110 e p.207 | |
| Rem. média, professor / não professor | Prev R$ 6.803,49 / R$ 10.308,72; Fin R$ 8.068,72 / R$ 14.121,92 | 2024 | S2, PDF p.110 e p.207 | |
| Rem. média por carreira (civil) | demais R$ 12.100,91; prof. ed. básica R$ 7.583,63; magistrados e membros R$ 36.924,75; prof. ensino superior R$ 23.197,82 | 2024 | S2, DRAA; **derivado** (folha ÷ quantidade) | |
| Base de cálculo média dos ativos, Prev | R$ 9.044,48 (2025) / R$ 8.883,59 (2024) | 2025 | S2, PDF p.155, Quadro 22 | |
| Benefício médio dos aposentados: Prev / Fin / Mil | R$ 12.361,68 / R$ 10.349,80 / R$ 13.931,99 | 2024 | S2, PDF p.81, p.181, p.276 | Folhas: Prev R$ 42.907.392,01; Fin R$ 233.450.040,66 |
| Benefício médio de aposentadoria, civil | R$ 10.618,11 | 2024 | **derivado**: 276.357.432,67 / 26.027 | |
| Aposentadoria por sexo (F / M) | Prev R$ 11.255,92 / R$ 14.287,59; Fin R$ 9.173,67 / R$ 14.659,34 | 2024 | S2, PDF p.112 e p.209 | |
| Pensão média: Prev / Fin / Mil | R$ 7.033,27 / R$ 6.966,06 / R$ 9.496,37 | 2024 | S2, PDF p.81, p.181, p.276 | A p.155 traz R$ 6.904,77 para o Prev (outra data de referência) |
| Pensão média, civil | R$ 6.983,17 | 2024 | **derivado**: (11.492.361,74 + 33.339.565,97) / 6.420 | |
| Pensão por sexo do pensionista (F / M) | Prev R$ 7.893,03 / R$ 5.630,80; Fin R$ 7.479,77 / R$ 5.640,87 | 2024 | S2, PDF p.113 e p.210 | |
| Contribuição de aposentado e pensionista | Isenção de R$ 3.908,02 até R$ 10.658,24; acima disso, isenção de R$ 1.412 | 2024 | S2, PDF p.80, Quadro 3 | |
| Crescimento salarial real (hipótese atuarial) | 1,67% a.a. | 2025 | S2, PDF p.80 | |
| Rem. média dos efetivos do Executivo | R$ 13.086,02 (2023: R$ 11.791,21) | 2024 | S3, PDF p.39, Tab.22 | |
| Rem. média por categoria, Executivo | Prof. Ed. Básica R$ 8.427,90; Carreira Militar R$ 14.086,85; Polícia Civil R$ 21.574,68; Prof. SUS R$ 15.335,32; Prof. Sist. Penitenciário R$ 12.475,25; Área Meio R$ 15.545,07; Prof. Ed. Superior R$ 22.225,51 | 2024 | S3, PDF p.45, Tab.29 | |

Rem. média dos ativos do Prev por faixa etária (S2, PDF pp.110–111, Quadro 23, 2024):

| Faixa | ≤25 | 26–30 | 31–35 | 36–40 | 41–45 | 46–50 | 51–55 | 56–60 | 61–65 | 66–75 | >75 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| R$ | 5.200,01 | 6.285,13 | 8.762,97 | 10.011,30 | 10.030,36 | 9.157,67 | 8.180,22 | 8.660,05 | 9.420,92 | 11.666,38 | 38.964,11 |

Faixa salarial dos efetivos e efetivos comissionados do Executivo (S3, PDF p.60, Tab.37, nov/2024; soma 44.079 **derivado**):

| Faixa (R$) | ≤1 mil | 1–2 mil | 2–3 mil | 3–4 mil | 4–5 mil | 5–6 mil | 6–7 mil | 7–8 mil | 8–9 mil | 9–10 mil | 10–15 mil | >15 mil |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Qtde | 7 | 18 | 701 | 471 | 4.178 | 2.629 | 1.299 | 2.392 | 3.791 | 3.159 | 13.181 | 12.253 |

---

## 3. Idades, tempo e tipos de aposentadoria

| Item | Valor | Ano | Fonte | Observação |
|---|---|---|---|---|
| Idade média dos ativos (F / M / total) | Prev 42 / 40 / 41; Fin 51 / 52 / 51; Mil 38 / 39 / 39 | 2024 | S2, PDF p.110, p.207, p.303 | |
| Idade média de admissão | Prev 34 (F) / 33 (M) / 34; Fin 31; Mil 24 | 2024 | idem | |
| Idade média projetada de aposentadoria (F / M / total) | Prev 60 / 64 / 62; Fin 61 / 65 / 63; Mil 56 | 2024 | idem | Professor: Prev 58, Fin 59 |
| Idade média dos aposentados (F / M / total) | Prev 61 / 65 / 63 (mín 35, máx 85); Fin 70 / 72 / 71 (máx 109) | 2024 | S2, PDF p.112, p.209 | Mil inativos: 53 / 60 / 60 (p.305) |
| Idade média efetiva na aposentadoria, Prev | 61,87 (2023); 61,85 (2024); 61,94 (projeção 2025) | 2024 | S2, PDF p.93 | |
| Idade média na concessão, Executivo | 54 no geral; Carreira Militar 47; Prof. Ed. Básica 54; Prof. SUS 59; Polícia Civil 54 | 2024 | S3, PDF p.31, Tab.15 | Inclui o estoque antigo (Plano Financeiro) |
| Novos servidores, jan–set/2024 | 456, idade média 36,88 | 2024 | S2, PDF p.93 | |
| Tempo médio no ente (proxy, não é tempo de contribuição) | Prev ~7 anos; Fin ~20; Mil ~15 | 2024 | **derivado**: idade média − idade média de admissão | |
| Tempo médio de contribuição | não localizado | — | Procurado em S2 (Avaliação e DRAA) e S3 | Ver Lacunas |

Idade de admissão dos ativos, % (S2, PDF p.110 Quadro 24 e p.208, 2024):

| Faixa | ≤25 | 26–30 | 31–35 | 36–40 | 41–45 | 46–50 | 51–55 | 56–60 | 61–65 | 66–75 |
|---|---|---|---|---|---|---|---|---|---|---|
| Prev | 12,22 | 25,49 | 26,49 | 17,81 | 9,73 | 5,07 | 2,15 | 0,81 | 0,22 | 0,01 |
| Fin | 23,85 | 27,65 | 21,85 | 13,68 | 7,31 | 3,59 | 1,46 | 0,58 | 0,02 | — |

Aposentados por faixa etária (contagens, S2, Prev PDF p.112 Quadro 27, Fin PDF p.209, 2024):

| Faixa | ≤50 | 51–55 | 56–60 | 61–65 | 66–70 | 71–75 | 76–80 | 81–85 | 86–90 | 91–95 | >95 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Prev | 81 | 308 | 939 | 1.119 | 655 | 278 | 89 | 2 | 0 | 0 | 0 |
| Fin | 72 | 299 | 1.592 | 4.359 | 5.491 | 4.756 | 3.146 | 1.744 | 775 | 251 | 71 |

Aposentados civis por tipo (S2, DRAA; **derivado**: soma Prev + Fin por tipo; total 26.027):

| Tipo | Qtde | % |
|---|---|---|
| Especial de professor (tempo de contribuição) | 11.413 | 43,85% |
| Voluntária por tempo de contribuição | 11.100 | 42,65% |
| Invalidez | 1.305 | 5,01% |
| Especial (demais) | 941 | 3,62% |
| Sem tipo informado (TJ, "Aposentados – DEMAIS") | 697 | 2,68% |
| Por idade | 471 | 1,81% |
| Compulsória | 100 | 0,38% |

Aposentados do Executivo (S3, nov/2024):
- Tab.16 (PDF p.32), por modalidade, **derivado** sobre 28.318: voluntária 25.315 (89,40%); invalidez 1.542 (5,45%); compulsória 1.461 (5,16%).
- Tab.16, paridade: com paridade 27.124; sem paridade 1.194.
- Tab.17 (PDF p.33), idade na concessão: 21–30: 92; 31–40: 581; 41–50: 8.800; 51–60: 13.820; 61–70: 4.796; >70: 228. Soma 28.317, um a menos que a Tab.16 (**derivado**).
- Tab.17, sexo: F 18.957 / M 9.361.
- Tab.13 (PDF p.29), aposentados por categoria: Prof. Ed. Básica 14.755; Carreira Militar 4.002; Prof. SUS 2.051; Prof. Desenv. Econ. Social 1.756; PCCS/92 1.270; Polícia Civil 1.234; Prof. Área Meio 591; Grupo TAF 552.

Concessões de aposentadoria por ano, Executivo (S3, PDF p.27, Tab.12):

| Ano | <2014 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Qtde | 16.777 | 1.555 | 1.403 | 1.351 | 1.759 | 1.093 | 1.228 | 918 | 497 | 473 | 670 | 594 |

Rotatividade do Executivo em 2024 (S3, PDF p.62, Tab.38): 703 ingressos, 494 aposentadorias, 258 vacâncias.

---

## 4. Pensionistas

| Item | Valor | Ano | Fonte | Observação |
|---|---|---|---|---|
| Instituidores | Prev 1.381; Fin 4.681; Mil 1.361 | 2024 | S2, PDF p.113, p.210, p.306 | Pensionistas por instituidor: Prev 1,18; Fin 1,02; Mil 1,22 (**derivado**) |
| Idade média (F / M / total) | Prev 58 / 54 / 57 (mín 2, máx 96); Fin 69 / 66 / 68; Mil 57 / 23 / 53 | 2024 | idem | |
| Pensões temporárias / vitalícias, Executivo | 1.353 / 6.279 de 7.632 (17,73% / 82,27%, **derivado**) | 2024 | S3, PDF p.34, Tab.18 | A Tab.19 soma 1.342 / 6.290, divergente da Tab.18 |
| Pensões do Executivo por idade | ≤20: 709 (657 temporárias); 21–30: 37; 31–40: 202; 41–50: 643; 51–60: 1.302; 61–70: 1.841; >70: 2.898 | 2024 | S3, PDF p.35, Tab.19 | |
| Tipo de dependente (cônjuge, filho, outro) | não localizado | — | Procurado em S2 (Avaliação e DRAA), S3, S5, S6 | Proxy na linha abaixo |
| Proxy para "filho": pensionistas ≤18 anos | Prev 12,79%; Fin 3,78%; Mil 14,60% | 2024 | **derivado**: 209/1.634; 181/4.786; 242/1.658 | Até 25 anos: 15,97% / 4,62% / 16,77% |

Pensionistas por faixa etária (contagens, S2, Prev PDF p.113 Quadro 29, Fin PDF p.210, Mil PDF p.306, 2024):

| Faixa | 0–18 | 19–25 | 26–30 | 31–35 | 36–40 | 41–45 | 46–50 | 51–55 | 56–60 | 61–65 | 66–70 | 71–75 | >75 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Prev | 209 | 52 | 4 | 14 | 36 | 66 | 91 | 105 | 159 | 196 | 205 | 184 | 313 |
| Fin | 181 | 40 | 4 | 23 | 45 | 88 | 169 | 251 | 389 | 568 | 666 | 665 | 1.697 |
| Mil | 242 | 36 | 9 | 26 | 38 | 92 | 123 | 190 | 219 | 178 | 156 | 132 | 217 |

---

## 5. Volume operacional

### 5.1 Atendimentos por canal

| Período | Presencial | Telefônico | Digital | Total | Fonte |
|---|---|---|---|---|---|
| 2025 | 16.421 (27,29%) | 15.519 (25,79%) | 28.237 (46,92%) | 60.177 | S4, p.22; S6, p.113; % **derivado** |
| 1T2026 | 4.500 | 5.153 | 6.594 | 16.247 | S5, p.121 |
| 2T2026 | 4.136 | 4.455 | 5.115 | 13.706 | S5, p.121 |
| 3T2026 | 3.758 | 4.675 | 5.065 | 13.498 | S5, p.121 |
| jan–set/2026 | 12.394 (28,52%) | 14.283 (32,87%) | 16.774 (38,60%) | 43.451 | S5, p.121; % **derivado** |

- O canal digital reúne chat, WhatsApp e e-mail. No 3T2026 a divisão foi chat/WhatsApp 82% e e-mail 18% (S5, p.136).
- O 4T2025 teve 14.048 atendimentos (S6, p.113).
- Pico em maio de 2025, atribuído ao bloqueio de pagamento de quem não fez o Censo (S4, p.22).

Atendimento presencial por assunto, 3T2026 (S5, pp.123–124):

| Assunto | % |
|---|---|
| Protocolo geral | 30,57 |
| Consulta de processo | 19,72 |
| Holerite | 13,07 |
| CTC | 12,37 |
| Censo / MT-MS | 4,90 |
| Concessão de aposentadoria | 3,81 |
| Alteração cadastral | 3,67 |
| Isenção de IR | 3,51 |
| Pensão | 2,10 |

Atendimento telefônico por assunto, 3T2026 (S5, pp.129–132):

| Assunto | % |
|---|---|
| Outras dúvidas | 17,40 |
| Telefone mudo | 17,35 |
| Censo / prova de vida | 11,23 (de 221 para 571 ligações no trimestre) |
| Concessão de aposentadoria | 5,76 |
| Retorno | 5,39 |
| Resultado de CTC | 4,98 |
| Concessão de benefícios | 4,50 |
| Formulário de CTC | 4,48 |

Satisfação, 3T2026 (S5):
- Presencial: 624 avaliados (17%), 99% de satisfação, 92% resolvidos.
- Telefônico: 30% de resposta, 88% resolvidos, 91% ótimo ou bom.

### 5.2 Concessões, revisões e outros processos

| Benefício concedido | 2025 | jan–set/2026 |
|---|---|---|
| Aposentadoria voluntária (2026) / voluntária + reserva remunerada a pedido (2025) | 548 (31,62%) | 467 |
| Reserva remunerada a pedido | (incluída acima) | 34 |
| Pensão civil | 546 (31,51%) | 191 |
| Incapacidade permanente | 225 (12,98%) | 81 |
| Pensão militar | 178 (10,27%) | 35 |
| Reserva compulsória | 166 (9,58%) | 92 |
| Reforma por invalidez | 34 (1,96%) | 16 |
| Aposentadoria da pessoa com deficiência | 28 (1,62%) | 10 |
| Compulsória | 8 (0,46%) | 12 |
| **Concessões** | **1.733** | **938** (**derivado**) |
| Revisões | 2.536 | 1.591 |
| **Total de processos** | **4.269** | **2.529** |

Fontes: 2025 em S6, pp.139–141; 2026 em S5, p.149, Tab.98. Percentuais de 2025 **derivados** sobre 1.733.

| Item | Valor | Ano | Fonte | Observação |
|---|---|---|---|---|
| Perícias médicas por trimestre, 3T2023 a 3T2026 | 829, 998, 832, 980, 1.010, 1.405, 1.017, 1.007, 1.090, 784, 1.774, 1.132, 1.004 | 2023–2026 | S5, p.145 | 2025 somou 3.898 (S6, p.136) |
| CTC emitidas | 416 no 3T2026 | 2026 | S5, p.152 | |
| Averbações | 286 no 3T2026 | 2026 | S5, p.153 | |
| Parecer jurídico, tempo médio | 11,97 dias úteis (meta 30) | 2026 | S5, pp.183–184 | Processos dos demais Poderes no prazo: 100% de jun a set/2026 |
| Ouvidoria | 84 manifestações no 3T2026: solicitações 57%, reclamações 33%; tempo médio de 16 dias | 2026 | S5, pp.137–141 | Série anual 2016–2026: 416, 259, 134, 215, 329, 439, 256, 248, 215, 190, 184 (2026 parcial). Tempo médio em 2025: 41,39 dias (p.142) |
| Serviços na Carta de Serviços | 26 | 2026 | S5, pp.156–157 | |
| Requerimentos digitalizados | 8 | 2025 | S4, p.2 | |
| Tempo médio de concessão de benefício | não localizado | — | Procurado em S4, S5, S6 | Só existe o tempo do parecer jurídico |
| Requerimentos protocolados por tipo | não localizado | — | Procurado em S4, S5, S6 | Só existem processos analisados ou concluídos |

### 5.3 Prova de vida, censo e recadastramento

| Item | Valor | Ano | Fonte | Observação |
|---|---|---|---|---|
| Censo Previdenciário 2023/2024 | Realizado de 11/12/2023 a 15/08/2024, com 96,12% de comparecimento | 2024 | S1, PDF pp.17–18 | Recadastramento previsto para 2025 |
| Recadastramento do convênio MT/MS | 376 de 422 (89,10%); 35,95% presencial e 15,14% por visita in loco | 2025 | S4, pp.3 e 13 | |
| Prova de vida digital | Pelo Gov.br | 2025 | S4 | |
| Número de provas de vida da massa toda | não localizado | — | Procurado em S4, S5, S6 | O painel https://infograficos.seplag.mt.gov.br/extensions/Censo/situacao.html não foi aberto |

---

## 6. Órgãos, cargos e municípios

### 6.1 Órgãos com servidores no RPPS (DRAA 2025, S2, PDF pp.343–344)

AGEM/VRC, AGER, DETRAN/MT, FAPEMAT, UNEMAT, FUNAC, MTSAUDE, INDEA, IPEM/MT, INTERMAT, JUCEMAT, LEMAT, SEGES (a folha do Executivo direto), ALMT, TJMT, PGJ, TCE-MT, DPE-MT, MTPREV.

### 6.2 Estrutura do Executivo (S7, LC 612/2019, Anexo I, pp.7–8, texto original)

| Tipo | Nome e sigla |
|---|---|
| Secretarias e órgãos | Casa Civil; Secretaria de Agricultura Familiar (SEAF); de Assistência Social e Cidadania (SETASC); de Ciência, Tecnologia e Inovação (SECITECI); de Cultura, Esporte e Lazer (SECEL); de Desenvolvimento Econômico (SEDEC); de Educação (SEDUC); de Fazenda (SEFAZ); de Infraestrutura e Logística (SINFRA); de Meio Ambiente (SEMA); de Planejamento e Gestão (SEPLAG); de Saúde (SES); de Segurança Pública (SESP); Procuradoria-Geral do Estado (PGE); Controladoria-Geral do Estado (CGE) |
| Órgãos desconcentrados da SESP (art. 26, §4º) | Polícia Militar; Polícia Judiciária Civil; Corpo de Bombeiros Militar; Perícia Oficial e Identificação Técnica |
| Autarquias | MT Saúde, MTPREV, INTERMAT, INDEA/MT, JUCEMAT, IPEM/MT, DETRAN/MT, AGER |
| Fundações | FAPEMAT, UNEMAT, FUNAC |
| Empresas | MT-PAR, METAMAT, MT Gás, Desenvolve MT, CEASA, MTI, EMPAER |

O texto é o original de 2019 e as alterações posteriores não foram conferidas. Exemplo: o MTPrev virou Fundação em dez/2024 (S1).

### 6.3 Cargos mais numerosos

- Nomes de cargo (S3, Tabs.32–34, PDF pp.49–53, 2024):
  - Educação: Professor da Educação Básica; Técnico Administrativo Educacional; Apoio Administrativo Educacional.
  - Militares: Soldado, Cabo, Sargentos e Tenentes (LC 541/2014).
  - Polícia Civil e Perícia: Investigador, Escrivão e Delegado de Polícia; Perito Oficial Criminal.
  - Sistema penitenciário: Policial Penal; Agente do Sistema Penitenciário.
  - Saúde: Profissional Técnico de Nível Superior e de Nível Médio do SUS.
  - Administração: Analista, Técnico e Apoio Administrativo (L 10052).
  - Fazenda: Fiscal e Agente de Tributos Estaduais.
  - Outros: Professor da UNEMAT; Agente do Serviço de Trânsito.
- Para os pesos por grupo, use as tabelas de categoria em 1.7.

### 6.4 Municípios de MT (S8, período 2026; 142 municípios, população total 3.950.330 **derivado**)

| Município | População | Município | População |
|---|---|---|---|
| Cuiabá | 698.917 | Campo Novo do Parecis | 53.393 |
| Várzea Grande | 323.172 | Campo Verde | 51.969 |
| Rondonópolis | 268.202 | Juína | 48.987 |
| Sinop | 231.452 | Confresa | 39.368 |
| Sorriso | 128.727 | Juara | 36.276 |
| Tangará da Serra | 116.637 | Peixoto de Azevedo | 33.907 |
| Lucas do Rio Verde | 99.291 | Sapezal | 33.520 |
| Primavera do Leste | 99.053 | Água Boa | 32.876 |
| Cáceres | 91.908 | Querência | 32.368 |
| Barra do Garças | 75.524 | Colíder | 32.099 |
| Nova Mutum | 65.663 | Poconé | 31.138 |
| Alta Floresta | 63.017 | Guarantã do Norte | 31.092 |
| Pontes e Lacerda | 56.720 | | |

A lista completa, com código IBGE, está no YAML abaixo. O peso por população residente é aproximado: o domicílio do servidor estadual não foi localizado.

---

## 7. Faker pt_BR (S9)

As páginas de documentação https://faker.readthedocs.io/en/master/locales/pt_BR.html e /en/stable/locales/pt_BR.html retornaram 404 em 2026-12-08; o índice mostra "Faker 40.69.0 documentation". A conferência foi feita no código-fonte do repositório oficial.

| Provider pt_BR | Métodos e atributos conferidos no código | Uso no gerador |
|---|---|---|
| `ssn` | `ssn()` (11 dígitos com DV válido), `cpf()` (formato `000.000.000-00`), `cin()` (igual a `cpf()`), `rg()` | Não usar para CPF: o DV sai válido e o contrato `Segurado` recusa; o gerador monta 11 dígitos com DV inválido de propósito |
| `person` | atributos `formats_female` e `formats_male`, `first_names_female` e `first_names_male`, `last_names`, `prefixes_female` (`Srta.`, `Sra.`, `Dra.`) e `prefixes_male` (`Sr.`, `Dr.`) | Nome por sexo. Os métodos de geração (`name`, `first_name_female` etc.) vêm do provider base, que não foi aberto nesta sessão |
| `phone_number` | `cellphone_number()`, `service_phone_number()`; atributos `formats`, `cellphone_formats` e `msisdn_formats` incluem os DDD 65 e 66 de MT (ex.: `+55 65 9####-####`, `66 9####-####`) | Telefone. Para forçar DDD de MT, sortear do padrão `+55 6[56] 9####-####` em vez de usar `cellphone_number()`, que sorteia qualquer DDD |
| `address` | `street_prefix()`, `estado()`, `estado_nome()`, `estado_sigla()`, `bairro()`, `postcode(formatted=True)`, `neighborhood()`, `administrative_unit()` (alias `state`), `state_abbr()`; `estados` contém `("MT", "Mato Grosso")` | Logradouro e bairro. `city()` gera nome fictício: usar a lista do IBGE |
| `company` | `company_id()`, `cnpj()`, `catch_phrase()` | Não necessário para segurados |
| Outros com pasta pt_BR | `automotive`, `bank`, `color`, `currency`, `date_time`, `internet`, `job` | `job` traz profissões genéricas, não cargos do Estado: use 6.3 |

---

## Parâmetros sugeridos para o gerador

Convenções:
- Pesos são contagens da fonte. O gerador normaliza dividindo pela soma.
- "suposição" é escolha de modelagem sem fonte e pode ser trocada.

```yaml
data_base: "2024-09-30"            # fonte: S2 (Avaliação Atuarial 2025 / DRAA 2025)

massa:                              # fonte: S2 PDF p.81, p.181, p.276
  previdenciario: {ativos: 12970, aposentados: 3471, pensionistas: 1634}
  financeiro:     {ativos: 28913, aposentados: 22556, pensionistas: 4786}
  militar:        {ativos: 8398,  inativos: 3985,    pensionistas: 1658}
  # total 88.371 (derivado). Para uma amostra de N segurados, sortear o plano/situação por esses pesos.

regras_plano:                       # fonte: S1/S2 (Lei 11.643/2021)
  financeiro:     {ingresso_ate: "2013-12-31", beneficio_ate: "2017-12-31"}
  previdenciario: {ingresso_desde: "2014-01-01", beneficio_desde: "2018-01-01"}
  # consistência: data_admissao e data_inicio_beneficio devem respeitar o plano sorteado

sexo_prob_feminino:                 # fonte: S2 PDF p.110, p.112, p.113, p.207, p.209, p.210, p.303, p.305, p.306
  previdenciario: {ativos: 0.5722, aposentados: 0.6353, pensionistas: 0.6199}   # derivado: 7422/12970; 2205/3471; 1013/1634
  financeiro:     {ativos: 0.5733, aposentados: 0.7856, pensionistas: 0.7206}   # derivado: 16575/28913; 17720/22556; 3449/4786
  militar:        {ativos: 0.0910, inativos: 0.0542, pensionistas: 0.8872}      # derivado: 764/8398; 216/3985; 1471/1658

idade_ativos:                       # pesos = contagens; fonte: S2 Prev PDF pp.110-111 (Quadro 23), Fin p.208, Mil p.304
  faixas:         ["18-25","26-30","31-35","36-40","41-45","46-50","51-55","56-60","61-65","66-75","76-80"]
  previdenciario: [94, 839, 2476, 3510, 2695, 1660, 898, 475, 219, 103, 1]
  financeiro:     [0, 5, 612, 2652, 5047, 6302, 5771, 4299, 2340, 1849, 36]
  militar:        [71, 707, 2360, 1859, 1500, 1466, 386, 43, 5, 1, 0]
  # limites 18 e 80 nas pontas: suposição (fonte só diz "<=25" e ">75")

idade_admissao_pct:                 # fonte: S2 PDF p.110 (Quadro 24) e p.208
  faixas:         ["18-25","26-30","31-35","36-40","41-45","46-50","51-55","56-60","61-65","66-75"]
  previdenciario: [12.22, 25.49, 26.49, 17.81, 9.73, 5.07, 2.15, 0.81, 0.22, 0.01]
  financeiro:     [23.85, 27.65, 21.85, 13.68, 7.31, 3.59, 1.46, 0.58, 0.02, 0.0]
  militar_media: 24                 # fonte: S2 PDF p.303 (só a média)
  # data_admissao = data_base - (idade - idade_admissao); truncar para respeitar regras_plano

idade_aposentados:                  # pesos = contagens; fonte: S2 Prev PDF p.112 (Quadro 27), Fin p.209
  faixas:         ["35-50","51-55","56-60","61-65","66-70","71-75","76-80","81-85","86-90","91-95","96-109"]
  previdenciario: [81, 308, 939, 1119, 655, 278, 89, 2, 0, 0, 0]
  financeiro:     [72, 299, 1592, 4359, 5491, 4756, 3146, 1744, 775, 251, 71]
  militar_media: {F: 53, M: 60}     # fonte: S2 PDF p.305 (faixas não extraídas)

idade_pensionistas:                 # pesos = contagens; fonte: S2 Prev PDF p.113 (Quadro 29), Fin p.210, Mil p.306
  faixas:         ["0-18","19-25","26-30","31-35","36-40","41-45","46-50","51-55","56-60","61-65","66-70","71-75","76-100"]
  previdenciario: [209, 52, 4, 14, 36, 66, 91, 105, 159, 196, 205, 184, 313]
  financeiro:     [181, 40, 4, 23, 45, 88, 169, 251, 389, 568, 666, 665, 1697]
  militar:        [242, 36, 9, 26, 38, 92, 123, 190, 219, 178, 156, 132, 217]
  # limite 100: suposição (Prev máx 96, S2 p.113)

tipo_dependente:                    # NÃO LOCALIZADO. Regra-proxy (suposição): idade <= 21 -> filho(a); demais -> cônjuge/companheiro(a)
  prob_temporaria_executivo: 0.1773 # derivado: 1353/7632, S3 PDF p.34 Tab.18
  pensionistas_por_instituidor: {previdenciario: 1.18, financeiro: 1.02, militar: 1.22}  # derivado: 1634/1381; 4786/4681; 1658/1361

poder_ativos_civis:                 # derivado de S2 DRAA (PDF pp.351-352, 378-379)
  Executivo: 36945
  TJMT: 3544
  MPMT_PGJ: 464
  TCE-MT: 405
  DPE-MT: 325
  ALMT: 200
poder_aposentados_civis:            # idem
  Executivo: 24424
  TJMT: 1054
  MPMT_PGJ: 119
  TCE-MT: 180
  DPE-MT: 12
  ALMT: 238
  # pensionistas: todos sob MTPREV no DRAA; herdar o Poder do instituidor sorteado (suposição)

orgao_executivo_efetivos:           # fonte: S3 (nov/2024), efetivos por órgão; usar para ativos civis do Executivo
  SEDUC: 17948
  SESP: 4473
  PJC: 3154
  SES: 2898
  UNEMAT: 1353
  SEFAZ: 1060
  INDEA: 879
  DETRAN: 853
  POLITEC: 810
  SEPLAG: 519
  SEMA: 479
  SETASC: 315
  SINFRA: 201
  PGE: 200
  SECITECI: 167
  CASA_CIVIL: 153
  CGE: 143
  MTPREV: 89
  SECEL: 86
  SEDEC: 64
  AGER: 61
  IPEM: 57
  JUCEMAT: 48
  INTERMAT: 43
  NOVA_CHANCE: 38
  SEAF: 37
  MT_SAUDE: 20
  SECOM: 10
  FAPEMAT: 10
  ERMAT: 4
orgao_militar:                      # fonte: S3 (nov/2024); para o plano militar
  PM: 6627
  CBM: 1280

carreira_ativos_civis:              # derivado de S2 DRAA; rem_media = folha/quantidade (derivado)
  demais_servidores:       {peso: 30186, rem_media: 12100.91}
  professor_ed_basica:     {peso: 10577, rem_media: 7583.63}
  magistrado_membro:       {peso: 664,   rem_media: 36924.75}
  professor_ens_superior:  {peso: 456,   rem_media: 23197.82}

remuneracao_ativos:
  media_por_plano: {previdenciario: 9220.94, financeiro: 12750.20, militar: 11663.43}  # fonte: S2 PDF p.81, p.181, p.276
  media_por_sexo:                   # fonte: S2 PDF p.110, p.207
    previdenciario: {F: 8002.63, M: 10850.75}
    financeiro:     {F: 11301.83, M: 14695.96}
  faixa_salarial_executivo:         # fonte: S3 PDF p.60 Tab.37 (efetivos + efetivos comissionados)
    limites: [0, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000, 15000, 40000]
    pesos:   [7, 18, 701, 471, 4178, 2629, 1299, 2392, 3791, 3159, 13181, 12253]
    # uniforme dentro da faixa e teto de 40000: suposição
    # máximo observado no Prev, faixa >75: R$ 38.964,11 (S2 Quadro 23)
  # estratégia sugerida (suposição): sortear faixa pelos pesos e depois reescalar para bater a média do plano/carreira
  base_contribuicao: "≈ remuneração; média Prev R$ 9.044,48 (S2 p.155)"
  aliquota_servidor: 0.14           # fonte: S2 PDF p.80
  aliquota_patronal: 0.28           # fonte: S2 PDF p.80

beneficio:
  aposentadoria_media: {previdenciario: 12361.68, financeiro: 10349.80, militar: 13931.99}  # fonte: S2 PDF p.81, p.181, p.276
  aposentadoria_por_sexo:
    previdenciario: {F: 11255.92, M: 14287.59}   # fonte: S2 PDF p.112
    financeiro:     {F: 9173.67,  M: 14659.34}   # fonte: S2 PDF p.209
  pensao_media: {previdenciario: 7033.27, financeiro: 6966.06, militar: 9496.37}  # fonte: S2 PDF p.81, p.181, p.276
  pensao_por_sexo:
    previdenciario: {F: 7893.03, M: 5630.80}     # fonte: S2 PDF p.113
    financeiro:     {F: 7479.77, M: 5640.87}     # fonte: S2 PDF p.210
  contribuicao_inativo: {isencao_ate_teto: 3908.02, teto_faixa: 10658.24, isencao_acima: 1412.00}  # fonte: S2 PDF p.80
  # dispersão: só médias localizadas; usar lognormal com CV 0,4 em torno da média (suposição)

tipo_aposentadoria_civil:           # derivado de S2 DRAA (Prev + Fin)
  especial_professor: 11413
  voluntaria_tempo_contribuicao: 11100
  invalidez: 1305
  especial_demais: 941
  idade: 471
  compulsoria: 100
  # 697 do TJ sem tipo no DRAA: redistribuir proporcionalmente (suposição) ou omitir
tipo_reserva_reforma_militar:       # proxy pelo fluxo de 2025; fonte: S6 pp.139-141
  reserva_compulsoria: 166
  reforma_invalidez: 34
  # reserva a pedido não separada em 2025; em jan-set/2026 foram 34 (S5 p.149)

idade_media_aposentadoria:          # fonte: S2 PDF p.93 (Prev efetivo) e p.110/p.207/p.303 (projetada)
  previdenciario_efetiva: 61.85
  projetada: {previdenciario: {F: 60, M: 64}, financeiro: {F: 61, M: 65}, militar: 56, professor_prev: 58, professor_fin: 59}

atendimento_canal:                  # fonte: S5 p.121 (jan-set/2026)
  presencial: 12394
  telefone: 14283
  digital: 16774                    # dentro de digital: chat/WhatsApp 0.82, e-mail 0.18 (S5 p.136)
  volume_anual_referencia: 60177    # 2025, S4 p.22 / S6 p.113

assunto_presencial_pct:             # fonte: S5 pp.123-124 (3T2026); restante = "outros" (derivado: 100 - soma = 6.28)
  protocolo_geral: 30.57
  consulta_processo: 19.72
  holerite: 13.07
  ctc: 12.37
  censo_mt_ms: 4.90
  concessao_aposentadoria: 3.81
  alteracao_cadastral: 3.67
  isencao_ir: 3.51
  pensao: 2.10
assunto_telefone_pct:               # fonte: S5 pp.129-132 (3T2026); restante = "outros" (derivado: 100 - soma = 28.91)
  outras_duvidas: 17.40
  telefone_mudo: 17.35
  censo_prova_de_vida: 11.23
  concessao_aposentadoria: 5.76
  retorno: 5.39
  resultado_ctc: 4.98
  concessao_beneficios: 4.50
  formulario_ctc: 4.48

requerimento_tipo:                  # processos concluídos 2025; fonte: S6 pp.139-141 (não são protocolos)
  aposentadoria_voluntaria_ou_reserva_a_pedido: 548
  pensao_civil: 546
  incapacidade_permanente: 225
  pensao_militar: 178
  reserva_compulsoria: 166
  reforma_invalidez: 34
  aposentadoria_pcd: 28
  compulsoria: 8
  revisao: 2536
  # CTC: 416/trimestre (S5 p.152); averbação: 286/trimestre (S5 p.153); perícia: 3898/ano (S6 p.136)

prazos:
  parecer_juridico_dias_uteis: 11.97   # fonte: S5 pp.183-184
  ouvidoria_dias: {media_2025: 41.39, media_3t2026: 16}  # fonte: S5 p.142 e pp.137-141
  concessao_dias: null              # NÃO LOCALIZADO; se precisar, definir como suposição explícita

censo:
  taxa_comparecimento: 0.9612       # fonte: S1 PDF pp.17-18 (Censo 2023/2024)
  # situação sugerida por segurado (suposição): 96,12% "regular", restante "pendente"

telefone:                           # fonte: S9 phone_number/pt_BR (DDD 65 e 66 presentes nos formatos)
  ddd_mt: [65, 66]
  # peso por DDD: não localizado; derivar do município sorteado se necessário

faker:                              # fonte: S9
  locale: pt_BR
  cpf: "11 dígitos sem pontuação, DV inválido de propósito (não usar fake.cpf())"
  rg: "fake.rg()"
  logradouro: "fake.street_prefix() + nome + número (formatos do provider address)"
  bairro: "fake.bairro()"
  cep: "fake.postcode(formatted=True)"   # CEP fictício, não casa com o município
  uf: "MT fixo (estados contém ('MT','Mato Grosso'))"
  cidade: "sortear de geografia.municipios (não usar fake.city())"

geografia:
  # fonte: IBGE, agregado 6579 (Estimativas de população), variável 9324, período 2026; peso = população (derivado: normalizar pela soma = 3950330)
  municipios:
    - {nome: "Cuiabá", ibge: 5103403, pop: 698917}
    - {nome: "Várzea Grande", ibge: 5108402, pop: 323172}
    - {nome: "Rondonópolis", ibge: 5107602, pop: 268202}
    - {nome: "Sinop", ibge: 5107909, pop: 231452}
    - {nome: "Sorriso", ibge: 5107925, pop: 128727}
    - {nome: "Tangará da Serra", ibge: 5107958, pop: 116637}
    - {nome: "Lucas do Rio Verde", ibge: 5105259, pop: 99291}
    - {nome: "Primavera do Leste", ibge: 5107040, pop: 99053}
    - {nome: "Cáceres", ibge: 5102504, pop: 91908}
    - {nome: "Barra do Garças", ibge: 5101803, pop: 75524}
    - {nome: "Nova Mutum", ibge: 5106224, pop: 65663}
    - {nome: "Alta Floresta", ibge: 5100250, pop: 63017}
    - {nome: "Pontes e Lacerda", ibge: 5106752, pop: 56720}
    - {nome: "Campo Novo do Parecis", ibge: 5102637, pop: 53393}
    - {nome: "Campo Verde", ibge: 5102678, pop: 51969}
    - {nome: "Juína", ibge: 5105150, pop: 48987}
    - {nome: "Confresa", ibge: 5103353, pop: 39368}
    - {nome: "Juara", ibge: 5105101, pop: 36276}
    - {nome: "Peixoto de Azevedo", ibge: 5106422, pop: 33907}
    - {nome: "Sapezal", ibge: 5107875, pop: 33520}
    - {nome: "Água Boa", ibge: 5100201, pop: 32876}
    - {nome: "Querência", ibge: 5107065, pop: 32368}
    - {nome: "Colíder", ibge: 5103205, pop: 32099}
    - {nome: "Poconé", ibge: 5106505, pop: 31138}
    - {nome: "Guarantã do Norte", ibge: 5104104, pop: 31092}
    - {nome: "Jaciara", ibge: 5104807, pop: 30044}
    - {nome: "Paranatinga", ibge: 5106307, pop: 29528}
    - {nome: "Barra do Bugres", ibge: 5101704, pop: 29238}
    - {nome: "Canarana", ibge: 5102702, pop: 28985}
    - {nome: "Mirassol d'Oeste", ibge: 5105622, pop: 27763}
    - {nome: "Aripuanã", ibge: 5101407, pop: 27101}
    - {nome: "Nova Xavantina", ibge: 5106257, pop: 26340}
    - {nome: "Colniza", ibge: 5103254, pop: 25963}
    - {nome: "Poxoréu", ibge: 5107008, pop: 25614}
    - {nome: "Diamantino", ibge: 5103502, pop: 22766}
    - {nome: "Matupá", ibge: 5105606, pop: 22497}
    - {nome: "Vila Rica", ibge: 5108600, pop: 19545}
    - {nome: "Chapada dos Guimarães", ibge: 5103007, pop: 19541}
    - {nome: "Pedra Preta", ibge: 5106372, pop: 19168}
    - {nome: "Comodoro", ibge: 5103304, pop: 18477}
    - {nome: "Alto Araguaia", ibge: 5100300, pop: 17888}
    - {nome: "Vila Bela da Santíssima Trindade", ibge: 5105507, pop: 17798}
    - {nome: "Brasnorte", ibge: 5101902, pop: 17793}
    - {nome: "São José dos Quatro Marcos", ibge: 5107107, pop: 17613}
    - {nome: "Santo Antônio de Leverger", ibge: 5107800, pop: 16882}
    - {nome: "Nova Olímpia", ibge: 5106232, pop: 16094}
    - {nome: "Tapurah", ibge: 5108006, pop: 16001}
    - {nome: "Campinápolis", ibge: 5102603, pop: 15902}
    - {nome: "Nobres", ibge: 5105903, pop: 15838}
    - {nome: "São Félix do Araguaia", ibge: 5107859, pop: 14873}
    - {nome: "Rosário Oeste", ibge: 5107701, pop: 14848}
    - {nome: "Araputanga", ibge: 5101258, pop: 14756}
    - {nome: "Nova Bandeirantes", ibge: 5106158, pop: 14519}
    - {nome: "São José do Rio Claro", ibge: 5107305, pop: 14250}
    - {nome: "Alto Garças", ibge: 5100409, pop: 14201}
    - {nome: "Porto Alegre do Norte", ibge: 5106778, pop: 12774}
    - {nome: "Itiquira", ibge: 5104609, pop: 12654}
    - {nome: "Paranaíta", ibge: 5106299, pop: 12167}
    - {nome: "Alto Taquari", ibge: 5100607, pop: 12136}
    - {nome: "Juscimeira", ibge: 5105200, pop: 11728}
    - {nome: "Nova Canaã do Norte", ibge: 5106216, pop: 11697}
    - {nome: "Nossa Senhora do Livramento", ibge: 5106109, pop: 11659}
    - {nome: "Marcelândia", ibge: 5105580, pop: 11298}
    - {nome: "Vera", ibge: 5108501, pop: 10930}
    - {nome: "Arenápolis", ibge: 5101308, pop: 10791}
    - {nome: "Ribeirão Cascalheira", ibge: 5107180, pop: 10650}
    - {nome: "Terra Nova do Norte", ibge: 5108055, pop: 10541}
    - {nome: "Feliz Natal", ibge: 5103700, pop: 10482}
    - {nome: "Campos de Júlio", ibge: 5102686, pop: 10281}
    - {nome: "Carlinda", ibge: 5102793, pop: 10196}
    - {nome: "Porto Esperidião", ibge: 5106828, pop: 10011}
    - {nome: "Guiratinga", ibge: 5104203, pop: 9975}
    - {nome: "Juruena", ibge: 5105176, pop: 9965}
    - {nome: "Nova Ubiratã", ibge: 5106240, pop: 9929}
    - {nome: "Tabaporã", ibge: 5107941, pop: 9882}
    - {nome: "Cotriguaçu", ibge: 5103379, pop: 9665}
    - {nome: "Gaúcha do Norte", ibge: 5103858, pop: 9610}
    - {nome: "Cláudia", ibge: 5103056, pop: 9168}
    - {nome: "Ipiranga do Norte", ibge: 5104526, pop: 8904}
    - {nome: "Apiacás", ibge: 5100805, pop: 8693}
    - {nome: "Nova Monte Verde", ibge: 5108956, pop: 8489}
    - {nome: "Itanhangá", ibge: 5104542, pop: 8463}
    - {nome: "Bom Jesus do Araguaia", ibge: 5101852, pop: 8091}
    - {nome: "Dom Aquino", ibge: 5103601, pop: 7865}
    - {nome: "Santa Terezinha", ibge: 5107776, pop: 7754}
    - {nome: "Pontal do Araguaia", ibge: 5106653, pop: 7580}
    - {nome: "Jauru", ibge: 5105002, pop: 7522}
    - {nome: "Jangada", ibge: 5104906, pop: 7380}
    - {nome: "Alto Paraguai", ibge: 5100508, pop: 7335}
    - {nome: "Castanheira", ibge: 5102850, pop: 7325}
    - {nome: "Novo São Joaquim", ibge: 5106281, pop: 7317}
    - {nome: "Nova Lacerda", ibge: 5106182, pop: 7178}
    - {nome: "Barão de Melgaço", ibge: 5101605, pop: 7071}
    - {nome: "Cocalinho", ibge: 5103106, pop: 6560}
    - {nome: "Denise", ibge: 5103452, pop: 6536}
    - {nome: "São José do Xingu", ibge: 5107354, pop: 6299}
    - {nome: "Novo Mundo", ibge: 5106265, pop: 6292}
    - {nome: "Boa Esperança do Norte", ibge: 5101837, pop: 5983}
    - {nome: "Alto Boa Vista", ibge: 5100359, pop: 5966}
    - {nome: "General Carneiro", ibge: 5103908, pop: 5913}
    - {nome: "Santa Carmem", ibge: 5107248, pop: 5912}
    - {nome: "Nortelândia", ibge: 5106000, pop: 5845}
    - {nome: "Porto dos Gaúchos", ibge: 5106802, pop: 5720}
    - {nome: "Nova Maringá", ibge: 5108907, pop: 5636}
    - {nome: "Itaúba", ibge: 5104559, pop: 5241}
    - {nome: "Curvelândia", ibge: 5103437, pop: 4972}
    - {nome: "Acorizal", ibge: 5100102, pop: 4907}
    - {nome: "Nova Nazaré", ibge: 5106174, pop: 4681}
    - {nome: "Lambari D'Oeste", ibge: 5105234, pop: 4602}
    - {nome: "Nova Santa Helena", ibge: 5106190, pop: 4572}
    - {nome: "Nova Guarita", ibge: 5108808, pop: 4513}
    - {nome: "Canabrava do Norte", ibge: 5102694, pop: 4422}
    - {nome: "Rio Branco", ibge: 5107206, pop: 4391}
    - {nome: "Santo Antônio do Leste", ibge: 5107792, pop: 4275}
    - {nome: "São Pedro da Cipa", ibge: 5107404, pop: 4253}
    - {nome: "Torixoréu", ibge: 5108204, pop: 4245}
    - {nome: "Araguaiana", ibge: 5101001, pop: 4059}
    - {nome: "Conquista D'Oeste", ibge: 5103361, pop: 3941}
    - {nome: "União do Sul", ibge: 5108303, pop: 3910}
    - {nome: "Nova Marilândia", ibge: 5108857, pop: 3784}
    - {nome: "Nova Brasilândia", ibge: 5106208, pop: 3730}
    - {nome: "Salto do Céu", ibge: 5107750, pop: 3636}
    - {nome: "Santa Rita do Trivelato", ibge: 5107768, pop: 3609}
    - {nome: "Rondolândia", ibge: 5107578, pop: 3508}
    - {nome: "Planalto da Serra", ibge: 5106455, pop: 3369}
    - {nome: "Novo Horizonte do Norte", ibge: 5106273, pop: 3227}
    - {nome: "Porto Estrela", ibge: 5106851, pop: 3102}
    - {nome: "Vale de São Domingos", ibge: 5108352, pop: 3043}
    - {nome: "Figueirópolis D'Oeste", ibge: 5103809, pop: 3000}
    - {nome: "Santa Cruz do Xingu", ibge: 5107743, pop: 2974}
    - {nome: "Tesouro", ibge: 5108105, pop: 2893}
    - {nome: "Glória D'Oeste", ibge: 5103957, pop: 2858}
    - {nome: "Ribeirãozinho", ibge: 5107198, pop: 2768}
    - {nome: "São José do Povo", ibge: 5107297, pop: 2653}
    - {nome: "Luciara", ibge: 5105309, pop: 2642}
    - {nome: "Santo Afonso", ibge: 5107263, pop: 2372}
    - {nome: "Indiavaí", ibge: 5104500, pop: 2150}
    - {nome: "Ponte Branca", ibge: 5106703, pop: 2119}
    - {nome: "Novo Santo Antônio", ibge: 5106315, pop: 2041}
    - {nome: "Serra Nova Dourada", ibge: 5107883, pop: 1981}
    - {nome: "Reserva do Cabaçal", ibge: 5107156, pop: 1978}
    - {nome: "Araguainha", ibge: 5101209, pop: 989}
```

---

## Lacunas

| Item pedido | Situação | Onde procurei |
|---|---|---|
| Pensionistas por tipo de dependente (cônjuge, filho, outro) | não localizado; só há o proxy por idade e temporária/vitalícia | S2 (Avaliações e DRAA), S3, S4, S5, S6 |
| Tempo médio de contribuição | não localizado; o DRAA indica completude de 0–25% para o tempo no RGPS | S2, S3 |
| Tempo médio de concessão de benefício | não localizado; só o tempo do parecer jurídico (11,97 dias úteis) | S4, S5, S6 |
| Requerimentos protocolados por tipo | não localizado; só processos concluídos (concessões e revisões) | S4, S5, S6 |
| Número de provas de vida na massa toda | não localizado; só a taxa do Censo (96,12%) e o convênio MT/MS | S1, S4, S5, S6; o painel SEPLAG do Censo não foi aberto |
| Cargo e carreira fora do Executivo (TJ, MP, TCE, DPE, ALMT) | não localizado além de "magistrados/membros" e "demais" | S2 (DRAA) |
| Faixa salarial dos outros Poderes e dos aposentados | não localizado; só médias e a faixa dos efetivos do Executivo | S2, S3 |
| Aposentados do TJ "DEMAIS" (697) por tipo | não localizado | S2 (DRAA) |
| Faixas etárias dos inativos militares | não extraídas, só a média por sexo | S2, PDF p.305 |
| Boletim de Indicadores de Pessoal 2025 (SEPLAG) | não localizado; usado o de 2024 via Wayback | site da SEPLAG |
| Portal da Transparência MT e CADPREV | não consultados diretamente; o DRAA veio pelo processo do TCE | — |
| Município de residência de servidores e aposentados | não localizado; peso por população é aproximação | — |
| Documentação Faker em readthedocs | 404 em master e stable; conferido no código-fonte | S9 |

Erros e divergências nas fontes, para não propagar:
- DRAA com ALMT e TJ trocados de Poder (S2, PDF pp.343–344).
- A tabela do Plano Financeiro na PDF p.255 repete a do Previdenciário (S2).
- A p.334 traz 1.361 pensionistas militares, contra 1.658 na p.276 (S2).
- Nota de data-base 30/09/2023 em S1, p.14, contra 30/09/2024 em S2.
- Tab.18 e Tab.19 de S3 divergem em temporárias e vitalícias (1.353/6.279 contra 1.342/6.290).

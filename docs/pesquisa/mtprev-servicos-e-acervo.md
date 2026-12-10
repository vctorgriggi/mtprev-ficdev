# MTPrev: serviços e acervo candidato para o RAG

Pesquisa feita na web em 2026-12-08. Todas as páginas e arquivos abaixo foram abertos nesta data (data de acesso: 2026-12-08). Cada fato traz a URL de onde foi lido. Quando uma informação não foi encontrada, aparece como "não localizado", com os lugares onde procurei. A vigência só é indicada quando a própria página ou o próprio documento a declara.

Fontes principais:

- Site oficial: https://www.mtprev.mt.gov.br/
- Carta de Serviços no Portal de Serviços do Governo de MT: https://portal.mt.gov.br/orgao/mato-grosso-previdencia. É uma aplicação JavaScript. Os dados vieram da API pública do próprio portal: `POST https://portal.mt.gov.br/v1/search/department`, `GET https://portal.mt.gov.br/v1/catalog/{slug}/load` e `GET https://portal.mt.gov.br/v1/catalog/{slug}/pdf`.
- Base de legislação da SEFAZ-MT, no endereço app1.sefaz.mt.gov.br. Ela bloqueia acesso automatizado por curl, mas abriu no navegador.
- Assembleia Legislativa de MT (AL-MT), em al.mt.gov.br.
- Extratos do Diário Oficial (DOE/IOMAT) hospedados no site do MTPrev.

---

## Institucional

### Criação, natureza jurídica e marcos legais

- **Origem histórica.** O regime previdenciário dos servidores de MT começou em 23/10/1961, com a criação do IPEMAT. Em 2003, a LC 126 unificou o sistema do Poder Executivo, sob a SAD/SUPREV. Em 2006, a LC 254 criou o FUNPREV/MT. Em 2014, a LC 560 criou o MTPrev. Em 2024, a LC 810, de 23/12/2024, transformou o MTPrev em fundação pública. Fonte: https://www.mtprev.mt.gov.br/historia
- **Lei de criação: LC estadual nº 560, de 31/12/2014.** O texto consolidado na SEFAZ diz o seguinte:
  - Publicação no DOE de 31/12/2014, republicada no Suplemento do mesmo dia.
  - Alterada pelas LC 613/2019, 700/2021, 729/2022, 781/2023 e 810/2024, e "consolidada até a LC 810/2024".
  - Fonte: https://app1.sefaz.mt.gov.br/Sistema/legislacao/LeiComplEstadual.nsf/250a3b130089c1cc042572ed0051d0a1/aa654d1a6fe0e3fa84257dc400428b0b?OpenDocument
  - A ficha da AL-MT lista as mesmas versões, com estas datas de início de vigência: redação original em 01/01/2015, LC 613/2019 em 28/01/2019, LC 700/2021 em 10/08/2021, LC 729/2022 em 01/04/2022, LC 781/2023 em 27/12/2023 e LC 810/2024 em 23/12/2024. Fonte: https://www.al.mt.gov.br/norma-juridica/urn:lex:br;mato.grosso:estadual:lei.complementar:2014-12-31;560
- **Natureza jurídica atual.** O art. 1º da LC 560/2014, na redação dada pela LC 810/2024, diz: "Fica transformada em fundação pública de direito público a Mato Grosso Previdência - MTPREV, entidade gestora única do Regime Próprio de Previdência Social do Estado de Mato Grosso, dotada de autonomia administrativa, financeira e patrimonial, com sede e foro na Cidade de Cuiabá e com prazo de duração indeterminado". Na redação original, o MTPrev era uma "autarquia de natureza especial". Fonte: o mesmo link da SEFAZ acima.
- **LC 810/2024.** A ficha da AL-MT mostra "Redação Original – Vigente a partir de 23/12/2024". Fonte: https://www.al.mt.gov.br/norma-juridica/urn:lex:br;mato.grosso:estadual:lei.complementar:2024-12-23;810. O texto integral em PDF da AL-MT não foi obtido; veja as Lacunas.
- **Nome e CNPJ usados no site.** O site usa o nome "Fundação Mato Grosso Previdência", com CNPJ 22.594.192/0001-44. Fonte: https://www.mtprev.mt.gov.br/
- **Descrição na Carta de Serviços.** "O Mato Grosso Previdência (MTPrev) é uma fundação que administra a previdência, aposentadorias e pensões por morte, dos servidores públicos do Governo do Estado de Mato Grosso." Fonte: https://portal.mt.gov.br/orgao/mato-grosso-previdencia
- **Missão, visão e valores** estão cadastrados no Portal de Serviços. O campo `department` da API traz:
  - Missão: "Gerir o Regime Próprio de Previdência Social do Estado de Mato Grosso, oferecendo serviços previdenciários aos segurados e seus dependentes com legalidade, eficiência, transparência e excelência no atendimento…".
  - Visão: "Ser referência nacional na gestão previdenciária até 2030…".
  - Fonte: https://portal.mt.gov.br/v1/catalog/solicitar-beneficio-de-pensao-por-morte/load

### A quem atende (Poderes, órgãos, militares)

- **Quem o RPPS/MT abrange.** O § 2º do art. 1º da LC 560/2014 diz que o RPPS/MT abrange:
  - "I - o pessoal civil do Poder Executivo, do Poder Judiciário, do Poder Legislativo, do Tribunal de Contas, do Ministério Público Estadual, do Ministério Público de Contas e da Defensoria Pública, ativo, aposentado e seus pensionistas";
  - "II - o pessoal militar, ativo e inativo, e seus pensionistas".
  - Fonte: link da SEFAZ da LC 560 acima.
- **Competência de gestão (art. 2º, I, com redação da LC 729/2022).** Cabe ao MTPrev gerir o RPPS dos servidores estabilizados, dos titulares de cargo efetivo, dos Conselheiros e Auditores Substitutos do TCE, dos Magistrados, dos membros do MPE, do MP de Contas e da Defensoria. A redação original incluía "os militares"; a atual não inclui.
- **Militares (art. 2º, § 9º, incluído pela LC 729/2022).** "Compete ao MTPREV a gestão do Sistema de Proteção Social dos Militares até que seja editada a lei estadual específica…". Fonte: SEFAZ, LC 560.
- **Concessão de benefícios no Executivo (art. 2º, §§ 1º e 2º).**
  - A aposentadoria é concedida por ato conjunto do Diretor-Presidente do MTPrev e do Governador.
  - A pensão por morte é concedida por ato do Diretor-Presidente.
  - Fonte: SEFAZ, LC 560.
- **Pagamento (art. 2º, § 6º, com redação da LC 729/2022).** O pagamento das aposentadorias e pensões "será executado de forma descentralizada pelos Poderes e Órgãos Constitucionais Autônomos, sob gestão do MTPREV". Fonte: SEFAZ, LC 560.
- **Quem não é segurado (art. 1º, § 4º).** Não são segurados do RPPS/MT os ocupantes exclusivamente de cargo em comissão, de cargo temporário, de emprego público ou de mandato eletivo. Fonte: SEFAZ, LC 560.
- **Decreto nº 2.231/2026, art. 1º.** Diz que ao MTPrev compete "a gestão única do Regime Próprio de Previdência Social do Estado de Mato Grosso, para os servidores civis e militares, ativos e inativos abrangendo todos os Poderes e Órgãos Constitucionais Autônomos". Fonte: https://www.mtprev.mt.gov.br/documents/5342163/15173126/Decreto+n%C2%BA+2231+de+26-08-26+-+Estrutura+Organizacional+do+MTPREV.pdf/f42f3542-a32f-3d58-d22c-2494a8466ba6?t=1788194420901
- **Censo 2027.** É obrigatório para segurados e beneficiários "dos Poderes Executivo, Legislativo e Judiciário, do Ministério Público, do Tribunal de Contas e da Defensoria Pública", inclusive militares do SPSM. Fonte: https://www.mtprev.mt.gov.br/censo-previdenci%C3%A1rio-2027
- **Serviços restritos ao Poder Executivo.** Vários serviços da Carta se limitam ao Executivo, por exemplo a atualização cadastral, a isenção de IR, a aposentadoria PcD e a aposentadoria por incapacidade. Veja cada serviço abaixo.

### Estrutura

- **Decreto nº 2.231, de 26/08/2026.**
  - Publicado no DOE nº 29.304, de 27/08/2026.
  - "Entra em vigor em 1º de setembro de 2026" e "Revoga-se o Decreto nº 1.977, de 30 de março de 2026" (arts. 14 e 15).
  - Unidades do art. 3º:
    - Decisão colegiada: Conselho de Previdência, Conselho Fiscal, Diretoria Executiva e Comitê de Investimento.
    - Direção superior: Gabinete do Diretor-Presidente e as Diretorias de Benefícios Previdenciários, de Investimentos, de Administração Sistêmica e Jurídica.
    - Apoio: UNISECI, Ouvidoria Setorial, NGER, Unidades de Conformidade, de Compliance, de Normas, de Comunicação e de Educação Previdenciária, e Comissão de Ética.
    - Administração sistêmica: inclui a Gerência de Protocolo e Arquivo.
    - Execução programática:
      - Superintendência de Concessão de Benefícios, com as Coordenadorias de Concessão, de Vida Funcional, de Atendimento Previdenciário, de Perícia Médica Previdenciária e de CTC e Compensação Previdenciária.
      - Superintendência de Manutenção de Benefícios, com as Coordenadorias de Cadastro, de Aposentados e Pensionistas, de Cálculos e de Folha de Pagamento.
      - Superintendência de Equilíbrio Financeiro e Atuarial.
      - Coordenadorias de Análise Jurídica e de Contencioso.
  - Fonte: PDF do Decreto 2.231 citado acima.
- **Regimento Interno: Decreto nº 2.328, de 25/11/2026.**
  - Publicado no DOE nº 29.364.
  - "Aprova o Regimento Interno da Fundação Mato Grosso Previdência - MTPrev". Art. 2º: vigor na publicação. Art. 3º: "Revoga-se o Decreto n° 1.685, de 26 de setembro de 2025".
  - Fonte: https://www.mtprev.mt.gov.br/documents/5342163/15173126/Decreto+n%C2%BA+2328+de+25+de+novembro+de+2026.pdf/a22d8e79-40f0-8ded-b273-1b851610823c?t=1795704440412, via a página https://www.mtprev.mt.gov.br/regimento-interno

### Unidades e canais de atendimento

| Canal | Dado | Fonte |
|---|---|---|
| Endereço (sede única localizada) | Av. Dr. Hélio Ribeiro, 487, Edifício Concorde - Térreo, Residencial Paiaguás, CEP 78048-250, Cuiabá-MT | https://www.mtprev.mt.gov.br/endereco |
| Central telefônica e WhatsApp | (65) 3363-5300 (wa.me/+556533635300) | https://www.mtprev.mt.gov.br/telefones1 |
| E-mail de atendimento | atendimento@mtprev.mt.gov.br; imprensa: comunicacao@mtprev.mt.gov.br | https://www.mtprev.mt.gov.br/telefones1 |
| E-mail de protocolo | gpa@mtprev.mt.gov.br (Gerência de Protocolo e Arquivo) | https://portal.mt.gov.br/v1/catalog/solicitar-aposentadoria-por-incapacidade-permanente/load |
| Horário (rodapé do site) | Segunda a sexta. Telefônico e digital: 08h às 17h. Presencial: 08h às 16h | https://www.mtprev.mt.gov.br/ |
| Agendamento presencial | Links do Portal de Serviços e do Simplifica MT para cada serviço. "Outras solicitações": agendar pelo telefone ou WhatsApp (65) 3363-5300 | https://www.mtprev.mt.gov.br/agendamento-de-atendimento |
| Ouvidoria Setorial | Telefone e WhatsApp (65) 99693-6704; ouvidoria@mtprev.mt.gov.br; das 08h às 12h e das 14h às 16h30. Canal estadual: https://ouvidoria.cge.mt.gov.br | https://www.mtprev.mt.gov.br/ouvidoria2 |
| Portal do Segurado (sistema SISPREV) | https://servicos.mtprev.mt.gov.br/portal/login, com login pelo MT Login (respondeu HTTP 200 em 2026-12-08) | https://www.mtprev.mt.gov.br/w/mtprev-lan%C3%A7a-novo-sistema-e-facilita-o-acesso-aos-servi%C3%A7os-previdenci%C3%A1rios |
| Portal do Servidor (SEPLAG) | https://servicos.seplag.mt.gov.br/portalservidor/ (holerite, agendamento de aposentadoria e averbação até 30/11/2026) | https://www.mtprev.mt.gov.br/-/5939690-portal-do-servidor |
| Aplicativo | Não há aplicativo próprio do MTPrev localizado. Os serviços são oferecidos pelo app estadual "MT Cidadão" (https://www.mtcidadao.mt.gov.br/) | https://www.mtprev.mt.gov.br/-/5939728-atualizacao-cadastral-voluntaria |
| Redes sociais | Facebook /mtprev; Instagram @matogrossoprevidencia; canal no YouTube | https://www.mtprev.mt.gov.br/ |

### Sistemas usados pelo segurado

- **SISPREV Web e Portal do Segurado (desde 01/12/2026).**
  - A notícia de 01/12/2026 informa que o MTPrev "iniciou… a operação do SISPREV, seu novo sistema de gestão previdenciária, disponibilizando o Portal do Segurado".
  - Já estão disponíveis no portal: benefícios tributários (isenção de IR e redução de contribuição), comunicação de óbito, atualização cadastral, avaliação da deficiência e CTC.
  - Passaram do Portal do Servidor para o Portal do Segurado: vida funcional para aposentadoria voluntária e para reserva a pedido, aposentadoria por agentes nocivos, aposentadoria PcD, aposentadoria por incapacidade permanente e averbação.
  - Ficaram temporariamente indisponíveis pela internet: pensão por morte e revisão de aposentadoria e de pensão. A notícia prevê esses três no portal em cerca de 15 dias; até lá, o pedido vai por e-mail para gpa@mtprev.mt.gov.br ou é feito presencialmente.
  - A conclusão da migração está prevista para o 1º trimestre de 2027.
  - Fonte: notícia "MTPrev lança novo sistema…", link na tabela acima.
- **Portaria nº 1068/2026/MTPrev.** "Institui o Sistema Previdenciário - SISPREV Web no âmbito da Fundação Mato Grosso Previdência", com data de 01/12/2026. Fonte: https://www.mtprev.mt.gov.br/legislacao
- **Sistema anterior.**
  - Consulta de processos abertos até 30/11/2026: https://segurado.mtprev.mt.gov.br/agendamento/servlet/br.com.agendamentoprev.consultarrequerimento
  - Simuladores e-TurmalinaPrev: https://e-turmalinaprev.gestao.mt.gov.br/
  - Fonte: https://www.mtprev.mt.gov.br/consultadeprocessos
- **Outros sistemas citados.**
  - Sistema do Censo Previdenciário (SEPLAG): https://servicos.seplag.mt.gov.br/censo
  - Login unificado: MT Login ou gov.br.
  - Validação facial da prova de vida: aplicativo gov.br.
  - Fonte: https://www.mtprev.mt.gov.br/recadastramento-2026

---

## Serviços

Legenda: **Carta** é a ficha do serviço no Portal de Serviços de MT, nas URLs `https://portal.mt.gov.br/app/catalog/trabalho-emprego-e-previdencia/{slug}` (página) e `https://portal.mt.gov.br/v1/catalog/{slug}/pdf` (PDF da ficha). A Carta lista 34 serviços do MTPrev (https://portal.mt.gov.br/orgao/mato-grosso-previdencia).

Aviso sobre transição: desde 01/12/2026, vários pedidos passaram do Portal do Servidor para o Portal do Segurado (veja Sistemas). Algumas páginas do site do MTPrev ainda descrevem o fluxo antigo. Quando houver divergência, ela aparece indicada.

### MTP01 Aposentadoria

- **Páginas oficiais.**
  - https://www.mtprev.mt.gov.br/aposentadoria-voluntaria
  - https://www.mtprev.mt.gov.br/servicos?c=5939158&e=7638108 (índice das modalidades)
  - Carta "Solicitar Aposentadoria / Reserva / Reforma" (slug `solicitar-aposentadoria-reserva-reforma`, atualizada em 2025-12-01)
- **Modalidades no site.** Voluntária, PcD, por incapacidade permanente, compulsória e especial por exposição a agentes nocivos (https://www.mtprev.mt.gov.br/servicos?c=5939158&e=7638108).
- **Quem pode pedir (Carta).** "Servidores públicos estaduais, civis ou militares. Nomeados efetivos ou declarados estáveis."
- **Documentos (Carta).**
  - Requerimento, assinado digitalmente pelo interessado.
  - Fotocópia dos documentos pessoais: RG, CPF, comprovante de endereço e certidão de casamento, se for o caso.
  - Declaração de não acúmulo ilegal de cargo.
  - Na aposentadoria voluntária, o órgão de origem junta a Vida Funcional e a Declaração Negativa de Férias e Licença-Prêmio (https://www.mtprev.mt.gov.br/aposentadoria-voluntaria).
- **Como pedir.**
  - Na Carta e no site: Portal do Servidor > "Previdência/Previdenciário" > "Sistema MT Prev" > "Agendamento Aposentadoria".
  - A concessão pode ser presencial ou remota. O passo a passo da remota está em https://www.mtprev.mt.gov.br/documents/5342163/17115959/Manual+Passo+a+Passo+-+Aposentadoria+Remota+MT+Prev.pdf/d4b690ff-dbe7-3c31-8c60-a71f45af9958
  - Desde 01/12/2026, a notícia do SISPREV indica que "Solicitar Vida Funcional para Aposentadoria (Voluntária)" passou para o Portal do Segurado.
- **Prazo (Carta).** "120 dias corridos". Prioridade para quem vai atingir 75 anos.
- **Canal.** Online (Portal do Servidor ou Portal do Segurado), telefone e WhatsApp (65) 3363-5300.
- **Modalidades específicas.**
  - PcD: Carta `solicitar-aposentadoria-especial-de-pessoa-com-deficiencia-pcd`.
    - Quem pode: servidores efetivos civis ativos do Executivo.
    - Prazo: "No máximo 3 (três) meses".
    - Base: IN MTPrev nº 04/2022.
  - Agentes nocivos: Carta `solicitar-aposentadoria-especial-por-exposicao-a-agentes-nocivos`. Prazo: "No máximo 3 (três) meses".
  - Incapacidade permanente: Carta `solicitar-aposentadoria-por-incapacidade-permanente`, atualizada em 2026-12-02.
    - Prazo: "Aproximadamente de 30 a 90 dias".
    - Canais: e-mail gpa@mtprev.mt.gov.br, Correios ou presencial.
    - Exige perícia médica em clínica credenciada.
    - Formulários: Requerimento de perícia e Termo LGPD.
  - Compulsória (75 anos): é aberta de ofício pelo MTPrev (https://www.mtprev.mt.gov.br/aposentadoria-compulsoria).
- **Formulários.**
  - Declaração de não acúmulo: https://www.mtprev.mt.gov.br/documents/5342163/7815495/15+03+2023+-+DECLARA%C3%87%C3%83O+DE+N%C3%83O+ACUMULO.pdf/e5341e2f-a502-a3f6-ebd0-1b33a97dc45b?t=1786028621952
  - Declaração de ciência sobre possível redução de proventos: https://www.mtprev.mt.gov.br/documents/5342163/7841000/DECLARA%C3%87%C3%83O+DE+CI%C3%8ANCIA+QUANTO+A+POSS%C3%8DVEL+REDU%C3%87%C3%83O+DE+PROVENTOS.pdf/5857218e-c008-b7f4-133f-a77cd65f94b2?t=1786028621952 (lista em https://www.mtprev.mt.gov.br/requerimentos-de-protocolo)
- **Regras.** Cartilha "Regras de Aposentadoria e Pensão por Morte – Atualização: fevereiro/2026" (MTPREV-DOC-15).
- **Situação.** Completo.

### MTP02 Simulação previdenciária

- **Página oficial.** https://www.mtprev.mt.gov.br/simuladores-de-aposentadoria
  - "Simulador do Poder Executivo": https://e-turmalinaprev.gestao.mt.gov.br/eturmalinaprev/servlet/hwtsimulaabono
  - "Simulador dos Demais Poderes": https://segurado.mtprev.mt.gov.br/agendamento/servlet/br.com.agendamentoprev.loginusuariosdiversos
  - Os dois links responderam HTTP 200 em 2026-12-08.
- **Como pedir.** Online, pelo simulador. O FAQ da Carta diz: "A simulação pode ser feita no simulador online do MTPrev". Fonte: FAQ no Portal de Serviços, item 69e0e940dab33c506ba8cb22, em https://portal.mt.gov.br/orgao/mato-grosso-previdencia?aba=perguntas-frequentes
- **Documentos, formulário e prazo.** Não localizados. Não há ficha de serviço "simulação" na Carta.
- **Quem pode pedir.** Não localizado de forma explícita. A página separa os simuladores por Poder.
- **Situação.** Parcial.

### MTP03 Pensão por morte

- **Páginas oficiais.**
  - Carta `solicitar-beneficio-de-pensao-por-morte`, atualizada em 2025-10-07.
  - https://www.mtprev.mt.gov.br/-/5939591-regras-de-pensao-por-morte
- **Quem pode pedir (Carta).** "Dependentes de servidor(a) efetivo(a) do Estado de Mato Grosso falecido(a)".
- **Documentos.**
  - A Carta usa checklists por tipo de requerente: cônjuge, companheiro(a), ex-cônjuge, filho(a) menor ou maior, filho(a) inválido(a), pai ou mãe, irmão(ã).
  - Exemplo, checklist do cônjuge: https://www.mtprev.mt.gov.br/documents/5342163/18975255/CHECKLIST+PENS%C3%83O+-+Benefici%C3%A1rio+-+C%C3%B4njuge.pdf/31a8a50f-ffd1-59e1-c69b-ed37f47accdb?t=1678906800755
  - O site traz uma tabela por tipo de dependente: requerimento; documentos do falecido (certidão de óbito, RG e CPF); RG, CPF e endereço do requerente; certidão de casamento com averbação; sentença de união estável; declaração de não emancipação; declaração de não acumulação; laudo pericial, se inválido.
  - O site também diz: "Fotocópia de comprovante de conta bancária… no Banco do Brasil".
- **Formulários.**
  - Requerimento Auxílio Pensão Por Morte: https://www.mtprev.mt.gov.br/documents/5342163/7815495/Requerimento+Pens%C3%A3o+Por+Morte.pdf/7acf3a8a-ec0d-942a-b69c-0bd29af8b33c
  - Declaração de Acúmulo/Não Acúmulo.
  - Declarações de Não Emancipação (menor de 15 anos; 16 e 17 anos; maior de 18 anos).
  - Declaração de Ciência de Reserva de Cotas.
  - Todos os links estão na Carta.
- **Como pedir (Carta).**
  - Online: https://segurado.mtprev.mt.gov.br/agendamento/servlet/br.com.agendamentoprev.requerimentopensao (12 passos, com upload de documentos).
  - App MT Cidadão.
  - E-mail gpa@mtprev.mt.gov.br.
  - Presencial com agendamento.
  - A notícia do SISPREV (01/12/2026) diz que a pensão está "temporariamente indisponível" no Portal do Segurado. Até a liberação, o pedido vai por e-mail para gpa@mtprev.mt.gov.br ou é feito presencialmente.
- **Prazo (Carta).** "Até 30 dias corridos".
- **Dúvidas.** Gerência de Aposentados e Pensionistas: (65) 3363-5384; novapensao@mtprev.mt.gov.br (https://www.mtprev.mt.gov.br/servicos?c=5939159&e=5939846).
- **Base legal citada.** LC 721/2022, Decreto 1.201/2021 e IN MTPrev nº 01/2021.
- **Situação.** Completo.

### MTP04 Averbação de tempo de contribuição

- **Página oficial.** https://www.mtprev.mt.gov.br/-/5939380-averbacao-de-tempo-de-contribuicao. Não há ficha de averbação na Carta.
- **Quem pode pedir.** "Servidores efetivos".
- **Documentos.**
  - "Certidão de Tempo de Contribuição original".
  - A destinação deve ser ao MTPrev ou ao Estado de MT.
  - A CTC deve trazer as remunerações desde 07/1994 e a função de magistério, se houver.
  - Contratos com o Estado posteriores a 16/12/1998 devem constar da CTC do INSS.
- **Formulários.**
  - Requerimento de averbação: https://www.mtprev.mt.gov.br/documents/5342163/7815495/Requerimento+Averba%C3%A7%C3%A3o+de+Tempo+de+Contribui%C3%A7%C3%A3o.pdf/ab795bcc-d380-49c5-a4b8-3ea9dde111ca
  - Termo de ciência LGPD: https://www.mtprev.mt.gov.br/documents/d/mt-prev/termo-de-ciencia-e-consentimento-de-uso-de-dados-pessoais-2
- **Canal e procedimento.**
  - A página indica o Portal do Servidor, com passo a passo em PDF atualizado em 10/2023.
  - Desde 01/12/2026, a notícia do SISPREV informa que a "Averbação do Tempo de Contribuição" passou para o Portal do Segurado.
  - Ao final, sai publicada no DOE a Portaria de Averbação.
  - Dúvidas: gvf@mtprev.mt.gov.br e WhatsApp (65) 99952-9157 ou (65) 3363-5300.
- **Regra informada na página.** Há carência de 5 anos para averbar tempo da iniciativa privada (art. 130, IV, LC 04/90).
- **Prazo.** Não localizado.
- **Situação.** Parcial: falta o prazo.
- **No acervo.** A página do serviço é o DOC-48 (acesso 2026-12-10), recortada no texto do serviço.

### MTP05 Certidão de Tempo de Contribuição (CTC)

- **Páginas oficiais.**
  - Carta `solicitar-certidao-de-tempo-de-contribuicao-ex-servidor-civil`, atualizada em 2026-12-04.
  - Carta `solicitar-certidao-de-tempo-de-contribuicao-para-aposentados`, atualizada em 2026-12-04.
  - Carta `solicitar-2a-via-de-certidao-de-tempo-de-contribuicao-ctc`, atualizada em 2026-12-01.
  - Site: https://www.mtprev.mt.gov.br/servicos?c=5939160&e=5939328
- **Quem pode pedir (Carta, ex-servidor).**
  - Ex-servidores contribuintes.
  - Cartorários até 2014.
  - Servidores exclusivamente comissionados.
  - Servidores municipais que recolheram ao IPEMAT.
  - Aposentados, apenas para período não utilizado.
- **Documentos.**
  - Documento com foto e CPF.
  - PIS/PASEP/NIT.
  - Carteira de Trabalho.
  - Comprovante de residência de até 90 dias.
  - Comprovantes do período trabalhado.
  - Requerimento próprio e Termo LGPD, no atendimento presencial.
  - Documentos do representante, se houver.
  - O site acrescenta o título de eleitor. Na 2ª via: devolução da CTC original ou boletim de ocorrência e declaração de não utilização.
- **Formulário.** Requerimento CTC "atualizado ano 2026": https://www.mtprev.mt.gov.br/documents/d/mt-prev/requerimento-certidao-de-tempo-de-contribuicao-atualizado-ano-2026-. O formulário precisa indicar o período, a finalidade e outros vínculos; sem esses dados a emissão fica inviável, conforme o site.
- **Como pedir.** Portal do Segurado (Novo Pedido > Outros Serviços), app MT Cidadão ou presencial.
- **Prazos (Carta).**
  - Ex-servidor: "Até 30 dias corridos".
  - Aposentados: "60 dias corridos".
  - 2ª via: "De 15 (quinze) a 30 (trinta) dias".
- **Entrega.** Por e-mail ou retirada presencial. Setor de CTC: gpa.ctcdigitais@mtprev.mt.gov.br (site).
- **Autenticidade.** Confirmação online da CTC: http://e-turmalinaprev.gestao.mt.gov.br/eturmalinaprev/servlet/hwmconfctc (link do menu do site).
- **Situação.** Completo.

### MTP06 Prova de vida / recadastramento

- **Norma.** Portaria nº 476/2026/MTPREV, de 22/07/2026, republicada no DOE de 24/07/2026.
  - Quem faz: aposentados e pensionistas do RPPS/MT; militares da reserva e reformados e pensionistas do SPSM/MT; representantes legais.
  - Modalidades (art. 4º): reconhecimento facial pelo app gov.br; visita técnica (Portaria 326/2023); consulta ao SIRC; presencial na sede; outros meios.
  - Quem não cumprir fica em "pendência cadastral", e o pagamento pode ser suspenso cautelarmente (arts. 7º e 8º).
  - A Portaria "não substitui" o Censo nem o Recadastramento MT/MS/União (art. 10).
  - Fonte: https://www.mtprev.mt.gov.br/documents/5342163/80623717/Portaria+n%C2%BA+476+2026+MTPREV+%28Disciplina+a+Prova+de+Vida%29.pdf/2b91a239-0140-2e7a-8b98-3f624e788b5c?t=1786028621952
- **Recadastramento MT-MS-União 2026.** Página: https://www.mtprev.mt.gov.br/recadastramento-2026. Carta `realizar-recadastramento-mt-ms`.
  - Período: "ENCERRADO: de 3 de agosto de 2026 a 11 de setembro de 2026".
  - Quem faz: aposentados e pensionistas do Convênio 2006CV003.
  - São 7 etapas; a 7ª é a prova de vida por validação facial no gov.br.
  - Regularização: serviço online, app MT Cidadão ou presencial com agendamento.
  - Documentos: RG, CNH, CIN ou documento profissional; comprovante ou declaração de residência; requerimento padrão no presencial.
  - Prazo de execução (Carta): "No máximo 30 minutos".
  - Norma: Portaria 473/2026/MTPREV.
- **Calendário de prova de vida.** Não localizado. A Portaria 476/2026 remete prazos a "ato normativo específico".
- **Situação.** Parcial: falta o calendário e o prazo da prova de vida permanente.

### MTP07 Censo previdenciário

- **Páginas oficiais.**
  - https://www.mtprev.mt.gov.br/censo-previdenci%C3%A1rio-2027 (atualizada em 28/10/2026)
  - Carta `realizar-censo-previdenciario`, atualizada em 2026-05-12
  - Histórico: https://www.mtprev.mt.gov.br/servicos?c=55426403&e=5939827
- **Quando.** "Em 2027, no mês de aniversário do titular do benefício previdenciário". No índice de serviços aparece como "EM BREVE".
- **Obrigatoriedade.** "Sim. A participação no Censo Previdenciário é obrigatória."
- **Quem faz.** Servidores ativos, aposentados, pensionistas, militares (ativos, reserva e reformados) e pensionistas do SPSM, de todos os Poderes e órgãos autônomos.
- **Como (Carta).**
  - Online em https://servicos.seplag.mt.gov.br/censo, com login MT Cidadão ou Nota MT.
  - Etapas: termo LGPD, dados pessoais, documentos, endereço, dependentes e vínculos.
  - Ao final, emite comprovante.
  - Quem estiver internado, acamado, em asilo ou preso pede visita técnica no "Formulário de Solicitação de Atendimento".
  - Presencial só com agendamento pelo (65) 3363-5300.
- **Documentos (Carta).** Foto 3x4 (opcional); documento pessoal e comprovante de endereço, somente se houver alteração; laudo médico ou declaração da instituição, para visita técnica.
- **Formulário.** Declaração de Residência: https://www.mtprev.mt.gov.br/documents/5342163/7841000/Declara%C3%A7%C3%A3o+de+Resid%C3%AAncia.pdf/d9769138-719a-51ff-5127-ec78f2e7fabd?t=1786028621952
- **Prazo de execução (Carta).** "No máximo 30 minutos".
- **Consequência (FAQ da Carta).** Sem o censo, o pagamento "poderá ser suspenso até a regularização", com lista publicada antes no DOE.
- **Normas.**
  - Resolução 66/2023 do Conselho de Previdência, alterada pela Resolução 108/2025.
  - Decreto 468/2023.
  - IN 04/2023/MTPREV, que tratou do censo 2023/2024.
- **Situação.** Completo. As datas exatas de 2027 não foram publicadas.

### MTP08 Revisão de benefício

- **Página oficial.** https://www.mtprev.mt.gov.br/servicos?c=5939159&e=5939656 ("Revisão de Benefícios de Aposentadoria e Pensão"). Não há ficha específica na Carta.
- **Quem pode pedir.** "Aposentados; Pensionistas; Advogado com procuração do aposentado ou pensionista".
- **Documentos.** Requerimento detalhado e assinado; cópia de RG, CPF e título de eleitor; comprovante de residência.
- **Formulários.**
  - Requerimento Padrão: https://www.mtprev.mt.gov.br/documents/5342163/7815495/REQUERIMENTO+PADR%C3%83O.pdf/52b36726-f36b-de5c-852f-ce4b47e04cd5?t=1786028621952
  - Requerimento de Revisão de Aposentadoria por Incapacidade ou Reforma: https://www.mtprev.mt.gov.br/documents/5342163/7815495/18-11+Requerimento+per%C3%ADcia+atualizado.pdf/7958ec3e-0007-92e5-ed4d-ada244788598?t=1668803423107
- **Canal.**
  - A página indica Portal do Servidor, presencial ou Correios.
  - A notícia do SISPREV (01/12/2026) diz que a revisão está temporariamente indisponível online; o pedido vai por e-mail para gpa@mtprev.mt.gov.br ou é feito presencialmente.
- **Prazo.** Não localizado.
- **Serviço correlato: Reconsideração.** Carta `solicitar-reconsideracao`, atualizada em 2026-12-04, para contestar ato assinado pelo Governador com o Diretor-Presidente.
  - O pedido deve ser feito em até 15 dias úteis.
  - A decisão sai em até 90 dias.
  - Cabe um pedido único, que precisa trazer fato novo.
- **Manuais internos.** Manual de Revisão do Benefício de Aposentadoria e Manual de Revisão da Pensão, ambos "Atualizado em 09/2025" (MTPREV-DOC-30 e 31).
- **Situação.** Parcial: falta o prazo.

### MTP09 Documentação previdenciária

Não existe um serviço com esse nome. O site e a Carta oferecem as declarações e certidões abaixo.

| Documento | Quem pede | Como e prazo | Fonte |
|---|---|---|---|
| Declaração de Dependentes Previdenciários | Dependentes de aposentado ou pensionista falecido, representantes e procuradores | Portal do Segurado, e-mail ou presencial; "Até 05 (cinco) dias úteis" | Carta `solicitar-declaracao-de-dependentes-previdenciarios` (2026-12-02) |
| Declaração de Tempo de Contribuição Intra-Regime (DTCI) | Servidores efetivos | Portal do Segurado ou presencial; "De 15 a 30 dias" | Carta `solicitar-declaracao-de-tempo-de-contribuicao-intra-regime-(dtci)` |
| Declaração de Tempo de Contribuição para o INSS | Efetivos com contratos após a EC 20/1998; comissionados, celetistas e temporários | App MT Cidadão, online ou presencial; "60 dias corridos" | Carta `solicitar-declaracao-de-tempo-de-contribuicao-para-o-inss` |
| Certidão de Vínculo Previdenciário (ex.: isenção de IPTU) | "Qualquer interessado" | Emissão online pela SEPLAG (https://servicos.seplag.mt.gov.br/portalservidor/publico/certidoes); "No máximo 30 minutos" | Carta `emitir-certidao-de-vinculo-previdenciario` |
| Declaração de Não Utilização de Tempo | Ativos, aposentados e pensionistas | Órgão de origem, presencial ou Correios; requerimento padrão | https://www.mtprev.mt.gov.br/-/5939766-declaracao-de-nao-utilizacao-de-tempo |
| Certidão de Tempo de Serviço Militar (e 2ª via e revisão) | Quem serviu na PMMT | Portal do Segurado; 15 a 30 dias | Carta `solicitar-certidao-de-tempo-de-servico-militar` |
| Cópia de processo | Interessado ou representante | E-mail ou presencial; "5 dias úteis" para processos arquivados | Carta `solicitar-copia-de-processo-protocolado-no-mtprev` |
| Juntada de documentos | Interessado ou representante | E-mail ou presencial; requerimento de juntada | Carta `solicitar-juntada-de-documentos-em-processo-protocolado-no-mtprev` |

Formulários gerais: veja a página "Requerimentos de Protocolo" (https://www.mtprev.mt.gov.br/requerimentos-de-protocolo). Ela também traz orientações: autenticação de cópias e certidão de óbito autenticada em cartório.

**Situação.** Completo para os itens listados.

### MTP10 Andamento de solicitação (consulta de processo)

- **Página oficial.** https://www.mtprev.mt.gov.br/consultadeprocessos. O site também aponta para https://www.mtprev.mt.gov.br/157. O canal depende da data de abertura do processo:
  - Aberto a partir de 01/12/2026: Portal do Segurado, em "Meus Processos" (https://servicos.mtprev.mt.gov.br/portal/login).
  - Aberto até 30/11/2026: https://segurado.mtprev.mt.gov.br/agendamento/servlet/br.com.agendamentoprev.consultarrequerimento
  - Físico, aberto antes de 02/2022: https://www.protocolo.sad.mt.gov.br/consulta/cp.php. Não respondeu em 2026-12-08.
- **Como (FAQ da Carta, item 69e11d0caa0f87202a898cdb).** "Informe o número do protocolo ou o CPF e verifique o andamento no campo 'Histórico'."
- **Canais auxiliares.** A Ouvidoria remete "informações sobre andamento de processos" ao WhatsApp (65) 3363-5300 (https://www.mtprev.mt.gov.br/ouvidoria2).
- **Documentos, formulário e prazo.** Não se aplicam ou não foram localizados.
- **Quem pode consultar.** Não localizado de forma explícita.
- **Situação.** Parcial.

### Outros serviços oferecidos

| Serviço | Dados principais | Fonte |
|---|---|---|
| Contracheque (holerite) | "Holerite (Portal do Servidor)"; ficha financeira pelo 0800 647 3633 (Disque Servidor) | https://www.mtprev.mt.gov.br/telefones1 |
| Informe de rendimentos (Cédula C) | Emitido pela SEPLAG no Portal do Servidor (https://servicos.seplag.mt.gov.br/portalservidor/publico/cedulac); dúvidas: cedulac@seplag.mt.gov.br | https://www.mtprev.mt.gov.br/telefones1 ; https://www.mtprev.mt.gov.br/pt/-/16594118-seplag-disponibiliza-cedula-c-para-declaracao-de-irpf |
| Isenção de IR por doença grave | Para aposentados, reformados e pensionistas do Executivo portadores de doença grave. Documentos: requerimento de perícia, documento com foto, comprovante de residência, laudos com CID e biópsia em caso de câncer. Prazo: "No máximo 2 (dois) meses". Pedido no Portal do Segurado ("Solicitação de Benefícios Tributários") ou no MT Cidadão | Carta `solicitar-isencao-de-imposto-de-renda` (2026-07-24) |
| Redução da contribuição previdenciária | Doença grave e incapacitante; perícia biopsicossocial presencial; até 2 meses. Corre no mesmo processo da isenção de IR | Carta `solicitar-reducao-da-contribuicao-previdenciaria`; FAQ 69ea6714beaf0a703af17176 |
| Retroativos de benefícios tributários | Portal do Segurado | Carta `solicitar-pagamento-de-retroativos-de-beneficios-tributarios-(...)` |
| Inclusão e exclusão de dependentes para dedução de IRRF | Aposentados e pensionistas; "Aproximadamente de 45 a 60 dias" | Carta `solicitar-inclusao-de-dependentes-de-aposentados-e-pensionistas-para-fins-de-deducao-no-irrf` |
| "Auxílio" | O único item com esse nome é o "Requerimento Auxílio Pensão Por Morte", que é o próprio pedido de pensão. Não foi localizado outro auxílio, como auxílio-funeral | https://www.mtprev.mt.gov.br/requerimentos-de-protocolo |
| Comunicação de óbito de aposentado ou pensionista | "Qualquer pessoa"; online, MT Cidadão ou presencial; "No máximo 15 minutos" | Carta `comunicar-obito-de-aposentado-ou-pensionista` |
| Atualização cadastral voluntária | Aposentados e pensionistas do Executivo e militares inativos; online, MT Cidadão ou presencial com agendamento; até 30 minutos | Carta `solicitar-atualizacao-cadastral-de-aposentado-ou-pensionista` |
| Atualização de dados bancários | E-mail, Correios ou presencial; cerca de 30 dias | Carta `solicitar-atualizacao-de-dados-bancarios-de-aposentado-ou-pensionista` |
| Levantamento e quitação de valores após falecimento | Herdeiros; levantamento em 15 a 30 dias; quitação em 30 a 90 dias (exige inventário e alvará) | Cartas `solicitar-levantamento-de-valores-...` e `solicitar-quitacao-de-valores-...` |
| Reversão de aposentadoria por incapacidade; reversão de cota de pensão | Formulário de reversão: https://www.mtprev.mt.gov.br/documents/d/mt-prev/requerimento-de-reversao-sem-anexo-docx | Carta; https://www.mtprev.mt.gov.br/requerimentos-de-protocolo |
| Avaliação e comprovação da deficiência | Portal do Segurado | Carta `solicitar-avaliacao-e-comprovacao-da-deficiencia` |
| Perícia médica de ingresso de novos servidores | Presencial | Carta `realizar-pericia-medica-de-ingresso-de-novos-servidores` |
| Consignados | Serviço da SEPLAG (https://portaldoconsignado.mt.gov.br/index_servidor.php) | https://www.mtprev.mt.gov.br/-/5939690-portal-do-servidor |
| Calendário de pagamento | Imagem "Calendário de pagamento de Salários – Poder Executivo 2026" (SEFAZ/Governo de MT) | https://www.mtprev.mt.gov.br/calendario-de-pagamento |

---

## Acervo candidato

Todos os itens foram baixados ou abertos em 2026-12-08. A coluna "Formato" registra o que a URL entregou: o código HTTP, o content-type e, para PDFs, o número de páginas e se o texto pôde ser extraído. Quando a vigência diz "não indicada", a página ou o documento não declara se a norma está vigente, revogada ou alterada.

Os PDFs da Carta (DOC-02 a DOC-07) são gerados na hora pelo portal; os metadados mostram que foram criados no momento do download. Por isso a "versão" deles é a data `updated_at` da ficha.

| Identificador | Título oficial | Órgão | Tipo | Formato (verificado) | URL direta | Data de publicação | Data de acesso | Versão | Vigência | Serviços | Finalidade na aplicação |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MTPREV-DOC-01 | Carta de Serviços – MATO GROSSO PREVIDÊNCIA (34 serviços) | MTPrev / Portal de Serviços MT (MTI) | Carta de Serviços | Página HTML (SPA, precisa de JS); dados em JSON pela API `v1/search/department` e `v1/catalog/{slug}/load` (HTTP 200, application/json) | https://portal.mt.gov.br/orgao/mato-grosso-previdencia | Fichas com datas próprias (2025-10-07 a 2026-12-04) | 2026-12-08 | `updated_at` de cada ficha | não indicada | MTP01–MTP10 | Base principal de "como pedir, documentos, prazo, canal, quem pode" |
| MTPREV-DOC-02 | Solicitar Aposentadoria / Reserva / Reforma (ficha PDF) | MTPrev | Carta de Serviços (ficha) | PDF (HTTP 200, application/pdf), com texto | https://portal.mt.gov.br/v1/catalog/solicitar-aposentadoria-reserva-reforma/pdf | não indicada | 2026-12-08 | ficha atualizada em 2025-12-01 | não indicada | MTP01 | Requisitos, prazo de 120 dias, passo a passo |
| MTPREV-DOC-03 | Solicitar Benefício de Pensão por Morte (ficha PDF) | MTPrev | Carta de Serviços (ficha) | PDF, 4 p., com texto | https://portal.mt.gov.br/v1/catalog/solicitar-beneficio-de-pensao-por-morte/pdf | não indicada | 2026-12-08 | ficha atualizada em 2025-10-07 | não indicada | MTP03 | Checklists, canais, prazo de 30 dias |
| MTPREV-DOC-04 | Solicitar Certidão de Tempo de Contribuição Ex-servidor Civil (ficha PDF) | MTPrev | Carta de Serviços (ficha) | PDF, com texto | https://portal.mt.gov.br/v1/catalog/solicitar-certidao-de-tempo-de-contribuicao-ex-servidor-civil/pdf | não indicada | 2026-12-08 | ficha atualizada em 2026-12-04 | não indicada | MTP05 | Quem pode pedir CTC, documentos, prazo |
| MTPREV-DOC-05 | Solicitar Isenção de Imposto de Renda (ficha PDF) | MTPrev | Carta de Serviços (ficha) | PDF, com texto | https://portal.mt.gov.br/v1/catalog/solicitar-isencao-de-imposto-de-renda/pdf | não indicada | 2026-12-08 | ficha atualizada em 2026-07-24 | não indicada | MTP09 (IR) | Isenção de IR por doença grave |
| MTPREV-DOC-06 | Realizar Censo Previdenciário (ficha PDF) | MTPrev | Carta de Serviços (ficha) | PDF, com texto | https://portal.mt.gov.br/v1/catalog/realizar-censo-previdenciario/pdf | não indicada | 2026-12-08 | ficha atualizada em 2026-05-12 | não indicada | MTP07, MTP06 | Como fazer o censo, visita técnica |
| MTPREV-DOC-07 | Solicitar Reconsideração (ficha PDF) | MTPrev | Carta de Serviços (ficha) | PDF, com texto | https://portal.mt.gov.br/v1/catalog/solicitar-reconsideracao/pdf | não indicada | 2026-12-08 | ficha atualizada em 2026-12-04 | não indicada | MTP08 | Prazo de 15 dias úteis, decisão em 90 dias, requisitos |
| MTPREV-DOC-08 | Perguntas Frequentes – MATO GROSSO PREVIDÊNCIA (85 perguntas) | MTPrev / Portal de Serviços MT | FAQ | Página HTML (SPA); JSON via `POST https://portal.mt.gov.br/v1/faq` (HTTP 200), filtrado por `uo.sigla = MTPREV` | https://portal.mt.gov.br/orgao/mato-grosso-previdencia?aba=perguntas-frequentes | 2026-04-17 a 2026-05-12 (`dataDaUltimaAlteracao`) | 2026-12-08 | status "Ativo" | não indicada | MTP01, MTP02, MTP03, MTP05, MTP07, MTP09, MTP10 | Respostas curtas para o chatbot |
| MTPREV-DOC-09 | Lei Complementar nº 560, de 31 de dezembro de 2014 (consolidada) | Governo de MT / ALMT (base SEFAZ-MT) | Lei complementar | HTML (abre no navegador; curl recebe página de bloqueio anti-robô) | https://app1.sefaz.mt.gov.br/Sistema/legislacao/LeiComplEstadual.nsf/250a3b130089c1cc042572ed0051d0a1/aa654d1a6fe0e3fa84257dc400428b0b?OpenDocument | DOE 31/12/2014 | 2026-12-08 | "Consolidada até a LC 810/2024" | Alterada (LC 613/2019, 700/2021, 729/2022, 781/2023, 810/2024) | MTP01–MTP10 | Natureza jurídica, competências, quem atende |
| MTPREV-DOC-10 | Lei Complementar nº 810, de 23 de dezembro de 2024 | ALMT | Lei complementar | Página HTML de ficha (HTTP 200); texto integral não extraído (o PDF da AL-MT exige verificação "Verificando Acesso") | https://www.al.mt.gov.br/norma-juridica/urn:lex:br;mato.grosso:estadual:lei.complementar:2024-12-23;810 | 23/12/2024 | 2026-12-08 | Redação original | "Vigente a partir de 23/12/2024" (ficha AL-MT) | Institucional | Transformação em fundação pública |
| MTPREV-DOC-11 | Emenda Constitucional nº 92, de 2020 (Constituição de MT) | ALMT (base SEFAZ-MT) | Emenda constitucional estadual | HTML (navegador) | https://app1.sefaz.mt.gov.br/sistema/legislacao/EmendaConstEstadual.nsf/9733a1d3f5bb1ab384256710004d4754/290239b4219784ea042585cb00643dab?OpenDocument | DOE 21/08/2020 | 2026-12-08 | não indicada | não indicada | MTP01, MTP03 | Regras constitucionais do RPPS/MT (arts. 140-A a 140-F) |
| MTPREV-DOC-12 | Lei Complementar nº 721, de 01 de abril de 2022 | ALMT (base SEFAZ-MT) | Lei complementar | HTML (navegador) | https://app1.sefaz.mt.gov.br/sistema/legislacao/LeiComplEstadual.nsf/9733a1d3f5bb1ab384256710004d4754/b157eb000786349a0425881a004c2c0f?OpenDocument | DOE Extra 01/04/2022 | 2026-12-08 | não indicada | não indicada | MTP03 | Cálculo da pensão por morte (cotas) |
| MTPREV-DOC-13 | Decreto nº 1.201, de 17 de dezembro de 2021 | Governo de MT (base SEFAZ-MT) | Decreto | HTML (navegador) | https://app1.sefaz.mt.gov.br/Sistema/legislacao/legislacaotribut.nsf/07fa81bed2760c6b84256710004d3940/b0cb884ff849f3e2042587ae0063cf50?OpenDocument | DOE Extra 17/12/2021 | 2026-12-08 | "Consolidado até o Dec. 1.559/2025" | Alterado (Decretos 1.599/2022 e 1559/2025) | MTP01, MTP03 | Regulamento da concessão de benefícios do RPPS/MT |
| MTPREV-DOC-14 | Lei Complementar nº 202, de 28 de dezembro de 2004 | ALMT (base SEFAZ-MT) | Lei complementar | HTML (navegador) | https://app1.sefaz.mt.gov.br/sistema/legislacao/leicomplestadual.nsf/9733a1d3f5bb1ab384256710004d4754/d37211fb327bce6804256f82006388b2?OpenDocument | 28/12/2004 | 2026-12-08 | "Consolidada até a LC 712/2021" | Alterada (LC 254/06, 268/07, 479/12, 524/14, 654/20, 700/2021, 712/2021) | Redução de contribuição | Alíquotas e contribuição previdenciária |
| MTPREV-DOC-15 | Regras de Aposentadoria e Pensão por Morte – Nova Previdência de Mato Grosso (Cartilha) | MTPrev | Cartilha | PDF, 38 p., com texto (HTTP 200) | https://www.mtprev.mt.gov.br/documents/d/mt-prev/cartilha-mtprev-regras-de-aposentadoria-e-pensao-por-morte-versao-12-02-2026-pdf | 10/02/2026 (página "Cartilhas") | 2026-12-08 | "ATUALIZAÇÃO: FEVEREIRO/2026" | não indicada | MTP01, MTP02, MTP03 | Regras de transição e cálculo, base para explicar elegibilidade |
| MTPREV-DOC-16 | Decreto nº 2.231, de 26 de agosto de 2026 – Estrutura Organizacional da Fundação MTPrev | Governo de MT | Decreto | PDF (extrato do DOE nº 29.304), 3 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/15173126/Decreto+n%C2%BA+2231+de+26-08-26+-+Estrutura+Organizacional+do+MTPREV.pdf/f42f3542-a32f-3d58-d22c-2494a8466ba6?t=1788194420901 | DOE 27/08/2026 | 2026-12-08 | não indicada | Em vigor desde 01/09/2026 (art. 14); revoga o Decreto 1.977/2026 | Institucional | Unidades e setores para encaminhamento |
| MTPREV-DOC-17 | Decreto nº 2.328, de 25 de novembro de 2026 – Aprova o Regimento Interno da Fundação MTPrev | Governo de MT | Decreto / Regimento | PDF (extrato do DOE nº 29.364), 16 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/15173126/Decreto+n%C2%BA+2328+de+25+de+novembro+de+2026.pdf/a22d8e79-40f0-8ded-b273-1b851610823c?t=1795704440412 | DOE 25/11/2026 | 2026-12-08 | não indicada | Vigor na publicação; revoga o Decreto 1.685/2025 | Institucional | Competências de cada unidade |
| MTPREV-DOC-18 | Novo Agendamento – Dúvidas Frequentes (aposentadoria) | MTPrev | FAQ | PDF, 4 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/15220724/Perguntas+Frequentes/3c181ec2-e2b8-ae39-7a19-417110e1dbab | metadado 2020-08-24 | 2026-12-08 | não indicada | não indicada (descreve o fluxo pelo Portal do Servidor) | MTP01 | FAQ sobre agendamento de aposentadoria |
| MTPREV-DOC-19 | Manual Passo a Passo – Aposentadoria Remota MT Prev | MTPrev | Manual | PDF, 22 p., pouco texto (muitas imagens) | https://www.mtprev.mt.gov.br/documents/5342163/17115959/Manual+Passo+a+Passo+-+Aposentadoria+Remota+MT+Prev.pdf/d4b690ff-dbe7-3c31-8c60-a71f45af9958 | não indicada | 2026-12-08 | não indicada | não indicada | MTP01 | Documentos e passos da concessão remota |
| MTPREV-DOC-20 | Passo a Passo – Averbação de Tempo de Contribuição On-line | MTPrev | Manual | PDF, 20 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/16397391/Atualizado+10.2023+-+Passo+a+Passo+-+Averba%C3%A7%C3%A3o+Tempo+de+Contribui%C3%A7%C3%A3o.pdf/7c561333-71ce-16f9-a2ec-f71154d330d3?t=1697483098195 | não indicada | 2026-12-08 | "Atualizado 10.2023" (no nome do arquivo) | não indicada (descreve o Portal do Servidor) | MTP04 | Passo a passo da averbação |
| MTPREV-DOC-21 | Instrução Normativa MTPREV nº 04, de 18 de agosto de 2022 (aposentadoria PcD) | MTPrev | Instrução normativa | PDF (extrato do DOE de 18/08/2022), 2 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/7819374/INSTRU%C3%87%C3%83O+NORMATIVA+MTPREV+No+04%2C+18+DE+AGOSTO+DE+2022/dd909f1d-1e9a-be2d-ed44-dce639439c41 | DOE 18/08/2022 | 2026-12-08 | não indicada | não indicada | MTP01 | Documentos exigidos para aposentadoria PcD (art. 3º) |
| MTPREV-DOC-22 | Instrução Normativa MTPREV nº 01, de 01 de julho de 2021 (pensão por morte) | MTPrev | Instrução normativa | PDF (extrato do DOE nº 28.033), 1 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/18975255/IN+01+2021+-+Pens%C3%A3o.pdf/0fe92e94-09c2-0535-e88f-d3246d282396?t=1645627275328 | DOE 02/07/2021 | 2026-12-08 | não indicada | Altera a IN 01/2017 (o próprio texto diz isso); vigência atual não indicada | MTP03 | Instrução documental do processo de pensão |
| MTPREV-DOC-23 | Nota Técnica nº 02/2023/CPMP/MTPREV – Doenças especificadas em Lei | MTPrev (Coordenadoria de Perícia Médica) | Nota técnica | PDF, 1 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/67393108/Nota+T%C3%A9cnica+02_2023+-+Nota+T%C3%A9cnica+Doen%C3%A7as+especificadas+em+Lei.pdf/938266b6-d803-154b-4967-c9d66f036cae?t=1724430028355 | 28/03/2023 | 2026-12-08 | não indicada | não indicada | Isenção de IR e redução de contribuição | Critérios de doença grave |
| MTPREV-DOC-24 | Nota Técnica 01/2022 – Solicitação de benefícios fiscais incidentes sobre proventos… | MTPrev (Diretoria de Previdência) | Nota técnica | PDF, 2 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/67393108/Nota+T%C3%A9cnica+01_2022+-+Solicita%C3%A7%C3%A3o+de+benef%C3%ADcios+fiscais+incidentes+sobre+proventos%2C+reserva+remunerada%2C+reforma+e+pens%C3%A3o+por+morte.pdf/61edee81-bc38-9d56-7e31-415838f2e86e | 17/01/2022 | 2026-12-08 | não indicada | não indicada | Isenção de IR e redução de contribuição | Laudo médico e revisão da concessão de benefício fiscal |
| MTPREV-DOC-25 | Portaria nº 476/2026/MTPREV – Prova de Vida | MTPrev | Portaria | PDF (extrato do DOE), 3 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/80623717/Portaria+n%C2%BA+476+2026+MTPREV+%28Disciplina+a+Prova+de+Vida%29.pdf/2b91a239-0140-2e7a-8b98-3f624e788b5c?t=1786028621952 | 22/07/2026; republicada no DOE de 24/07/2026 | 2026-12-08 | Republicação | "Entra em vigor na data de sua publicação" (art. 12) | MTP06 | Modalidades e consequências da prova de vida |
| MTPREV-DOC-26 | Portaria nº 473/2026/MTPREV – Recadastramento Anual obrigatório, com prova de vida, Convênio 2006CV003 MT/MS/União | MTPrev | Portaria | PDF (DOE), 5 p., com texto (inclui anexo com dados nominais) | https://www.mtprev.mt.gov.br/documents/5342163/80623717/Portaria+n%C2%BA+473+2026+MTPREV+%28Recacadastramento+2026+Convenio+MT+MS+UNIAO%29+%281%29.pdf/4a56a96f-c222-b30a-5cc6-ad12234bd60c?t=1786028621952 | 22/07/2026 (DOE 23/07/2026) | 2026-12-08 | não indicada | Vigor na publicação (art. 13); o período 2026 está "ENCERRADO" segundo a página | MTP06 | Regras do recadastramento MT/MS/União. Antes de indexar, remover o anexo com dados pessoais |
| MTPREV-DOC-27 | Resolução nº 66/2023 do Conselho de Previdência do RPPS-MT – Política Estadual de Recenseamento Previdenciário | Conselho de Previdência RPPS-MT | Resolução | PDF (DOE nº 28.642), 3 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/56367212/Resolu%C3%A7%C3%A3o+N%C2%BA+66_2023+%28Pol%C3%ADtica+de+Recenseamento%29.pdf/53adae93-f747-245b-324c-fedce679d462?t=1709214364284 | 14/12/2023 (DOE 15/12/2023) | 2026-12-08 | não indicada | Alterada pela Resolução 108/2025 (https://www.mtprev.mt.gov.br/documents/d/mt-prev/17-resolucao-n-108_2025-altera-resolucao-n-66_2023, DOE 23/09/2025) | MTP06, MTP07 | Política de censo e recadastramento |
| MTPREV-DOC-28 | Instrução Normativa nº 04/2023/MTPREV – Censo Previdenciário | MTPrev | Instrução normativa | PDF (DOE nº 28.637), 5 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/56367212/INSTRU%C3%87%C3%83O+NORMATIVA+N%C2%BA+04_2023_MTPREV.pdf/ef9e5712-4b2b-9930-20de-52b56f78b8fd?t=1701955932136 | DOE 07/12/2023 | 2026-12-08 | não indicada | não indicada (o censo 2023/2024 está "ENCERRADO" segundo a página) | MTP07 | Procedimento do censo (referência para 2027) |
| MTPREV-DOC-29 | Portaria nº 326/2023/MTPREV – Visita técnica a inativos e pensionistas | MTPrev | Portaria | PDF (DOE nº 28.512), 1 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/56367212/Portaria+326+2023%2C+de+31+de+maio+de+2023_Visita+Tecnica.pdf/e362e495-3f25-fa0f-d31d-94c697cec1ec?t=1699563920399 | 31/05/2023 (DOE 01/06/2023) | 2026-12-08 | não indicada | não indicada; citada como vigente pela Portaria 476/2026 ("ou outra que venha a substituí-la") | MTP06, MTP07 | Atendimento a acamados, internados e asilados |
| MTPREV-DOC-30 | Manual Técnico de Processos e Procedimentos – Processo Revisão de Aposentadoria | MTPrev (DIJUR) | Manual (POP) | PDF, 105 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/74716606/Manual+de+Revis%C3%A3o+do+Benef%C3%ADcio+de+Aposentadoria.pdf/14c554ec-e35a-c58e-ac98-7ba2314583a2?t=1786029226710 | não indicada | 2026-12-08 | "Atualizado em 09/2025" | não indicada | MTP08 | Fluxo da revisão de aposentadoria |
| MTPREV-DOC-31 | Manual Técnico de Processos e Procedimentos – Processo Revisão de Pensão | MTPrev (DIJUR) | Manual (POP) | PDF, 109 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/74716606/Manual+de+Revis%C3%A3o+do+Benef%C3%ADcio++Pens%C3%A3o+por+Morte.pdf/4719407f-5dd1-6e71-100a-4d300eb4b8e2?t=1786029226710 | não indicada | 2026-12-08 | "Atualizado em 09/2025" | não indicada | MTP08, MTP03 | Fluxo da revisão de pensão |
| MTPREV-DOC-32 | Portaria nº 1068/2026/MTPrev – Institui o Sistema Previdenciário SISPREV Web | MTPrev | Portaria | PDF, 3 p., **sem camada de texto (precisa de OCR)** | https://www.mtprev.mt.gov.br/documents/5342163/70601794/PORTARIA+N%C2%BA+1068.2026.MTPrev+-+Institui+o+Sistema+Previdenci%C3%A1rio+-+SISPREV+Web.pdf/6a619aab-790b-1aab-f9ca-8ae91112c467?t=1796154180407 | 01/12/2026 (lista de legislação) | 2026-12-08 | não indicada | não indicada | MTP10, todos | Regras do Portal do Segurado e transição de sistemas |
| MTPREV-DOC-33 | Requerimento Padrão | MTPrev | Formulário | PDF, 2 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/7815495/REQUERIMENTO+PADR%C3%83O.pdf/52b36726-f36b-de5c-852f-ce4b47e04cd5?t=1786028621952 | não indicada (metadado 2026-01-21) | 2026-12-08 | não indicada | não indicada | MTP08, MTP09 | Formulário para revisão, cópia e outros pedidos |
| MTPREV-DOC-34 | Requerimento de Certidão de Tempo de Contribuição (atualizado ano 2026) | MTPrev | Formulário | PDF, 2 p., com texto | https://www.mtprev.mt.gov.br/documents/d/mt-prev/requerimento-certidao-de-tempo-de-contribuicao-atualizado-ano-2026- | não indicada (metadado 2026-05-25) | 2026-12-08 | "atualizado ano 2026" (no nome) | não indicada | MTP05 | Campos obrigatórios do pedido de CTC |
| MTPREV-DOC-35 | Requerimento Pensão Por Morte | MTPrev | Formulário | PDF, 3 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/7815495/Requerimento+Pens%C3%A3o+Por+Morte.pdf/7acf3a8a-ec0d-942a-b69c-0bd29af8b33c | não indicada (metadado 2020-09-28) | 2026-12-08 | não indicada | não indicada | MTP03 | Campos do pedido de pensão |
| MTPREV-DOC-36 | Requerimento de Perícia Médica (18-11, atualizado) | MTPrev | Formulário | PDF, 2 p., com texto | https://www.mtprev.mt.gov.br/documents/5342163/7815495/18-11+Requerimento+per%C3%ADcia+atualizado.pdf/7958ec3e-0007-92e5-ed4d-ada244788598?t=1668803423107 | não indicada (metadado 2022-11-18) | 2026-12-08 | não indicada | não indicada | MTP01, MTP08, IR | Incapacidade, revisão, isenção de IR e avaliação de deficiência |
| MTPREV-DOC-37 | Termo de Ciência e Consentimento de Uso de Dados Pessoais | MTPrev | Formulário (LGPD) | PDF, 1 p., com texto | https://www.mtprev.mt.gov.br/documents/d/mt-prev/termo-de-ciencia-e-consentimento-de-uso-de-dados-pessoais-2 | não indicada (metadado 2024-11-21) | 2026-12-08 | não indicada | não indicada | MTP01, MTP04, MTP05, MTP09 | Anexo obrigatório em vários pedidos |
| MTPREV-DOC-38 | Requerimento de Benefícios Tributários sobre Proventos | MTPrev | Formulário | PDF, 2 p., com texto | https://www.mtprev.mt.gov.br/documents/d/mt-prev/requerimento-de-beneficios-tributarios-sobre-proventos | não indicada (metadado 2025-05-19) | 2026-12-08 | não indicada | não indicada | IR e redução de contribuição | Isenção de IR e redução de contribuição |
| MTPREV-DOC-39 | Calendário de pagamento de Salários – Poder Executivo 2026 | SEFAZ / Governo de MT (publicado no site do MTPrev) | Calendário | Imagem JPEG (HTTP 200, image/jpeg); **precisa de OCR ou transcrição** | https://www.mtprev.mt.gov.br/documents/d/mt-prev/calendario-de-salarios-jpg | não indicada | 2026-12-08 | 2026 | não indicada | Contracheque | Datas de pagamento e parcelas do 13º |
| MTPREV-DOC-40 | Relatório Analítico – RAG 2025 (Relatório da Ação Governamental) | MTPrev | Relatório de gestão | PDF, 117 p., com texto | https://www.mtprev.mt.gov.br/documents/d/mt-prev/relatorio_analitico_rag-2025 | não indicada (metadado 2026-03-05) | 2026-12-08 | Exercício 2025 | não se aplica | Institucional | Metas e programas do órgão (perguntas institucionais) |

Documentos verificados e deixados fora da tabela, que podem entrar no lugar de algum item acima:

- Manual de pagamento após o óbito: https://www.mtprev.mt.gov.br/documents/5342163/18859141/Manual+Pagamento+Ap%C3%B3s+o+%C3%93bito.pdf/18682dd7-a625-7a61-ac1e-e1796ec8f01c?t=1786029226710 (PDF, 13 p.).
- Competências institucionais: https://www.mtprev.mt.gov.br/documents/5342163/0/COMPET%C3%8ANCIAS+MTPREV.pdf/9091dd70-f390-7caf-1704-922261e3856f?t=1791216202361 (PDF, 1 p.).
- Passo a passo de solicitação de aposentadoria (2020): https://www.mtprev.mt.gov.br/documents/5342163/5342272/Passo+a+passo+solicita%C3%A7%C3%A3o+de+aposentadoria/63f2d0af-2937-f8db-3f06-b0a47d813508
- IN 01/2023/MTPREV (perícias médicas): https://www.mtprev.mt.gov.br/documents/5342163/65512143/Instru%C3%A7%C3%A3o+Normativa-54-58+%281%29.pdf/a8e704b0-eeb8-46b3-d22b-a60e967ee90d?version=1.0&t=1721703424479
- Requerimento de averbação, checklists de pensão por tipo de requerente, Declaração de Residência.
- FAQ MT Login do censo 2023: https://www.mtprev.mt.gov.br/documents/5342163/56367212/CENSO+2023_FAQ_MTLOGIN_rev3+12dez23.pdf/37fd11be-03f9-96b0-560e-3eff82bfcd5a?t=1705088330944
- Cartilha "Conhecendo a Ouvidoria": https://www.mtprev.mt.gov.br/documents/d/mt-prev/cartilha-conhecendo-a-ouvidoria
- Portaria 79/2020 (notificações): PDF sem texto.

O Edital 01/2024/MTPREV não foi incluído de propósito. É uma lista nominal de beneficiários com pagamento suspenso, portanto contém dados pessoais reais.

---

## Lacunas

**Não localizado:**

- Calendário ou prazo da prova de vida permanente. A Portaria 476/2026 remete a "ato normativo específico". Procurei em https://www.mtprev.mt.gov.br/legislacao (1ª página, 20 de 241 atos), nas páginas de censo e recadastramento e na Carta.
- Datas exatas do Censo 2027. A página diz apenas "no mês de aniversário" e "EM BREVE".
- Prazos de averbação (MTP04), revisão (MTP08) e simulação (MTP02). Procurei nas páginas de cada serviço, na Carta (os 34 serviços) e no FAQ (85 perguntas).
- Ficha de serviço na Carta para averbação, revisão de benefício e simulação. Elas não aparecem entre os 34 serviços.
- Quem pode usar o simulador e a consulta de processo: nada explícito.
- Aplicativo próprio do MTPrev: não encontrado. Só aparece o app estadual MT Cidadão.
- Auxílio além do "Auxílio Pensão por Morte" (por exemplo, auxílio-funeral): não encontrado no site, na Carta nem no FAQ.
- Unidades de atendimento fora de Cuiabá: a Carta mostra uma única unidade.

**Não verificado ou com falha de acesso:**

- Texto integral da LC 810/2024. O PDF da AL-MT (`.../gerar-pdf-redacao`) devolve uma página "Verificando Acesso", e não tentei contornar essa verificação. A página de ficha abriu, e o conteúdo da LC 810 está refletido no texto consolidado da LC 560 na SEFAZ.
- Link da IN 01/MTPREV/2019 (procedimentos de CTC) no site do MTPrev, com `legislacaoId=1556`: devolveu 11 bytes, link quebrado.
- Link da EC 92/2020 na AL-MT (`/legislacao/22639/visualizar`): HTTP 404. Usei a versão da SEFAZ.
- Sistemas da SEPLAG (Portal do Servidor, Sistema do Censo, Cédula C, certidões) e o protocolo SAD: não responderam ao curl (timeout) em 2026-12-08. A existência e o funcionamento não foram confirmados.
- IN 01/2017/MTPREV: na página de legislação do MTPrev ela abre como PDF da impressão do IOMAT e trata da instrução dos processos de aposentadoria por invalidez e pensão por morte. Está no acervo (DOC-46).
- O Diário Oficial (IOMAT) não foi pesquisado diretamente. Usei os extratos do DOE hospedados no MTPrev.
- O portal de legislação da Casa Civil (legislacao.mt.gov.br) não foi consultado.
- A lista de legislação do MTPrev (241 atos) foi lida inteira em 2026-12-09. Os atos úteis ao atendimento entraram como DOC-41 a DOC-47; o restante é administrativo interno (comissões, designações, patrimônio).
- Em 2026-12-10, as páginas do site de onde saem linhas das fichas entraram como DOC-48 a DOC-53: averbação, aposentadoria voluntária, revisão, censo 2027, a notícia do SISPREV e os requerimentos de protocolo. Ficam fora a página dos simuladores (MTP02) e a origem de "certidão de casamento, se for o caso" e da compulsória "de ofício" (MTP01).
- PDFs sem texto, que precisam de OCR: Portaria 1068/2026 e Portaria 79/2020. O calendário de salários é uma imagem.

**Divergências entre fontes oficiais** (registradas sem resolver):

- **Horário.**
  - Rodapé do site: telefônico 08h às 17h e presencial 08h às 16h.
  - Página Endereço: 08h às 17h.
  - Ficha de aposentadoria da Carta: atendimento geral das 10h às 12h e das 13h às 17h; protocolo das 8h às 17h.
  - Unidade cadastrada no Portal de Serviços: 8h às 16h.
  - Portaria 1.124/2025 (DOC-43), o ato normativo: público externo das 8h às 16h, de segunda a sexta.
- **Número do endereço.** O site informa 487. A unidade cadastrada no Portal de Serviços informa "4877".
- **E-mail para cópia de processo.** A Carta informa copia.emprestimodeprocesso@mtprev.mt.gov.br. O FAQ informa gpa@mtprev.mt.gov.br.
- **Regimento Interno citado.** A ficha "Solicitar Reconsideração" cita o Decreto 1.685/2025 como Regimento. O Decreto 2.328/2026 revogou esse decreto.
- **Versões da cartilha.** O FAQ aponta para a versão de 11/09/2024. A página de aposentadoria compulsória aponta para a de 08/01/2026. A versão atual nas Cartilhas é a de 12/02/2026.
- **Declaração de Dependentes.** O site manda pedir pessoalmente ou pelos Correios e acompanhar pelo protocolo SAD. A Carta, de 2026-12-02, indica Portal do Segurado e prazo de 5 dias úteis.
- **Páginas com fluxo antigo.** Aposentadoria voluntária, averbação, revisão e os passo a passo de 2020 e 2023 ainda descrevem o Portal do Servidor. A notícia de 01/12/2026 diz que esses pedidos migraram para o Portal do Segurado.
- **Militares nas competências.** O art. 2º, I da LC 560 (redação da LC 729/2022) não lista militares no RPPS, mas o § 9º dá ao MTPrev a gestão do SPSM. O Decreto 2.231/2026, art. 1º, fala em "servidores civis e militares".

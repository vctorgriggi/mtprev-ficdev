# Ficha do contexto de aplicação

A ficha que o Final §3 pede antes da implementação, preenchida para o MTPrev. Cada linha diz
onde o código guarda o que ela descreve: o domínio fica em `dominio/mtprev/`, separado dos
componentes comuns (Final §3, segundo parágrafo). Fatos sobre o órgão vêm da
[pesquisa](../pesquisa/mtprev-servicos-e-acervo.md), acessada em 2026-12-08.

## Secretaria / órgão

**Fundação Mato Grosso Previdência (MTPrev)**, gestora única do Regime Próprio de Previdência
Social de Mato Grosso (LC 560/2014, art. 1º, na redação da LC 810/2024).

| Papel na aplicação | Unidade real (Decreto 2.231/2026) |
|---|---|
| Atendimento ao cidadão | Coordenadoria de Atendimento Previdenciário |
| Análise e resposta individual | Coordenadorias de Concessão, de CTC e Compensação, e de Cadastro |
| Relatório gerencial | Núcleo de Gestão Estratégica (NGER) |
| Leitura do relatório aprovado | Superintendências e Diretoria de Benefícios |
| Acervo de normas | Unidade de Normas |
| Auditoria | Unidade Setorial de Controle Interno (UNISECI) |

A aplicação é um protótipo acadêmico e não tem vínculo com o MTPrev. O site avisa isso em todas
as páginas.

## Situação-problema

**Hoje.** O MTPrev atendeu 60.177 pessoas em 2025: 46,9% pelo canal digital (chat, WhatsApp e
e-mail), 27,3% presencialmente e 25,8% por telefone ([números §5.1](../pesquisa/numeros-para-dados-sinteticos.md)).
No 3º trimestre de 2026, "protocolo geral" e "consulta de processo" somaram metade do
atendimento presencial.

**Dificuldades:**

- a mesma pergunta tem respostas espalhadas em dezenas de documentos oficiais (o acervo da
  aplicação lista 53);
- páginas antigas convivem com o fluxo novo: o Portal do Segurado (SISPREV) recebe pedidos
  desde 01/12/2026, mas várias páginas ainda descrevem o Portal do Servidor;
- há fontes oficiais que se contradizem: e-mail de cópia de processo, média da aposentadoria
  por incapacidade na cartilha contra a norma, e a idade do filho estudante, que muda conforme
  o falecido era civil ou militar;
- há regras de aposentadoria com leitura ambígua (data de corte, tabela de pontos).

**Finalidade.** Responder dúvidas com a fonte oficial e preparar a análise de cada pedido, sem
tirar do servidor a decisão. A IA propõe, o código confere e só um humano aprova o que chega ao
cidadão.

## Serviços atendidos

Os dez serviços do enunciado, com ficha em
[`dominio/mtprev/servicos/catalogo.yaml`](../../dominio/mtprev/servicos/catalogo.yaml):

| Código | Serviço | Cobertura no acervo |
|---|---|---|
| MTP01 | Aposentadoria | completa para o servidor civil (o militar pede a reserva remunerada); uma divergência entre fontes (média na incapacidade permanente) |
| MTP02 | Simulação previdenciária | parcial: não há ficha na Carta; o simulador da aplicação cobre as regras |
| MTP03 | Pensão por morte | completa para óbito na vigência do Decreto 1.201/2021; pensão de militar e por regra anterior são lacunas |
| MTP04 | Averbação de tempo de contribuição | completa: ficha na Carta, com prazo de "Até 30 dias." |
| MTP05 | Certidão de Tempo de Contribuição | completa |
| MTP06 | Prova de vida | parcial: calendário e documento do presencial não publicados |
| MTP07 | Censo previdenciário | completa; datas de 2027 não publicadas |
| MTP08 | Revisão de benefício | parcial: prazo não publicado |
| MTP09 | Documentação previdenciária | completa para as declarações listadas; e-mail da cópia de processo diverge |
| MTP10 | Andamento de solicitação | parcial: quem pode consultar não é explícito |

**Limites de competência:**

- **Orienta.** A aplicação orienta e prepara a análise; não concede, nega nem calcula benefício.
  A conclusão é do servidor.
- **Não decide.** O simulador mostra quando cada regra se cumpre, mas não diz se a pessoa "tem
  direito".
- **Abstém-se.** Pergunta fora da previdência estadual, ou cuja resposta não está no acervo,
  recebe abstenção, e não uma resposta inventada.
- **Fora do RPPS.** Os militares estaduais (Polícia Militar e Corpo de Bombeiros Militar) estão
  no Sistema de Proteção Social dos Militares, que o MTPrev gere até a lei estadual própria
  (LC 560, art. 2º, § 9º); as regras dele não estão no simulador, e a pensão de militar é lacuna
  no catálogo.
- **Outro assunto.** O pedido que não é de um dos dez serviços entra como `OUTROS` e vai direto
  ao servidor.

## Dados e documentos

**Do pedido.** São obrigatórios o serviço e o relato em linguagem natural: o texto, de 3 a 5.000
caracteres, ou um áudio que explique o pedido (`api/rotas/solicitacoes.py`). O pedido entra pelo
formulário do site ou pela própria conversa do assistente, que explica o que separar e leva a
pessoa pelos mesmos campos em três passos; o modelo não registra nada sozinho. No portal sem login, o CPF
é opcional e só serve para o servidor localizar o cadastro; não dá acesso a nada. Só o login da
área do segurado liga o pedido à pessoa. Cada pedido aceita até 5 anexos de até 10 MB cada
(`config.py`).

**Formatos aceitos (RF02):** texto, áudio, PDF textual e digitalizado, DOCX, JSON, XLSX e CSV.
A extração com origem (página, linha) é da trilha B.

**Acervo (RF05).** O manifesto lista 53 documentos oficiais com os 12 campos do Final §6; o
que o site bloqueia e o que já não vale ficam pendentes, com o motivo; PDF só imagem passa pelo OCR na indexação:
- manifesto em [`dominio/mtprev/acervo/manifesto.yaml`](../../dominio/mtprev/acervo/manifesto.yaml);
- recortes de dados pessoais em [`dominio/mtprev/acervo/curadoria.yaml`](../../dominio/mtprev/acervo/curadoria.yaml).

**Fontes autorizadas:** o site do MTPrev, a Carta de Serviços e o FAQ do Portal de Serviços de
MT, a base de legislação da SEFAZ-MT, a da AL-MT (LC 810/2024) e extratos do Diário Oficial
hospedados no MTPrev.

**Fontes excluídas de propósito:**
- o Edital 01/2024, porque traz nome e CPF de pessoas reais;
- a Portaria 473/2026 (recadastramento MT/MS/União), cujo período terminou em 11/09/2026 e
  cujo anexo é nominal; fica pendente para o chatbot não dar datas encerradas como válidas.

**Base operacional.** É sintética, com semente fixa e calibrada pelos números públicos. Os CPFs
têm dígito verificador inválido de propósito.

## Regras de negócio

| Regra | Onde está no código |
|---|---|
| Estados do pedido e quem pode mover cada transição | `backend/src/plataforma/nucleo/estados.py` |
| Só `analista_beneficios` aprova resposta individual; só `aprovada` libera a entrega | `nucleo/estados.py`, `aplicacao/revisao.py` |
| Quem escreveu a minuta não a aprova, nem que outra pessoa a edite depois; quem gerou ou editou o relatório também não. Se o agente refaz o texto, as edições deixam de contar | `aplicacao/revisao.py`, `relatorios/servico.py` |
| Todo dado da minuta tem origem no pedido, nas ferramentas ou num trecho do acervo; número e unidade conferem ("dias corridos" não vira "dias úteis") | `nucleo/barreira.py` |
| No chatbot, o que o cidadão escreveu não é fonte, e a resposta não comunica decisão sobre o caso dele | `nucleo/barreira.py`, `agente/orientar.py` |
| Documentos exigidos por serviço (checklist) | `dominio/mtprev/servicos/catalogo.yaml` |
| Pendência: o agente lista o que falta; o servidor decide pedir complementação (`aguardando_complementacao`), e a resposta do cidadão devolve o pedido ao processamento | `agente/processar.py`, `aplicacao/revisao.py`, `aplicacao/solicitacoes.py` |
| Regras de aposentadoria (regra geral, pontos, pedágio, professor, especial, policial, PcD, compulsória) | `dominio/mtprev/regras/aposentadoria.yaml`, `nucleo/simulacao.py` |
| Regra com fonte ambígua: o simulador mostra as duas leituras e marca "conflito de fontes" | `nucleo/simulacao.py`; [regras §Lacunas](../pesquisa/regras-previdenciarias-mt.md#lacunas) |
| Fontes oficiais que se contradizem e nenhuma resolve ficam em `divergencias` na ficha do serviço; o chatbot se abstém e encaminha | `dominio/mtprev/servicos/catalogo.yaml`, `agente/ferramentas.py` |
| Lacuna da fonte (prazo, calendário, regra não localizada) fica em `lacunas`; a aplicação diz que não há informação em vez de estimar | `dominio/mtprev/servicos/catalogo.yaml` |
| Dado pessoal não vai ao modelo: CPF, e-mail, telefone e números longos são mascarados | `nucleo/minimizacao.py` |
| Encaminhamento: minuta barrada, sem base ou serviço trocado vira verificação na ficha do revisor | `agente/processar.py` |

**Prazos oficiais que o atendimento usa** (Carta de Serviços):

| Serviço | Prazo |
|---|---|
| Aposentadoria | 120 dias corridos |
| Pensão por morte | até 30 dias corridos |
| CTC de ex-servidor | até 30 dias corridos |
| CTC de aposentado | 60 dias corridos |
| Segunda via de CTC | 15 a 30 dias |
| Averbação de tempo de contribuição | até 30 dias (a Carta não diz se corridos ou úteis) |
| Reconsideração | pedido em até 15 dias úteis; decisão em até 90 dias |
| Declaração de Dependentes Previdenciários | até 5 dias úteis |
| Declaração de Tempo de Contribuição Intra-Regime | 15 a 30 dias |
| Censo previdenciário (atendimento) | no máximo 30 minutos |

Revisão, simulação, prova de vida e andamento não têm prazo publicado. A aplicação diz isso em vez de
estimar.

## Responsável humano

| Artefato | Quem revisa e decide | O que registra |
|---|---|---|
| Resposta individual (RF10) | `analista_beneficios`: aprova, reprova, devolve para correção ou pede complementação | Revisor, data, justificativa (obrigatória para reprovar, corrigir ou pedir complementação) e versão do dicionário |
| Relatório gerencial (RF09) | `analista_gestao` | Revisor, data, justificativa e versão (trilha C) |
| Triagem e complementação | `atendente`: pede complementação, mas não aprova | Idem |

A aprovação do relatório não aprova pedido individual: são perfis e tabelas diferentes.

## Indicadores específicos

Além dos mínimos do RF07 (quantidade, categoria, situação, pendências, aprovações, reprovações,
tempo de processamento), o domínio pede estes indicadores. A coluna "No dashboard" diz qual
quadro de `docs/contratos/indicadores.md` já o mostra.

| Indicador | Fórmula | Denominador e tratamento | No dashboard |
|---|---|---|---|
| Respostas no prazo da Carta | respondidas em até o prazo do serviço ÷ respondidas do serviço | Só serviços com prazo publicado em dias corridos (MTP01, MTP03); os demais ficam nulos, e não como zero | `tempo_de_processamento`, `resumo_solicitacoes` |
| Pedidos fora do prazo da Carta | pedidos abertos há mais dias que o prazo do serviço ÷ pedidos abertos do serviço | Mesmo recorte de serviços | Não: o quadro conta os em aberto, sem a idade de cada um |
| Taxa de complementação | pedidos que passaram por `aguardando_complementacao` ÷ pedidos com primeira análise concluída | Conta o pedido uma vez, mesmo com várias rodadas | Não: a gold soma as rodadas; os aguardando hoje estão em `solicitacoes_mensais` |
| Aprovação sem edição | respostas aprovadas com a minuta do agente intacta ÷ respostas aprovadas | Mede a qualidade da minuta; a edição do revisor fica no histórico | Não: depende do histórico de revisão, fora das camadas |
| Minutas barradas | minutas recusadas pela barreira ÷ minutas geradas | Por rodada do agente | Não: está na trilha de auditoria, fora das camadas |
| Abstenção do chatbot | respostas `sem_base` ÷ perguntas em escopo | Exclui `fora_do_escopo` do denominador | Não: está na trilha de auditoria, fora das camadas |
| Tempo até a resposta | mediana de (respondida − recebida), por serviço | Mediana, porque o tempo de espera por complementação distorce a média; p90 ao lado | `tempo_de_processamento`, `resumo_solicitacoes` |
| Canal de entrada | pedidos por canal ÷ total de pedidos | Base para comparar com os 46,9% digitais de 2025 | Dos atendimentos: `canal_digital`, `resumo_atendimentos` |

## Resposta esperada

**Conteúdo.** A minuta aprovada, montada do dicionário de resposta (Final §9), traz:
- o que foi verificado;
- o resultado proposto;
- as pendências;
- as fontes, com documento e trecho.

O dicionário interno guarda mais do que a resposta pública: campos extraídos, verificações e
histórico de revisão. O cidadão recebe só o texto aprovado e as fontes.

**Formato.** Texto, com leitura em voz na área do segurado.

**Canais:**
- acompanhamento por protocolo e código no portal, também pela conversa do assistente;
- "Meus pedidos" na área do segurado.

**Quando.** Só depois da aprovação do `analista_beneficios`, e logo depois dela. A edição vem
antes: cada uma gera nova versão, que pede nova aprovação (RF10).

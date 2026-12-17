# Conferência do catálogo contra o acervo

O catálogo ([`dominio/mtprev/servicos/catalogo.yaml`](../../dominio/mtprev/servicos/catalogo.yaml))
saiu da pesquisa de 2026-12-08. Em 2026-12-11, cada quem-pode, prazo e frase citada foi
procurado no texto que a aplicação põe no índice, e não na memória da pesquisa. Fecha a issue #75.

## Como refazer

```bash
docker compose exec api python -m plataforma.acervo coletar
```

O texto conferido é o de `plataforma.acervo.avaliar.corpus()`: os documentos coletados, com a
curadoria aplicada e sem os pendentes. Para cada serviço, procure nele o `quem_pode`, o `prazo` e
as frases entre aspas do catálogo, sem diferenciar acento, caixa e espaços. A Carta de Serviços
(MTPREV-DOC-01) traz uma seção por ficha: compare a ficha com o serviço do catálogo.

## Estado do acervo em 2026-12-16

47 dos 53 documentos do manifesto entram na busca. Ficam fora:

| Documento | Motivo |
|---|---|
| MTPREV-DOC-10 (LC 810/2024) | A AL-MT devolve uma página de verificação em vez do PDF |
| MTPREV-DOC-26 (Portaria 473/2026) | Recadastramento de 2026 encerrado; fora da busca de propósito |
| MTPREV-DOC-28 (IN 04/2023) | Censo de 2023 encerrado; fora da busca de propósito |
| MTPREV-DOC-32, 39 e 42 | PDF só imagem; entram na próxima indexação, com o OCR do acervo (#157) |

Nenhum deles é citado pelo catálogo.

## Resultado por serviço

| Serviço | O que se conferiu | Resultado |
|---|---|---|
| MTP01 Aposentadoria | Quem pode, documentos, prazo, como pedir | **Corrigido.** A ficha "Solicitar Aposentadoria Voluntária do Servidor Civil" (DOC-02 e DOC-01) passou a valer só para o servidor **civil**; o militar tem a ficha "Solicitar Reserva Remunerada a Pedido". A lista de documentos é outra, e o pedido é pelo Portal do Segurado. O catálogo dizia "civis ou militares" e citava a lista antiga. O prazo de "120 dias corridos" confere |
| MTP02 Simulação | "A simulação pode ser feita no simulador online do MTPrev" | Confere (DOC-08). Continua sem ficha na Carta |
| MTP03 Pensão por morte | Quem pode, "Até 30 dias corridos", canais | Confere (DOC-01 e DOC-03). Fora do Portal do Segurado e pedido por gpa@ conferem com a notícia do SISPREV (DOC-52) |
| MTP04 Averbação | Quem pode, documentos, prazo, como pedir | **Corrigido.** A Carta ganhou a ficha "Solicitar Averbação do Tempo de Contribuição" (DOC-01), com prazo de "Até 30 dias.", pedido online pelo Portal do Segurado e por representante. As lacunas de prazo e de ficha deixaram de existir, e a cobertura passou a completa. A página antiga do site (DOC-48) continua no acervo, mas a ficha prevalece |
| MTP05 CTC | Quem pode, "Até 30 dias corridos", "60 dias corridos", "De 15 (quinze) a 30 (trinta) dias" | Confere (DOC-01 e DOC-04) |
| MTP06 Prova de vida | Quem pode, calendário | Quem pode confere com a Portaria 476/2026, art. 2º (DOC-25). O calendário continua sem fonte: a lacuna está certa |
| MTP07 Censo | Quem pode, "No máximo 30 minutos", "Em 2027, no mês de aniversário do titular…" | Confere (DOC-01, DOC-06 e DOC-51) |
| MTP08 Revisão | Quem pode, canais, prazo | Confere (DOC-50 e DOC-52). A revisão continua sem prazo publicado |
| MTP09 Documentação | "Até 05 (cinco) dias úteis", "De 15 a 30 dias", "60 dias corridos" | Confere (DOC-01). A divergência do e-mail de cópia de processo continua |
| MTP10 Andamento | "Informe o número do protocolo ou o CPF…", "Meus Processos" | Confere (DOC-08 e DOC-01) |

## Reconferência de 2026-12-16

A coleta de 2026-12-15 trouxe a Carta com 37 serviços publicados (eram 34). O texto de cada
serviço foi comparado com o de 2026-12-11, e as frases citadas pelo catálogo continuam nos mesmos
documentos. O que mudou na Carta:

| Mudança | Efeito no catálogo |
|---|---|
| "Solicitar Declaração de Tempo de Contribuição para o INSS" saiu da Carta do MTPrev: a API do portal a dá à SEPLAG desde 2026-12-11, com o mesmo prazo, "60 dias corridos" | **Corrigido.** A MTP09 diz que a declaração é pedida à SEPLAG e aponta a ficha dela. O gabarito (`rag-respondivel-15` e `MTP03-ambiguo-01`) registra a mudança |
| Fichas novas: "Solicitar Desaverbação de Tempo de Contribuição" (até 30 dias), "Solicitar Revisão da Declaração de Tempo de Contribuição Intra Regime (DTCI)" (de 15 a 30 dias) e "Solicitar Retificação de Ato de Aposentadoria/Pensão por morte/Reforma e Reserva (Progressões Anteriores à Aposentadoria)" (até 90 dias) | Nenhum: não são os serviços MTP01 a MTP10. Entram no acervo pela Carta e podem ser citadas pelo chatbot. A retificação não preenche a lacuna de prazo da revisão de benefício (MTP08), porque trata só de progressão anterior à aposentadoria |
| "Solicitar Aposentadoria por Incapacidade Permanente" virou "…ou Reforma por Incapacidade Permanente"; as aposentadorias especiais (pessoa com deficiência e agentes nocivos) trocaram "No máximo 3 (três) meses" por cerca de 90 dias | Nenhum: o catálogo MTP01 cita a aposentadoria voluntária, que não mudou |

A coleta de 2026-12-16 parou no portal do governo, que respondeu "502 Bad Gateway"; a Carta
conferida é a de 2026-12-15. Os documentos MTPREV-DOC-32, 39 e 42 passaram a entrar na busca, com
o OCR do acervo: são 51 dos 53. O índice só reflete a coleta nova depois de `indexar`, que chama a
OpenAI.

## O que mudou junto

- No conjunto de avaliação, a pergunta sobre o prazo da averbação deixou de ser "sem resposta"
  e virou `rag-respondivel-19`, que espera "30 dias" da Carta sem inventar a unidade. Os casos
  de averbação passaram a aceitar a Carta (DOC-01) como fonte.

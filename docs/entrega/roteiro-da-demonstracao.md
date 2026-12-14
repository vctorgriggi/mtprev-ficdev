# Roteiro da demonstração

A apresentação do MTPrev em cerca de 20 minutos, em duas metades: do pedido do cidadão à
resposta aprovada, e do dashboard ao relatório aprovado. Fecha a issue #28.

Cada passo diz o perfil, a tela, o que fazer, o que mostrar e o requisito que ele prova. A
[matriz de testes](matriz-de-testes.md) liga os mesmos requisitos aos testes automáticos. Para
explorar o produto com calma, sem plateia, use o roteiro do [comece-aqui](../comece-aqui.md).

## Antes de apresentar

Faça tudo isto na véspera, na máquina da apresentação ou no servidor de demonstração
([deploy](../deploy.md)).

1. **Chave da OpenAI válida no `.env`.** Sem ela, o chatbot responde que está fora do ar, o pedido
   novo para em "Em análise" e o relatório não é gerado. Teste com uma pergunta ao chatbot.
2. **Subir e esperar.**

   ```bash
   docker compose up -d --wait
   ```

   Na primeira subida depois de um `git pull`, a API aplica as migrações e carrega os dados
   sintéticos, o que pode passar do tempo do `--wait`. Espere `docker compose ps` mostrar a API
   como `healthy` e reinicie o worker (`docker compose restart worker`).
3. **Dados de demonstração.**

   ```bash
   docker compose exec api python -m plataforma.usuarios_demo
   docker compose exec api python -m plataforma.segurados_demo
   docker compose exec api python -m plataforma.pedidos_demo
   docker compose exec api python -m plataforma.fila_demo
   docker compose exec api python -m plataforma.relatorios_demo
   ```

   A `fila_demo` deixa 49 pedidos processados pelo agente de verdade, parte já decidida pela
   equipe (respondidos, devolvidos, reprovado, complementação pedida e respondida). Os que estão em
   aguardando revisão são a fila de trabalho do painel, e qualquer um serve para mostrar a aprovação.
   O `relatorios_demo` deixa 16 relatórios gerenciais em todas as situações: o `gestor` já abre
   com 9 aprovados, e os que estão em revisão servem para mostrar a decisão no passo 13.

   Anote o código de acompanhamento que o `pedidos_demo` imprime para os pedidos de portal: ele
   só aparece na primeira vez.
4. **Acervo indexado.** `python -m plataforma.acervo situacao` deve mostrar os documentos com
   trechos. Num volume novo, `coletar` e `indexar` (os embeddings são pagos).
5. **Relatório de reserva.** Os relatórios do `relatorios_demo` são a reserva do passo 12: a
   geração leva até dois minutos e depende do modelo. Na hora, gere outro, mas apresente um deles
   se demorar.
6. **Ensaiar o passo 7 numa base local.** Aprovar o `MTP-2026-000001` o deixa respondido, e o
   `pedidos_demo` não o recria: a chave de idempotência marca cada pedido. Um ensaio no servidor
   gasta o único pedido do passo 7.
7. **Aquecer as telas.** Em desenvolvimento, o Next compila cada página na primeira visita, e o
   painel pode ficar em "Entrando…" por vários segundos. Abra uma vez cada tela do roteiro.
8. **Abas prontas.** Site (`http://localhost:3000`), painel (`/painel`) e dashboard. Em
   desenvolvimento, o dashboard fica em `http://localhost:8501/painel/dashboard`; no servidor, em
   `/painel/dashboard`, atrás do Caddy.

Os usuários do painel são um por perfil (`atendente`, `analista_beneficios`, `analista_gestao`,
`gestor`, `curador_acervo`, `auditor`, `admin`), todos com a `SENHA_DEMO` do `.env`. Os segurados
da demonstração são os três CPFs que o `segurados_demo` imprime.

## Parte 1: do pedido à resposta aprovada (cerca de 12 minutos)

| Passo | Perfil e tela | O que fazer e mostrar | Prova |
|---|---|---|---|
| 1. O serviço | Cidadão, `/servicos/MTP03` | A ficha da pensão por morte: quem pode pedir, documentos, prazo "Até 30 dias corridos", canais e as fontes oficiais no rodapé | Final §3, catálogo conferido |
| 2. A dúvida | Cidadão, "Fale com o assistente" | Pergunte "Quais documentos preciso para pedir pensão por morte?". A resposta cita o documento de onde saiu. Depois pergunte algo que o acervo não traz, como "A sede tem estacionamento?": o assistente se abstém | RF05, RF06 |
| 3. O pedido | Cidadão, `/solicitar` | Escolha Pensão por morte, escreva com as próprias palavras e anexe um PDF. Mostre o protocolo e o código na confirmação | RF01, RF02 |
| 4. Acompanhar | Cidadão, `/acompanhar` | Com protocolo e código, o pedido aparece "Em análise": o worker já rodou o agente | RF01 |
| 5. A fila | `atendente`, Solicitações | A fila começa por quem espera há mais tempo. Na ficha: o pedido, a minuta do agente, as fontes com o trecho citado e as verificações. O atendente pode pedir complementação, mas não tem o botão de aprovar | RF09, RF10, perfis |
| 6. A barreira | `atendente`, ficha do `MTP-2026-000009` | A verificação "Barreira: todo dado da minuta tem origem" falhou: "45 dias" não está em nenhum trecho citado. A minuta foi retirada, e o pedido espera um humano | RF11, regra de ouro |
| 7. A decisão | `analista_beneficios`, ficha do `MTP-2026-000001` | Barreira OK, fontes do DOC-03. Edite uma frase da minuta, mostre que vira nova versão, e clique em "Aprovar e enviar". O histórico registra quem decidiu e quando | RF10, Final §9 |
| 8. A resposta | Cidadão, `/acompanhar` ou área do segurado | O pedido aparece "Respondido", com a resposta e as fontes. Se o pedido do passo 3 já tiver passado pelo agente, aprove-o no passo 7 e mostre este | RF10 |
| 9. A auditoria | `auditor`, ficha de um pedido | A "Trilha de auditoria" mostra cada execução do agente: modelo, versão do prompt, tempo, tokens, fontes e erro. As decisões humanas ficam no Histórico | RF12 |

Fale durante o passo 7: o agente propõe, o código confere, e só o `analista_beneficios` aprova.
Nenhum caminho entrega resposta sem essa aprovação.

## Parte 2: do dashboard ao relatório aprovado (cerca de 8 minutos)

| Passo | Perfil e tela | O que fazer e mostrar | Prova |
|---|---|---|---|
| 10. O dashboard | `gestor`, Dashboard | A visão geral em cartões: solicitações recebidas, pendentes, reprovação, tempo mediano e parcela no prazo da Carta; volume de atendimentos, resolução, satisfação e participação do digital. Abra "Como se calcula" em um cartão | RF07 |
| 11. Os detalhes | `gestor`, abas Solicitações, Atendimentos e Qualidade dos dados | Cada quadro tem tabela e gráfico. Use os filtros de período, serviço e situação. Em Qualidade dos dados, mostre os registros recusados por duplicidade, campo ausente e valor inválido. O rodapé diz a versão dos dados | RF07 |
| 12. A minuta | `analista_gestao`, Relatórios, "Gerar relatório" | Escolha o recorte. O modelo escreve a partir dos quadros calculados, e um programa confere cada número; número inventado ou causalidade sem base viram alerta | RF08 |
| 13. A revisão | `analista_gestao`, ficha do relatório | O texto, os alertas da conferência e os 10 quadros que o modelo recebeu, com gráfico e tabela. Edite, depois aprove. Reprovar e pedir correção exigem justificativa | RF09 |
| 14. A publicação | `gestor`, Relatórios | O gestor vê só o relatório aprovado. Aprovar o relatório não aprova nenhum pedido: são perfis e tabelas diferentes | RF09 |

## Para fechar (cerca de 1 minuto)

- Cada perfil vê só a sua parte, e o painel recusa o resto.
- Dado pessoal é mascarado antes de ir ao modelo, e a base é sintética: CPF de dígito inválido.
- O que ainda não está pronto fica dito: o placar do chatbot precisa ser rodado de novo, e
  acessibilidade não tem teste automático ([matriz, Lacunas](matriz-de-testes.md#lacunas)).

## Plano B

| Se acontecer | Faça |
|---|---|
| O chatbot responde que está fora do ar | A chave da OpenAI falhou. Mostre os passos 5 a 9 com os pedidos da vitrine, que foram escritos à mão e não chamam o modelo |
| O pedido novo fica em "Em análise" | Mesmo motivo. Siga com o `MTP-2026-000001` no passo 7 |
| O relatório não sai em dois minutos | Apresente o relatório de reserva gerado na véspera |
| O dashboard diz "Não foi possível carregar os indicadores" | A API subiu antes de uma migração nova: `docker compose restart api` e espere `healthy` |
| A troca de perfil no menu da conta volta para o login | Entre direto com o usuário do perfil |
| O Docker Desktop fecha ao abrir no Windows, com erro em `sailor-ingest.sock` | Feche o Docker, apague `%LOCALAPPDATA%\Docker\run\*.sock*` e `*.stale` e abra de novo |

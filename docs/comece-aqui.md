# Comece aqui

Para quem chega ao projeto: o que o produto faz, como vê-lo funcionando e onde mexer. O detalhe
fica em outros documentos:

- o que o produto deve fazer e por quê: [plano do produto](planejamento/plano-do-produto.md);
- como as peças conversam: [arquitetura](arquitetura.md);
- o agente e o quadro PEAS: [agente](agente.md);
- regras do código e comandos de verificação: [`AGENTS.md`](../AGENTS.md);
- quem faz o quê e o que falta: issues com o rótulo da trilha.

## O produto

O cidadão pergunta ou pede algo ao MTPrev, e a IA prepara a resposta. Quem decide o que sai é
sempre um servidor.

- **Portal público** (`/`), sem login. Tem o catálogo de serviços, o simulador de aposentadoria,
  o chatbot de dúvidas, o pedido com anexos e o acompanhamento por protocolo e código. O chatbot
  só orienta com os documentos oficiais do acervo e não fala de nenhum caso.
- **Área do segurado** (`/minha-area`), com CPF e senha. O segurado faz pedidos, vê os seus,
  envia o que falta, ouve a resposta e avalia o atendimento. Dependente e representante pedem
  pelo portal.
- **Painel** (`/painel`), para os servidores. Cada perfil vê só a sua parte (plano §2).

Um pedido percorre este caminho:
1. O worker roda o agente, que lê o pedido, consulta o catálogo e o acervo e propõe uma minuta
   com as fontes.
2. O código confere se cada dado da minuta tem origem.
3. Só o `analista_beneficios` aprova a minuta; só então a resposta chega ao cidadão.

Os estados e as voltas (complementação, correção, erro) estão no plano §3.

## Subir com dados

```bash
cp .env.example .env    # preencha OPENAI_API_KEY e troque POSTGRES_PASSWORD e SENHA_DEMO
docker compose up -d --wait   # a API migra e grava 88.371 segurados e 24 meses de atendimentos sintéticos
docker compose exec api python -m plataforma.usuarios_demo    # um usuário por perfil do painel
docker compose exec api python -m plataforma.segurados_demo   # três segurados para a área
docker compose exec api python -m plataforma.pedidos_demo     # nove pedidos, um por situação
docker compose exec api python -m plataforma.fila_demo        # 49 pedidos pelo agente de verdade
docker compose exec api python -m plataforma.relatorios_demo  # 16 relatórios gerenciais
```

O acervo mora num volume fora do git. Num volume novo, colete e indexe uma vez:

```bash
docker compose exec api python -m plataforma.acervo coletar
docker compose exec api python -m plataforma.acervo indexar
```

A indexação gera os embeddings na OpenAI, que são pagos. Alguns sites bloqueiam a coleta
automática. O arquivo deles se baixa no navegador e entra pelo painel, em Acervo → Atualizar →
Enviar arquivo baixado.

Sem `OPENAI_API_KEY`, o site e o painel abrem, mas o pedido para em "Em análise" e o chatbot fica
fora do ar.

## Roteiro de 15 minutos

Os passos 1, 6 e 7, e a devolução para correção no 4, chamam a OpenAI: custam pouco, mas custam.

Para ver o painel sem gastar, a vitrine (`pedidos_demo`) deixa um pedido em cada situação: em
revisão, corrigido, à espera de complementação, respondido, com erro e um com o prazo inventado que a
barreira segurou. A conclusão de cada um avisa que foi escrito à mão.

A fila (`fila_demo`) é o contrário: 49 pedidos que passam pelo worker e pelo agente de verdade, 30
com formulários preenchidos e digitalizados, que o OCR lê, 12 perguntas sem anexo, um recado de voz
e 2 para cada conta de demonstração. Depois do agente, 25 recebem a decisão da equipe, pelas mesmas
funções do painel: 11 aprovados e entregues (6 avaliados), 3 devolvidos para correção, 1 reprovado,
7 com complementação pedida e 3 complementados pelo cidadão. Os outros ficam em aguardando revisão,
para você decidir no painel. Em cada conta de demonstração, um pedido espera a resposta às
pendências e outro está respondido sem avaliação: o cidadão faz as duas na hora.
Custa uma chamada ao agente por pedido, e outra a cada devolução ou complementação. Rode depois do
`pedidos_demo`, para os protocolos da vitrine continuarem de 1 a 9.

Os relatórios (`relatorios_demo`) dão o que ver às contas de gestão: 16 relatórios gerenciais
redigidos pelo modelo a partir dos indicadores, com recortes de período, serviço, assunto e
desfecho, e decididos pela gestão estratégica. São 9 aprovados (os únicos que o `gestor` vê), 1
reprovado, 1 em correção e os outros em revisão, alguns editados ou refeitos. Custa uma chamada por
relatório, e outra a cada correção ou reprovação refeita. Uma minuta que a barreira recusa duas
vezes fica de fora; rodar de novo tenta só as que faltam.

1. **Pedido no portal.** Em http://localhost:3000, abra Serviços, escolha um serviço e clique em
   "Fazer um pedido". Escreva com as suas palavras e anote o protocolo e o código que aparecem
   depois do envio.
2. **Acompanhar.** Em "Acompanhar pedido", com o protocolo e o código, o pedido aparece "Em
   análise" assim que o worker roda o agente, em segundos.
3. **Painel, como atendente.** Em http://localhost:3000/painel, o usuário é `atendente` e a senha
   é a `SENHA_DEMO`. A fila mostra quem espera há mais tempo primeiro. Na ficha, o cartão "O que
   o agente fez" mostra os passos dele ("Reproduzir" refaz a rodada) e, num pedido novo, os
   acompanha ao vivo. Estão ali também o texto, os anexos, quem pediu, a minuta do agente com as
   fontes e as verificações. O atendente pode pedir complementação, mas não aprova. O botão "Dúvidas", no canto de toda tela do painel, abre o
   assistente de consulta: responde dúvidas de regra e procedimento com os documentos do acervo e
   não vê pedidos.
4. **Painel, como analista.** Saia e entre como `analista_beneficios` (ou como `coringa`, que age
   como qualquer perfil). Na mesma ficha você pode editar a minuta e decidir: aprovar e enviar, devolver
   para correção (o agente refaz com a sua observação), pedir complementação ou reprovar. Se você
   editou, quem aprova é outra conta: `analista_beneficios_2`, com a mesma senha.
5. **Resposta.** Depois de aprovar, volte ao acompanhamento do passo 2: a resposta aparece com as
   fontes.
6. **Área do segurado.** Em "Área do segurado", entre com um CPF impresso pelo `segurados_demo` e a
   `SENHA_DEMO`. Faça um pedido. Ele aparece em "Meus pedidos" sem precisar do código.
   Quando houver resposta, ouça e avalie o atendimento.
7. **Dúvidas e simulador.** Em "Dúvidas", ou no botão "Tire suas dúvidas" do canto de qualquer
   página, pergunte o que quiser ao chatbot; as sugestões mudam com a página, e uma pergunta sobre
   um pedido abre a consulta por protocolo. Em "Simulador", informe nascimento, ingresso no serviço
   público e contribuição anterior para ver quando cada regra de aposentadoria se cumpre.
8. **Acervo.** Entre como `curador_acervo` para ver os 53 documentos, o estado de cada um no
   índice e o que dá para fazer com eles.

9. **Dashboard.** Entre como `gestor` (ou `coringa`) e abra
   "Dashboard", na seção Gestão do menu: cartões de solicitações e de atendimento na Visão geral;
   solicitações por serviço e situação, mês a mês e tempo até a resposta contra o prazo da Carta;
   atendimentos por canal e assunto, satisfação, canal digital e qualidade dos dados. Os filtros
   de período, serviço, situação, assunto e desfecho recortam cada um o seu tema. Em Origem, "Pedidos da
   plataforma" troca o histórico sintético pelos pedidos feitos aqui, com até um minuto de atraso.
   Ele lê só a `gold`. A subida do compose já carrega 24 meses de atendimentos e de solicitações sintéticos
   (`python -m plataforma.geradores semear`), com uma fração defeituosa de propósito para o
   quadro de qualidade. Outro arquivo JSONL no formato de
   `backend/src/plataforma/contratos/atendimento.py` (ou `registro_solicitacao.py`) entra por
   `python -m plataforma.camadas carregar atendimentos <arquivo>` (ou `solicitacoes`) e depois
   `refinar` do mesmo conjunto. O mesmo refino roda no Apache Spark, num cluster simulado
   (um mestre e dois trabalhadores): `docker compose --profile spark up -d spark-mestre
   spark-trabalhador-1 spark-trabalhador-2`, depois `docker compose --profile spark run --rm spark
   python -m plataforma.camadas refinar rpps_segurados --motor spark`. A tela do cluster fica em
   http://localhost:8090; desligue com `docker compose --profile spark stop
   spark-mestre spark-trabalhador-1 spark-trabalhador-2` (sem os nomes, ele para o projeto inteiro).
   O Apache Hop roda a carga inteira em ordem (coletar, refinar no Spark e conferir):
   `docker compose --profile hop run --rm hop`. Outro conjunto vem de arquivo, numa pasta montada:
   `docker compose --profile hop run --rm -v "$PWD/pasta:/entrada:ro" hop
   --parameters=CONJUNTO=atendimentos,ARQUIVO=/entrada/arquivo.jsonl`. Etapa que falha para o fluxo
   com erro; corrija e rode de novo. No log, vale o `result=[true]` de cada etapa: o Hop marca como
   `ERROR` todo aviso do Spark. O Apache Beam refaz a agregação mensal a partir de Parquet e a
   confere com a `gold`: `docker compose --profile beam run --rm beam python agregar.py --executor
   spark` (ou `direct`). As imagens do Spark com o Hop e do Beam ocupam cerca de 13 GB.
10. **Auditoria.** Troque para Controle interno e abra a ficha de um pedido que o agente já
    processou: a "Trilha de auditoria" mostra cada execução (tentativa, tempo, modelo, versão do
    prompt, tokens, custo, fontes, erro e hash da entrada e da saída) e as decisões da equipe,
    com a conta de quem decidiu.

11. **Relatório gerencial.** Troque para Gestão estratégica e abra "Relatórios". "Gerar relatório"
    pede o recorte e chama o modelo (até dois minutos; custa chamadas pagas). A ficha mostra o
    texto, os alertas da conferência e os 10 quadros que o modelo recebeu, com gráfico e tabela;
    na barra do rodapé, aprovar, pedir correção ou reprovar. Como Gestão, só os aprovados aparecem.

## Onde mexer

| Quero mexer em… | Onde |
|---|---|
| Uma tela do site ou da área do segurado | `frontend/app/(publico)/`, com Tailwind |
| Uma tela do painel | `frontend/app/(painel)/`, com MUI |
| Uma rota da API | `backend/src/plataforma/api/rotas/`; a regra fica em `aplicacao/` |
| O que o agente faz ou diz | `backend/src/plataforma/agente/` e `dominio/mtprev/prompts/` |
| O que o agente não pode dizer | `backend/src/plataforma/nucleo/barreira.py` |
| Os estados de um pedido | `backend/src/plataforma/nucleo/estados.py` |
| Serviços, documentos exigidos e regras de aposentadoria | `dominio/mtprev/servicos/` e `dominio/mtprev/regras/` |
| Documentos do acervo | `dominio/mtprev/acervo/manifesto.yaml` e `curadoria.yaml` |
| Dados do dashboard | `backend/src/plataforma/camadas/` (bronze e silver) e `indicadores/` (gold) |
| Dados sintéticos (segurados, atendimentos, histórico de solicitações e casos com arquivos) | `dados/geradores/parametros.yaml` (números, com a fonte) e `backend/src/plataforma/geradores/`; `python -m plataforma.geradores casos` grava requerimentos preenchidos no volume de arquivos |
| A tela do dashboard | `dashboard/` (Streamlit; lê só a API) |
| O relatório gerencial | `backend/src/plataforma/relatorios/`; a tela, em `frontend/app/(painel)/painel/(area)/relatorios/` |
| O conjunto de avaliação com gabarito | `dados/avaliacao/`; formato em `agente/gabarito.py`, placar em `agente/placar.py` |

Cada pasta tem dono (`.github/CODEOWNERS`). Antes do primeiro PR, leia o `AGENTS.md`: ele traz
como verificar e o que nunca fazer.

Para ver o que falta na sua trilha:

```bash
gh issue list --label trilha-b
```

O PR que entrega um item leva `Closes #N` na descrição.

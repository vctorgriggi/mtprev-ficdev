# Arquitetura

Como o sistema funciona no código. As escolhas de ferramenta e as camadas de dados estão no
[plano do produto §6](planejamento/plano-do-produto.md#6-arquitetura); o agente, no
[quadro PEAS](agente.md); as regras de escrita do código, no [`AGENTS.md`](../AGENTS.md).

## Contêineres

| Contêiner | O que roda |
|---|---|
| `web` | Next.js: site público e área do segurado (Tailwind), painel interno (MUI). Só o servidor do Next chama a API. O navegador recebe HTML e envia server actions. |
| `api` | FastAPI: login do painel e da área do segurado, solicitações, revisão, chatbot do site e assistente do painel, simulador, catálogo de serviços, acervo, indicadores, relatório gerencial e trilha de auditoria. Aplica as migrações ao subir. |
| `worker` | arq sobre o Redis. Roda o agente num pedido, entrega a resposta aprovada, coleta e indexa um documento do acervo a pedido do painel e, a cada minuto, reenfileira o pedido parado e copia para as camadas os pedidos que mudaram. |
| `dashboard` | Streamlit, em `/painel/dashboard`: os indicadores da `gold`, só leitura. É cliente da API como o `web`, com o token do cookie do painel. |
| `postgres` | PostgreSQL com pgvector: base operacional, índice do acervo e os schemas `bronze`, `silver` e `gold`. |
| `redis` | Fila do worker, cota do chatbot e a memória do canal WhatsApp (sempre com prazo). |
| `evolution` | Evolution API com Postgres próprio, sem porta publicada (no `compose.yaml`, só no profile `whatsapp`): liga um número de WhatsApp à API pelo webhook ([contrato](contratos/whatsapp.md)). |
| `spark-mestre`, `spark-trabalhador-1` e `-2`, `spark` | Só no profile `spark`: cluster Apache Spark simulado numa máquina, e o driver que roda o refino bronze → silver nele (`camadas/spark.py`). A tela do mestre fica em `127.0.0.1:8090`. Mesma imagem do backend, com Java e PySpark (`backend/Dockerfile.spark`). |
| `hop` | Só no profile `hop`, sob demanda e sem porta: Apache Hop com o workflow `infra/hop/projeto/carga.hwf`, que coleta ou carrega, refina e confere, nesta ordem. Cada etapa é um comando de `plataforma.camadas`. Imagem do Spark com o Hop dentro. |
| `beam` | Só no profile `beam`, sob demanda: agregação mensal dos atendimentos em Apache Beam (`beam/agregar.py`), conferida com a `gold`. Dependências separadas das do backend. |
| volume `arquivos` | Anexos dos pedidos, guardados pelo sha256, e os arquivos do acervo. |
| volume `camadas` | O Parquet que o Beam lê e grava. Ninguém mais o lê; pode ser apagado. |

## Fronteiras de confiança

- **Navegador e API.** O endereço da API nunca chega ao navegador; o token fica em cookie
  `httpOnly` do Next. Painel e área do segurado têm tabelas de sessão separadas. Token de um
  lado no outro dá 401, e pedido de outra pessoa dá 404.
- **CPF.** Só o login da área do segurado liga um pedido a uma pessoa. O site não
  pergunta o CPF de quem pede sem entrar; a API ainda aceita um (`cpf_informado`), que os pedidos
  de demonstração usam: o servidor o vê como não verificado, e ele não dá acesso a nada.
- **Modelo externo.** Recebe o texto do cidadão e o que a ingestão leu dos anexos sem CPF,
  e-mail, telefone nem números longos (`nucleo/minimizacao.py`); nomes não são mascarados. Também
  não recebe dado funcional do segurado. O texto e os arquivos originais ficam no banco e no
  volume, para o servidor. O OCR roda local (Tesseract) por padrão; o áudio vai inteiro à
  transcrição da OpenAI, e um `OCR_PROVEDOR` em nuvem manda a imagem do documento sem máscara.
- **Saída do modelo.** É proposta, nunca ação. A barreira (`nucleo/barreira.py`) confere que
  cada dado da minuta ou da resposta do chatbot está no que o solicitante escreveu ou no que as
  ferramentas devolveram. Barrada, a minuta não chega ao revisor e o chatbot responde com texto
  fixo.
- **Documento e pedido como dado.** O texto do acervo e o do cidadão entram no modelo como
  conteúdo, não como instrução. A barreira e a saída estruturada limitam o efeito de uma
  instrução maliciosa ao que já é verificável, e `python -m plataforma.agente.avaliacao` mede
  as perguntas de ataque.
- **Acervo na busca.** Só volta o trecho de documento que está no manifesto, está indexado com o
  modelo de embedding atual, não foi suspenso pelo curador e não está revogado nem com a vigência
  encerrada no manifesto.

## Fluxos

**Pedido.** O formulário (portal ou área do segurado) chama `POST /solicitacoes`. A API valida
e grava os anexos, abre o pedido como `recebida` com a chave de idempotência do formulário e
enfileira `processar:{protocolo}:{rodada}`. O pedido pode vir só em áudio, sem texto. O worker
passa o pedido a `em_processamento`, lê cada anexo (`ingestao/`: texto nativo do PDF, OCR das
páginas digitalizadas, DOCX, planilhas, JSON e transcrição de áudio, cada trecho com página, linha
ou seção) e roda o agente: máscara, modelo com ferramentas, barreira e dicionário de resposta. A
leitura fica em `extracoes_anexo`, pelo sha256 do arquivo, e as rodadas seguintes não a refazem. O pedido termina
em `aguardando_revisao`, ou em `erro_processamento` depois de três tentativas.

**Revisão e entrega.** O `analista_beneficios` aprova, reprova, devolve para correção ou pede
complementação. A complementação reabre o processamento, e a correção leva ao agente a minuta
anterior e o pedido do revisor. Quem reescreve a minuta não a aprova. Só `aprovada` enfileira a entrega, que o worker conclui em
`respondida`. O áudio da resposta é gerado na primeira vez que alguém o pede e fica em cache.

**Chatbot.** `POST /orientacao` passa pela cota por cliente e pelo teto diário, mascara a
pergunta e chama o orientador. Uma resposta barrada ganha uma segunda tentativa, com os
problemas apontados. Pergunta sobre um pedido abre a consulta por protocolo e código, e o
modelo nunca vê o pedido. Quem quer fazer um pedido recebe antes um guia do que separar, com
fonte; barrado, o guia sai da ficha do catálogo. Quem registra é a pessoa, em três passos na
conversa. A pergunta falada passa por `POST /orientacao/audio`, que só a transcreve
(`aplicacao/fala.py`): o texto segue como o escrito, e o áudio não é guardado.

**Assistente do painel.** `POST /orientacao/painel` passa pelo mesmo caminho do chatbot, com o
prompt `consultor.md` e textos fixos para o servidor. Exige login no painel, a cota conta por
conta, e o assistente não vê pedido nenhum.

**WhatsApp.** A Evolution chama `POST /canais/whatsapp` pela rede do Docker, com um segredo no
header; a rota só confere, descarta o que não é para atender e enfileira. O worker responde com o
mesmo orientador do chatbot (máscara, barreira, textos fixos), consulta pedido só com protocolo e
código e junta áudio e documento à complementação de um pedido que a espera. Fora disso, o áudio é
uma pergunta falada: o worker o transcreve, repete o que entendeu e responde. Não abre pedido nem
procura pedido pelo número. Depois da entrega, quem consultou o pedido pelo WhatsApp recebe um
aviso com o link do site ([contrato](contratos/whatsapp.md)).

**Relatório gerencial.** O `analista_gestao` gera o relatório com um recorte. A API calcula os 10
quadros na `gold`, congela-os no relatório e o modelo redige só a partir deles, sem ferramentas.
A barreira dos números (`relatorios/verificacao.py`) recusa número sem origem nos quadros, com
uma segunda chance; recusada de novo, nada é gravado. O analista edita, regera, aprova, reprova ou
pede correção (`relatorios/estados.py`), mas não aprova o que gerou ou editou. O `gestor` vê só o
aprovado. Aprovar um relatório não
aprova solicitação nenhuma.

**Auditoria.** Cada etapa do pedido e do relatório grava uma linha em `auditoria`, com etapa,
tentativa, tempo, modelo, versão do prompt, tokens, custo e hash da entrada e da saída; a decisão
de um servidor grava a dele com a conta de quem decidiu. As etapas estão no
[contrato](contratos/auditoria.md). O `auditor` lê a trilha na ficha do pedido.

**Acervo.** O catálogo e a curadoria ficam em `dominio/mtprev/acervo/`, revisados por PR. A
coleta e a indexação rodam pela linha de comando (`python -m plataforma.acervo`) ou pelo
painel do curador, que põe o pedido na fila do worker. O painel também suspende um documento
da busca sem apagar o índice.

## Falha e retomada

| Risco | O que segura |
|---|---|
| Formulário enviado duas vezes | Chave de idempotência gerada a cada visita; a segunda chamada devolve o pedido já aberto |
| Job duplicado na fila | Id do job com a rodada do pedido; reenfileirar a mesma rodada não cria outro |
| Fila fora do ar quando o pedido foi gravado | `varrer_parados`, a cada minuto, reenfileira o pedido parado há mais de 2 minutos |
| Duas decisões ao mesmo tempo | Trava otimista na solicitação (`versao_registro`); a segunda recebe 409 |
| Modelo fora do ar ou lento | Tempo limite por chamada, até 4 chamadas de ferramenta por execução e 3 tentativas com espera crescente; depois, `erro_processamento` e o botão Reprocessar |
| Anexo pesado (PDF digitalizado longo, áudio) | A leitura dos anexos tem 120 s por pedido (`PRAZO_INGESTAO_S`); o que não coube vai ao revisor como não lido, sem ir ao cache. O processamento inteiro tem 270 s, antes dos 300 s do job: estourado, vale a regra das tentativas, em vez de o pedido ficar preso em `em_processamento` |
| Leitura que falhou em parte (OCR que caiu numa página) | Vai ao revisor, mas não ao cache: a próxima rodada lê de novo |
| Duas ações no mesmo relatório (o duplo clique em regerar) | A linha do relatório fica travada até o commit; a segunda ação espera, vê a situação que a primeira deixou e recebe 409 se não couber mais |
| Pedido do acervo perdido | Um pedido por documento; passados 20 minutos sem conclusão, o painel aceita outro |

## O que não existe

- Pedido novo pelo WhatsApp: o canal orienta, consulta e complementa, mas o pedido se abre no
  site ([limitações do canal](../backend/src/plataforma/canais/whatsapp/README.md#limitações-conhecidas)).
- Pedido da plataforma no relatório gerencial: pelo painel, ele comenta só o histórico sintético
  ([limitações](entrega/relatorio-tecnico.md#5-limitações)). O dashboard mostra os dois.

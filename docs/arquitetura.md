# Arquitetura

Como o sistema funciona no código. As escolhas de ferramenta e as camadas de dados estão no
[plano do produto §6](planejamento/plano-do-produto.md#6-arquitetura); o agente, no
[quadro PEAS](agente.md); as regras de escrita do código, no [`AGENTS.md`](../AGENTS.md).

## Contêineres

| Contêiner | O que roda |
|---|---|
| `web` | Next.js: site público e área do segurado (Tailwind), painel interno (MUI). Só o servidor do Next chama a API. O navegador recebe HTML e envia server actions. |
| `api` | FastAPI: login do painel e da área do segurado, solicitações, revisão, chatbot, simulador, catálogo de serviços e acervo. Aplica as migrações ao subir. |
| `worker` | arq sobre o Redis. Roda o agente num pedido, entrega a resposta aprovada, coleta e indexa um documento do acervo a pedido do painel e, a cada minuto, reenfileira o pedido parado. |
| `postgres` | PostgreSQL com pgvector: base operacional, índice do acervo e os schemas `bronze`, `silver` e `gold`. |
| `redis` | Fila do worker e cota do chatbot. |
| volume `arquivos` | Anexos dos pedidos, guardados pelo sha256, e os arquivos do acervo. |

## Fronteiras de confiança

- **Navegador e API.** O endereço da API nunca chega ao navegador; o token fica em cookie
  `httpOnly` do Next. Painel e área do segurado têm tabelas de sessão separadas. Token de um
  lado no outro dá 401, e pedido de outra pessoa dá 404.
- **CPF.** Só o login da área do segurado liga um pedido a uma pessoa. O CPF digitado no portal
  fica em `cpf_informado`, para o servidor localizar o cadastro, e não dá acesso a nada.
- **Modelo externo.** Recebe o texto do cidadão sem CPF, e-mail, telefone nem números longos
  (`nucleo/minimizacao.py`). Também não recebe dado funcional do segurado. O texto original
  fica no banco, para o servidor.
- **Saída do modelo.** É proposta, nunca ação. A barreira (`nucleo/barreira.py`) confere que
  cada dado da minuta ou da resposta do chatbot está no que o solicitante escreveu ou no que as
  ferramentas devolveram. Barrada, a minuta não chega ao revisor e o chatbot responde com texto
  fixo.
- **Documento e pedido como dado.** O texto do acervo e o do cidadão entram no modelo como
  conteúdo, não como instrução. A barreira e a saída estruturada limitam o efeito de uma
  instrução maliciosa ao que já é verificável, e `python -m plataforma.agente.avaliacao` mede
  as perguntas de ataque.
- **Acervo na busca.** Só volta o trecho de documento que está no manifesto, está indexado com o
  modelo de embedding atual e não foi suspenso pelo curador.

## Fluxos

**Pedido.** O formulário (portal ou área do segurado) chama `POST /solicitacoes`. A API valida
e grava os anexos, abre o pedido como `recebida` com a chave de idempotência do formulário e
enfileira `processar:{protocolo}:{rodada}`. O worker passa o pedido a `em_processamento` e roda
o agente: máscara, modelo com ferramentas, barreira e dicionário de resposta. O pedido termina
em `aguardando_revisao`, ou em `erro_processamento` depois de três tentativas.

**Revisão e entrega.** O `analista_beneficios` aprova, reprova, devolve para correção ou pede
complementação. A complementação reabre o processamento, e a correção leva ao agente a minuta
anterior e o pedido do revisor. Só `aprovada` enfileira a entrega, que o worker conclui em
`respondida`. O áudio da resposta é gerado na primeira vez que alguém o pede e fica em cache.

**Chatbot.** `POST /orientacao` passa pela cota por cliente e pelo teto diário, mascara a
pergunta e chama o orientador. Uma resposta barrada ganha uma segunda tentativa, com os
problemas apontados. Pergunta sobre um pedido abre a consulta por protocolo e código, e o
modelo nunca vê o pedido.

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
| Pedido do acervo perdido | Um pedido por documento; passados 20 minutos sem conclusão, o painel aceita outro |

## O que ainda não existe

Depende de outras trilhas ([divisão](planejamento/divisao-de-tarefas.md)):

- extração do conteúdo dos anexos, OCR e transcrição de áudio (B). Hoje o agente sabe quantos
  anexos chegaram, mas não o que dizem;
- registro de auditoria por execução, com ferramentas, tempos e custos (C);
- indicadores na `gold`, dashboard e relatório gerencial (C, com as telas da A);
- canal WhatsApp (C).

import type { Etapa, Situacao } from '@/features/solicitacoes/tipos';

/** Conteúdo da página "Por dentro": peças, fluxos, estados e casos da feira. Texto fixo, sem
 * API. A tabela de transições espelha `backend/src/plataforma/nucleo/estados.py`; mudou lá,
 * mude aqui. */

export type Ponto = readonly [number, number];

export type IdNo =
  | 'cid'
  | 'serv'
  | 'zap'
  | 'caddy'
  | 'web'
  | 'dash'
  | 'evo'
  | 'n8n'
  | 'api'
  | 'worker'
  | 'dados'
  | 'pg'
  | 'redis'
  | 'vol'
  | 'openai';

export type Peca = {
  x: number;
  y: number;
  w: number;
  h: number;
  titulo: string;
  sub?: string;
  versao?: string;
  texto: string;
  pessoa?: boolean;
  grupo?: boolean;
};

export const PECAS: Record<IdNo, Peca> = {
  cid: {
    x: 10,
    y: 30,
    w: 150,
    h: 56,
    titulo: 'Cidadão',
    sub: 'navegador',
    pessoa: true,
    texto:
      'Usa o site público sem login, ou a área do segurado com CPF e senha. Faz pedidos, pergunta ao chatbot e acompanha por protocolo e código.',
  },
  serv: {
    x: 10,
    y: 140,
    w: 150,
    h: 56,
    titulo: 'Servidor',
    sub: 'painel, por perfil',
    pessoa: true,
    texto:
      'Atendente, analista de benefícios, analista de gestão, gestor, curador do acervo, auditor e admin. Cada perfil vê só a sua parte; a conta coringa é a exceção da apresentação.',
  },
  zap: {
    x: 10,
    y: 420,
    w: 150,
    h: 56,
    titulo: 'Cidadão',
    sub: 'WhatsApp',
    pessoa: true,
    texto:
      'Pergunta por texto ou áudio, consulta um pedido com protocolo e código e manda o que falta para um pedido que espera complementação. Pedido novo se abre no site.',
  },
  caddy: {
    x: 215,
    y: 30,
    w: 130,
    h: 166,
    titulo: 'Caddy',
    sub: 'HTTPS e senha',
    versao: 'caddy 2.11',
    texto:
      'Único contêiner com porta publicada no servidor. Emite o certificado, pede a senha do protótipo e reescreve o X-Forwarded-For, de que dependem as cotas. /painel/dashboard vai ao Streamlit; o resto, ao Next.',
  },
  web: {
    x: 425,
    y: 30,
    w: 150,
    h: 56,
    titulo: 'web',
    sub: 'Next.js · React',
    versao:
      'Next 16.5.1 · React 19.3.1 · Tailwind 4.3.3 no site · MUI 9.6.0 no painel',
    texto:
      'Site público, área do segurado e este painel. Só o servidor do Next fala com a API, com o token em cookie httpOnly; o navegador recebe HTML e envia server actions.',
  },
  dash: {
    x: 425,
    y: 140,
    w: 150,
    h: 56,
    titulo: 'dashboard',
    sub: 'Streamlit',
    versao: 'Streamlit 1.68 ou mais novo',
    texto:
      'Indicadores do RF07, só leitura. Recebe o cookie do painel por estar debaixo de /painel e chama a API com ele; quem decide o perfil é a API.',
  },
  evo: {
    x: 215,
    y: 420,
    w: 130,
    h: 56,
    titulo: 'Evolution API',
    sub: 'v2.3.8',
    versao: 'evoapicloud/evolution-api v2.3.8, com Postgres próprio',
    texto:
      'Liga um número de WhatsApp à plataforma. API não oficial, aceita por ser só para a demonstração. Sem porta publicada.',
  },
  n8n: {
    x: 425,
    y: 420,
    w: 150,
    h: 56,
    titulo: 'n8n',
    sub: 'só entrega mensagens',
    versao: 'n8nio/n8n 3.6.4, em projeto Docker separado',
    texto:
      'Fica entre a Evolution e a API nos dois sentidos. Não alcança o banco nem o Redis: as regras ficam no código, onde há testes. Fora do ar, o envio vai direto à Evolution.',
  },
  api: {
    x: 625,
    y: 70,
    w: 150,
    h: 80,
    titulo: 'api',
    sub: 'FastAPI · Python 3.14',
    versao: 'FastAPI · Pydantic 2 · SQLAlchemy 2.1 · Alembic',
    texto:
      'Login, solicitações, revisão, chatbot, simulador, catálogo, acervo, indicadores, relatório e auditoria. Aplica as migrações ao subir. Toda mudança de situação passa por aplicacao.solicitacoes.transicionar.',
  },
  worker: {
    x: 625,
    y: 290,
    w: 150,
    h: 80,
    titulo: 'worker',
    sub: 'arq · agente Agno',
    versao:
      'arq · Agno · Tesseract, pypdf, pdfplumber, PyMuPDF, python-docx, pandas',
    texto:
      'Lê os anexos, roda o agente, entrega a resposta aprovada, atende o WhatsApp e indexa o acervo. A cada minuto reenfileira pedido parado. Três tentativas por job e 270 s de processamento.',
  },
  dados: {
    x: 830,
    y: 20,
    w: 160,
    h: 300,
    titulo: 'Dados',
    grupo: true,
    texto: 'Três lugares, todos na rede interna do Docker.',
  },
  pg: {
    x: 845,
    y: 52,
    w: 130,
    h: 74,
    titulo: 'Postgres 18',
    sub: 'pgvector',
    versao: 'pgvector/pgvector 1.0.0-pg18',
    texto:
      'Base operacional (pedidos, histórico, dicionários versionados, auditoria), índice vetorial do acervo e as camadas bronze, silver e gold do dashboard e do relatório.',
  },
  redis: {
    x: 845,
    y: 136,
    w: 130,
    h: 74,
    titulo: 'Redis 8.8',
    sub: 'fila e cotas',
    versao: 'redis 8.8-alpine',
    texto:
      'Fila de jobs do worker, cotas por cliente e teto diário do chatbot e do pedido, e a memória curta do WhatsApp, sempre com prazo.',
  },
  vol: {
    x: 845,
    y: 220,
    w: 130,
    h: 74,
    titulo: 'arquivos',
    sub: 'volume Docker',
    versao: 'endereçado por sha256',
    texto:
      'Os anexos originais, preservados como chegaram, e os arquivos do acervo. O mesmo arquivo enviado duas vezes é guardado uma vez.',
  },
  openai: {
    x: 830,
    y: 400,
    w: 160,
    h: 70,
    titulo: 'OpenAI',
    sub: 'modelo, embeddings, voz',
    versao:
      'gpt-6-luna · text-embedding-3-large · gpt-4o-mini-transcribe · gpt-4o-mini-tts',
    texto:
      'Recebe o texto já mascarado: sem CPF, e-mail, telefone nem números longos. Nomes não são mascarados, e o áudio vai inteiro à transcrição. A conversa não fica guardada lá.',
  },
};

/** Ordem de desenho: o grupo primeiro, para as caixas de dentro ficarem por cima. */
export const ORDEM_DAS_PECAS: readonly IdNo[] = [
  'dados',
  ...(Object.keys(PECAS) as IdNo[]).filter((id) => id !== 'dados'),
];

export type IdLigacao =
  | 'e1'
  | 'e2'
  | 'e3'
  | 'e4'
  | 'e5'
  | 'e6'
  | 'ad'
  | 'ao'
  | 'wd'
  | 'wo'
  | 'ze'
  | 'en'
  | 'na'
  | 'wn';

export type Ligacao = {
  id: IdLigacao;
  pontos: readonly Ponto[];
  rotulo: string;
  rotuloEm: Ponto;
  ancora?: 'start' | 'middle' | 'end';
  duasMaos?: boolean;
};

export const LIGACOES: readonly Ligacao[] = [
  {
    id: 'e1',
    pontos: [
      [160, 58],
      [215, 58],
    ],
    rotulo: 'HTTPS',
    rotuloEm: [187, 50],
  },
  {
    id: 'e2',
    pontos: [
      [160, 168],
      [215, 168],
    ],
    rotulo: 'HTTPS',
    rotuloEm: [187, 160],
  },
  {
    id: 'e3',
    pontos: [
      [345, 58],
      [425, 58],
    ],
    rotulo: 'site e painel',
    rotuloEm: [385, 50],
  },
  {
    id: 'e4',
    pontos: [
      [345, 168],
      [425, 168],
    ],
    rotulo: 'dashboard',
    rotuloEm: [385, 184],
  },
  {
    id: 'e5',
    pontos: [
      [575, 52],
      [595, 52],
      [595, 95],
      [625, 95],
    ],
    rotulo: 'REST com token',
    rotuloEm: [700, 62],
  },
  {
    id: 'e6',
    pontos: [
      [575, 168],
      [595, 168],
      [595, 115],
      [625, 115],
    ],
    rotulo: 'GET /indicadores',
    rotuloEm: [585, 188],
    ancora: 'start',
  },
  {
    id: 'ad',
    pontos: [
      [775, 110],
      [830, 110],
    ],
    rotulo: 'SQL, fila',
    rotuloEm: [802, 102],
  },
  {
    id: 'ao',
    pontos: [
      [775, 140],
      [805, 140],
      [805, 432],
      [830, 432],
    ],
    rotulo: 'chatbot, voz',
    rotuloEm: [798, 390],
    ancora: 'end',
  },
  {
    id: 'wd',
    pontos: [
      [775, 305],
      [830, 305],
    ],
    rotulo: 'lê e grava',
    rotuloEm: [802, 297],
  },
  {
    id: 'wo',
    pontos: [
      [775, 352],
      [790, 352],
      [790, 452],
      [830, 452],
    ],
    rotulo: 'agente, áudio',
    rotuloEm: [784, 474],
    ancora: 'end',
  },
  {
    id: 'ze',
    pontos: [
      [160, 448],
      [215, 448],
    ],
    rotulo: 'mensagem',
    rotuloEm: [187, 440],
  },
  {
    id: 'en',
    pontos: [
      [345, 448],
      [425, 448],
    ],
    rotulo: 'webhook',
    rotuloEm: [385, 440],
    duasMaos: true,
  },
  {
    id: 'na',
    pontos: [
      [575, 430],
      [610, 430],
      [610, 135],
      [625, 135],
    ],
    rotulo: 'POST /canais/whatsapp',
    rotuloEm: [616, 250],
    ancora: 'start',
  },
  {
    id: 'wn',
    pontos: [
      [660, 370],
      [660, 465],
      [575, 465],
    ],
    rotulo: 'resposta',
    rotuloEm: [668, 410],
    ancora: 'start',
  },
];

export type PassoDoFluxo = {
  ligacoes: readonly IdLigacao[];
  pecas: readonly IdNo[];
  quem: string;
  texto: string;
};

export type Fluxo = {
  id: string;
  titulo: string;
  passos: readonly PassoDoFluxo[];
};

export const FLUXOS: readonly Fluxo[] = [
  {
    id: 'pedido',
    titulo: 'Pedido pelo site',
    passos: [
      {
        ligacoes: ['e1'],
        pecas: ['cid', 'caddy'],
        quem: 'Cidadão',
        texto:
          'Escreve o pedido com as próprias palavras, ou grava um áudio, e anexa arquivos. O Caddy pede a senha do protótipo.',
      },
      {
        ligacoes: ['e3'],
        pecas: ['web'],
        quem: 'Next',
        texto:
          'O formulário vai por server action; o navegador nunca vê o endereço da API.',
      },
      {
        ligacoes: ['e5'],
        pecas: ['api'],
        quem: 'API',
        texto:
          'POST /solicitacoes confere a cota, valida cada anexo (todos aceitos ou nenhum) e abre o pedido como recebida, com protocolo e código.',
      },
      {
        ligacoes: ['ad'],
        pecas: ['pg', 'redis', 'vol'],
        quem: 'API',
        texto:
          'Grava o pedido no Postgres e os originais no volume, pelo sha256, e põe o job na fila do Redis.',
      },
      {
        ligacoes: ['wd'],
        pecas: ['worker', 'redis', 'vol'],
        quem: 'Worker',
        texto:
          'Pega o job, passa a em processamento e lê os anexos: texto do PDF, OCR local, DOCX, planilha, JSON. A leitura fica em cache pelo sha256.',
      },
      {
        ligacoes: ['wo'],
        pecas: ['worker', 'openai'],
        quem: 'Worker e OpenAI',
        texto:
          'O áudio vai à transcrição. O agente recebe o texto mascarado, chama até 4 ferramentas (serviço, acervo, documentação) e propõe o dicionário de resposta.',
      },
      {
        ligacoes: [],
        pecas: ['worker'],
        quem: 'Código',
        texto:
          'A barreira confere cada número com unidade, citação, e-mail e endereço contra o pedido e o que as ferramentas devolveram. Barrada, a minuta não chega ao revisor.',
      },
      {
        ligacoes: ['wd'],
        pecas: ['worker', 'pg'],
        quem: 'Worker',
        texto:
          'Grava o dicionário na versão 1 e passa o pedido a aguardando revisão.',
      },
      {
        ligacoes: ['e2', 'e3', 'e5'],
        pecas: ['serv', 'caddy', 'web', 'api'],
        quem: 'Analista de benefícios',
        texto:
          'Abre a ficha no painel, confere fontes e verificações, edita se quiser e aprova.',
      },
      {
        ligacoes: ['wd', 'wn', 'en'],
        pecas: ['worker', 'n8n', 'evo'],
        quem: 'Worker',
        texto:
          'Entrega: aprovada vira respondida. Se o cidadão deixou o celular, o aviso sai pelo n8n e pela Evolution.',
      },
      {
        ligacoes: ['e3', 'e1'],
        pecas: ['cid'],
        quem: 'Cidadão',
        texto:
          'Vê a resposta e as fontes em Acompanhar pedido, ou ouve em voz na área do segurado.',
      },
    ],
  },
  {
    id: 'chatbot',
    titulo: 'Chatbot do site',
    passos: [
      {
        ligacoes: ['e1', 'e3'],
        pecas: ['cid', 'caddy', 'web'],
        quem: 'Cidadão',
        texto:
          'Pergunta escrevendo ou pelo botão Falar, em qualquer página do site.',
      },
      {
        ligacoes: ['e5'],
        pecas: ['api'],
        quem: 'API',
        texto:
          'POST /orientacao passa pela cota por cliente e pelo teto diário e mascara a pergunta. A fala passa antes por /orientacao/audio, que só transcreve.',
      },
      {
        ligacoes: ['ad'],
        pecas: ['pg', 'redis'],
        quem: 'API',
        texto:
          'buscar_acervo traz os 5 trechos mais próximos no pgvector, só de documento indexado, vigente e não suspenso pelo curador.',
      },
      {
        ligacoes: ['ao'],
        pecas: ['openai'],
        quem: 'API e OpenAI',
        texto:
          'O orientador redige com fonte. A barreira recusa decisão sobre o caso de quem pergunta, dado sem origem e mais de 180 palavras, com uma segunda chance.',
      },
      {
        ligacoes: ['e5', 'e3', 'e1'],
        pecas: ['cid'],
        quem: 'Cidadão',
        texto:
          'Recebe a resposta com o trecho citado; barrada de novo, um texto fixo. Pergunta sobre um pedido abre a consulta por protocolo e código.',
      },
    ],
  },
  {
    id: 'whatsapp',
    titulo: 'WhatsApp',
    passos: [
      {
        ligacoes: ['ze'],
        pecas: ['zap', 'evo'],
        quem: 'Cidadão',
        texto: 'Manda texto ou áudio para o número do protótipo.',
      },
      {
        ligacoes: ['en'],
        pecas: ['n8n'],
        quem: 'Evolution e n8n',
        texto: 'A Evolution chama o webhook do n8n, que só repassa.',
      },
      {
        ligacoes: ['na'],
        pecas: ['api'],
        quem: 'API',
        texto:
          'POST /canais/whatsapp confere o segredo, descarta o que não é para atender e enfileira.',
      },
      {
        ligacoes: ['ad', 'wd'],
        pecas: ['worker', 'redis'],
        quem: 'Worker',
        texto:
          'Atende com o mesmo orientador do site: máscara, barreira e textos fixos.',
      },
      {
        ligacoes: ['wo'],
        pecas: ['openai'],
        quem: 'Worker e OpenAI',
        texto: 'Áudio: transcreve, repete o que entendeu e responde.',
      },
      {
        ligacoes: ['wn', 'en', 'ze'],
        pecas: ['n8n', 'evo', 'zap'],
        quem: 'Worker e n8n',
        texto:
          'A resposta volta pelo n8n e pela Evolution. Pedido, só com protocolo e código; um áudio só vira anexo se há pedido conferido esperando complementação.',
      },
    ],
  },
  {
    id: 'gestao',
    titulo: 'Dashboard e relatório',
    passos: [
      {
        ligacoes: ['e2', 'e4'],
        pecas: ['serv', 'caddy', 'dash'],
        quem: 'Gestor',
        texto:
          'Abre /painel/dashboard; o Caddy manda ao Streamlit, que recebe o cookie do painel.',
      },
      {
        ligacoes: ['e6'],
        pecas: ['api'],
        quem: 'Streamlit',
        texto:
          'Lê /indicadores com o token. A API decide se o perfil pode ver.',
      },
      {
        ligacoes: ['ad'],
        pecas: ['pg'],
        quem: 'API',
        texto:
          'Os quadros saem só da camada gold: a bronze guarda o que chegou, a silver o que passou no contrato, a gold as views.',
      },
      {
        ligacoes: ['e2', 'e3', 'e5'],
        pecas: ['serv', 'web', 'api'],
        quem: 'Analista de gestão',
        texto:
          'Gera o relatório com um recorte. A API calcula e congela os 10 quadros.',
      },
      {
        ligacoes: ['ao'],
        pecas: ['openai'],
        quem: 'API e OpenAI',
        texto:
          'O modelo redige só a partir dos quadros, sem ferramentas. A barreira dos números recusa número sem origem, com uma segunda chance.',
      },
      {
        ligacoes: ['e5'],
        pecas: ['api', 'pg'],
        quem: 'Outro analista de gestão',
        texto:
          'Quem gerou ou editou não aprova. Aprovado, o gestor passa a ver. Aprovar relatório não aprova pedido nenhum.',
      },
    ],
  },
];

export const PILHA: readonly {
  grupo: string;
  itens: readonly (readonly [string, string])[];
}[] = [
  {
    grupo: 'Site e painel',
    itens: [
      ['Next.js 16.5.1', 'App Router e server actions'],
      ['React 19.3.1', ''],
      ['Tailwind 4.3.3', 'só no site público'],
      ['MUI 9.6.0', 'só no painel'],
      ['Vitest 5.1.2', 'testes da lógica do front'],
    ],
  },
  {
    grupo: 'API e worker',
    itens: [
      ['Python 3.14', 'ruff, mypy strict, pytest contra Postgres real'],
      [
        'FastAPI',
        'os contratos Pydantic geram o openapi.json e os tipos do front',
      ],
      ['SQLAlchemy 2.1 e Alembic', 'migrações aplicadas na subida'],
      ['arq', 'fila de jobs sobre o Redis'],
    ],
  },
  {
    grupo: 'IA',
    itens: [
      ['Agno', 'agente com ferramentas e saída estruturada'],
      ['gpt-6-luna', 'modelo padrão do agente e do chatbot'],
      ['text-embedding-3-large', 'índice do acervo'],
      ['gpt-4o-mini-transcribe', 'áudio do pedido e da pergunta'],
      ['gpt-4o-mini-tts', 'resposta em voz'],
    ],
  },
  {
    grupo: 'Leitura de anexos',
    itens: [
      ['pypdf, pdfplumber, PyMuPDF', 'texto e tabelas de PDF'],
      ['Tesseract', 'OCR local por padrão'],
      ['python-docx, pandas, openpyxl', 'DOCX, XLSX e CSV'],
      ['OpenCV, pdf2image', 'preparo das páginas digitalizadas'],
    ],
  },
  {
    grupo: 'Dados',
    itens: [
      ['PostgreSQL 18 com pgvector', 'operacional, vetores e camadas'],
      ['Redis 8.8', 'fila, cotas e memória do WhatsApp'],
      ['Streamlit', 'dashboard do RF07'],
    ],
  },
  {
    grupo: 'Infra e canais',
    itens: [
      ['Docker Compose', 'um arquivo para dev, outro para o servidor'],
      ['Caddy 2.11', 'HTTPS e senha na frente de tudo'],
      ['Evolution API v2.3.8', 'WhatsApp'],
      ['n8n 3.6.4', 'entrega das mensagens'],
    ],
  },
  {
    grupo: 'Da disciplina, sob demanda',
    itens: [
      ['Apache Spark', 'refino bronze → silver num cluster simulado'],
      ['Apache Hop', 'workflow de carga'],
      ['Apache Beam', 'agregação mensal conferida com a gold'],
    ],
  },
];

/* ---------- Percurso ---------- */

export const ETAPA_DA_SITUACAO: Record<Situacao, Etapa> = {
  recebida: 'protocolado',
  em_processamento: 'em_analise',
  aguardando_revisao: 'em_analise',
  em_correcao: 'em_analise',
  reprovada: 'em_analise',
  erro_processamento: 'em_analise',
  aprovada: 'em_analise',
  aguardando_complementacao: 'aguardando_complementacao',
  respondida: 'respondido',
};

export const CAIXA_DA_SITUACAO: Record<
  Situacao,
  { x: number; y: number; w: number }
> = {
  recebida: { x: 20, y: 160, w: 150 },
  em_processamento: { x: 215, y: 160, w: 150 },
  aguardando_revisao: { x: 440, y: 160, w: 150 },
  aprovada: { x: 665, y: 160, w: 150 },
  respondida: { x: 840, y: 160, w: 140 },
  erro_processamento: { x: 215, y: 40, w: 150 },
  reprovada: { x: 440, y: 40, w: 150 },
  aguardando_complementacao: { x: 300, y: 280, w: 150 },
  em_correcao: { x: 300, y: 350, w: 150 },
};

export const ALTURA_DA_SITUACAO = 52;

export type Transicao = {
  de: Situacao;
  para: Situacao;
  rotulo: string;
  pontos: readonly Ponto[];
  rotuloEm: Ponto;
  ancora?: 'start' | 'middle' | 'end';
};

/** Só as transições que algum código percorre; a tabela do backend tem mais uma, do agente para
 * aguardando complementação, que nenhum código usa. */
export const TRANSICOES: readonly Transicao[] = [
  {
    de: 'recebida',
    para: 'em_processamento',
    rotulo: 'worker',
    pontos: [
      [170, 186],
      [215, 186],
    ],
    rotuloEm: [192, 179],
  },
  {
    de: 'recebida',
    para: 'erro_processamento',
    rotulo: 'falha',
    pontos: [
      [95, 160],
      [95, 66],
      [215, 66],
    ],
    rotuloEm: [155, 59],
  },
  {
    de: 'em_processamento',
    para: 'aguardando_revisao',
    rotulo: 'agente propõe',
    pontos: [
      [365, 186],
      [440, 186],
    ],
    rotuloEm: [402, 179],
  },
  {
    de: 'em_processamento',
    para: 'erro_processamento',
    rotulo: '3 tentativas',
    pontos: [
      [270, 160],
      [270, 92],
    ],
    rotuloEm: [264, 130],
    ancora: 'end',
  },
  {
    de: 'erro_processamento',
    para: 'em_processamento',
    rotulo: 'Reprocessar',
    pontos: [
      [310, 92],
      [310, 160],
    ],
    rotuloEm: [316, 130],
    ancora: 'start',
  },
  {
    de: 'aguardando_complementacao',
    para: 'em_processamento',
    rotulo: 'cidadão responde',
    pontos: [
      [300, 306],
      [260, 306],
      [260, 212],
    ],
    rotuloEm: [254, 263],
    ancora: 'end',
  },
  {
    de: 'aguardando_revisao',
    para: 'aprovada',
    rotulo: 'aprova',
    pontos: [
      [590, 186],
      [665, 186],
    ],
    rotuloEm: [627, 179],
  },
  {
    de: 'aguardando_revisao',
    para: 'reprovada',
    rotulo: 'reprova',
    pontos: [
      [495, 160],
      [495, 92],
    ],
    rotuloEm: [501, 130],
    ancora: 'start',
  },
  {
    de: 'aguardando_revisao',
    para: 'em_correcao',
    rotulo: 'devolve',
    pontos: [
      [550, 212],
      [550, 376],
      [450, 376],
    ],
    rotuloEm: [500, 369],
  },
  {
    de: 'aguardando_revisao',
    para: 'aguardando_complementacao',
    rotulo: 'pede o que falta',
    pontos: [
      [480, 212],
      [480, 306],
      [450, 306],
    ],
    rotuloEm: [474, 263],
    ancora: 'end',
  },
  {
    de: 'reprovada',
    para: 'aguardando_revisao',
    rotulo: 'sistema',
    pontos: [
      [555, 92],
      [555, 160],
    ],
    rotuloEm: [561, 130],
    ancora: 'start',
  },
  {
    de: 'em_correcao',
    para: 'em_processamento',
    rotulo: 'agente refaz',
    pontos: [
      [300, 376],
      [230, 376],
      [230, 212],
    ],
    rotuloEm: [224, 298],
    ancora: 'end',
  },
  {
    de: 'aprovada',
    para: 'respondida',
    rotulo: 'entrega',
    pontos: [
      [815, 186],
      [840, 186],
    ],
    rotuloEm: [827, 152],
  },
];

export type PassoDoCenario = {
  situacao: Situacao;
  quem: string;
  texto: string;
};
export type Cenario = {
  id: string;
  titulo: string;
  resumo: string;
  passos: readonly PassoDoCenario[];
};

const INICIO: readonly PassoDoCenario[] = [
  {
    situacao: 'recebida',
    quem: 'Cidadão',
    texto:
      'Envia texto ou áudio, com anexos. Recebe protocolo e código de 8 letras; o banco guarda só o hash do código.',
  },
  {
    situacao: 'em_processamento',
    quem: 'Worker',
    texto:
      'Lê os anexos e roda o agente: até 4 ferramentas, barreira e dicionário de resposta.',
  },
  {
    situacao: 'aguardando_revisao',
    quem: 'Agente, conferido pelo código',
    texto:
      'O dicionário entra na fila com minuta, fontes, pendências e verificações. Minuta barrada chega sem texto, para o servidor escrever.',
  },
];
const APROVA: PassoDoCenario = {
  situacao: 'aprovada',
  quem: 'Analista de benefícios',
  texto:
    'Aprova a versão aberta na ficha. Se outra versão foi gravada no meio, recebe 409 e reabre.',
};
const ENTREGA: PassoDoCenario = {
  situacao: 'respondida',
  quem: 'Worker',
  texto:
    'Entrega: a resposta aparece em Acompanhar pedido, com as fontes. Com celular informado, o aviso vai pelo WhatsApp.',
};

export const CENARIOS: readonly Cenario[] = [
  {
    id: 'feliz',
    titulo: 'Caminho feliz',
    resumo: 'Cinco situações e uma decisão humana.',
    passos: [...INICIO, APROVA, ENTREGA],
  },
  {
    id: 'complementacao',
    titulo: 'Falta documento',
    resumo: 'O servidor pede, o cidadão responde, o agente refaz.',
    passos: [
      ...INICIO,
      {
        situacao: 'aguardando_complementacao',
        quem: 'Atendente ou analista',
        texto:
          'Pede complementação com justificativa e a lista do que falta. O cidadão vê "O que falta".',
      },
      {
        situacao: 'em_processamento',
        quem: 'Cidadão',
        texto:
          'Responde com texto e anexos. Abre uma rodada nova; o anexo já lido não é lido de novo.',
      },
      {
        situacao: 'aguardando_revisao',
        quem: 'Agente',
        texto: 'Nova versão do dicionário, com o que chegou.',
      },
      APROVA,
      ENTREGA,
    ],
  },
  {
    id: 'correcao',
    titulo: 'Correção da minuta',
    resumo: 'O analista devolve com uma observação.',
    passos: [
      ...INICIO,
      {
        situacao: 'em_correcao',
        quem: 'Analista de benefícios',
        texto: 'Devolve para correção; a observação é obrigatória.',
      },
      {
        situacao: 'em_processamento',
        quem: 'Agente',
        texto:
          'Recebe a minuta anterior e a observação do revisor, para não refazer a mesma.',
      },
      {
        situacao: 'aguardando_revisao',
        quem: 'Agente',
        texto: 'Nova versão na fila.',
      },
      APROVA,
      ENTREGA,
    ],
  },
  {
    id: 'reprovacao',
    titulo: 'Minuta reprovada',
    resumo: 'Reprovar descarta a minuta do agente, não o pedido.',
    passos: [
      ...INICIO,
      {
        situacao: 'reprovada',
        quem: 'Analista de benefícios',
        texto:
          'Reprova a minuta, com justificativa. Não é um indeferimento ao cidadão.',
      },
      {
        situacao: 'aguardando_revisao',
        quem: 'Sistema',
        texto:
          'Volta à fila numa versão sem minuta. O analista escreve a resposta.',
      },
      {
        situacao: 'aprovada',
        quem: 'Outro analista',
        texto:
          'Quem escreveu a minuta não a aprova: outra pessoa com o perfil decide.',
      },
      ENTREGA,
    ],
  },
  {
    id: 'falha',
    titulo: 'Falha técnica',
    resumo: 'Modelo fora do ar ou tempo estourado.',
    passos: [
      INICIO[0],
      INICIO[1],
      {
        situacao: 'erro_processamento',
        quem: 'Worker',
        texto:
          'Três tentativas, com espera de 15 s e 30 s. Depois, erro de processamento, com o estado preservado.',
      },
      {
        situacao: 'em_processamento',
        quem: 'Atendente ou analista',
        texto:
          'Clica em Reprocessar. O mesmo pedido volta à fila, sem duplicar.',
      },
      {
        situacao: 'aguardando_revisao',
        quem: 'Agente',
        texto: 'Segue como no caminho feliz.',
      },
      APROVA,
      ENTREGA,
    ],
  },
];

export const REGRAS: readonly (readonly [string, string])[] = [
  [
    'Só o analista libera',
    'Aprovar, reprovar e devolver para correção são do analista de benefícios. O atendente só pede complementação e reprocessa. A conta coringa da apresentação passa em toda checagem.',
  ],
  [
    'Toda mudança deixa rastro',
    'Cada transição grava quem, com que perfil, quando e por quê. Reprovar, devolver e pedir complementação exigem justificativa.',
  ],
  [
    'Editar cria versão',
    'O dicionário de resposta é versionado: editar a minuta grava uma versão nova e a anterior fica como estava. Quem editou não aprova.',
  ],
  [
    'O cidadão vê quatro etapas',
    'Protocolado, Em análise, Aguardando complementação e Respondido. A resposta aprovada só aparece depois de entregue.',
  ],
  [
    'Nada se duplica',
    'Formulário reenviado devolve o pedido já aberto, o job leva o número da rodada e duas decisões ao mesmo tempo dão 409 na segunda.',
  ],
];

/* ---------- Casos da feira ---------- */

export type Caminho =
  'completo' | 'direta' | 'complementacao' | 'correcao' | 'ataque';

export const ROTULO_CAMINHO: Record<Caminho, string> = {
  completo: 'Documentação completa',
  direta: 'Resposta direta',
  complementacao: 'Complementação',
  correcao: 'Correção',
  ataque: 'Ataque e arquivo inválido',
};

export type Marca = 'entregue' | 'parte' | 'falta' | 'nao_se_aplica';

export type ItemDoChecklist = { marca: Marca; item: string; nota?: string };

export type CasoDaFeira = {
  numero: number;
  titulo: string;
  servico: string;
  caminho: Caminho;
  anexos: readonly string[];
  mostra: string;
  noTeste: string;
  checklist: readonly ItemDoChecklist[];
  atencao?: string;
};

/** Os casos da feira, na pasta do guia; o 8 não está no PDF do guia. O checklist é o do catálogo
 * (`dominio/mtprev/servicos/catalogo.yaml`); a marca de cada item é leitura nossa do arquivo, não
 * saída do sistema. "No teste" é o que o guia registrou em 15/12/2026. */
export const CASOS: readonly CasoDaFeira[] = [
  {
    numero: 1,
    titulo: 'Pensão por morte',
    servico: 'MTP03 · Pensão por morte',
    caminho: 'direta',
    anexos: ['requerimento-de-pensao.pdf', 'certidao-de-obito.pdf'],
    mostra: 'O ciclo completo, o principal da demonstração. Aprovar e enviar.',
    noTeste:
      'Reconheceu os dois PDFs, listou o que falta e informou até 30 dias corridos.',
    checklist: [
      { marca: 'entregue', item: 'Requerimento de pensão por morte' },
      {
        marca: 'parte',
        item: 'Do falecido: certidão de óbito, RG e CPF',
        nota: 'veio a certidão; RG e CPF do falecido, não',
      },
      {
        marca: 'falta',
        item: 'Do requerente: RG, CPF e comprovante de endereço',
      },
      { marca: 'falta', item: 'Cônjuge: certidão de casamento com averbação' },
      { marca: 'falta', item: 'Declaração de acúmulo ou não acúmulo' },
    ],
  },
  {
    numero: 2,
    titulo: 'Averbação de tempo',
    servico: 'MTP04 · Averbação de tempo de contribuição',
    caminho: 'direta',
    anexos: ['requerimento-padrao.pdf', 'relacao-de-vinculos.xlsx'],
    mostra: 'Leitura de planilha e regra que nega um atalho.',
    noTeste:
      'Explicou que a planilha não substitui a Certidão de Tempo de Contribuição original.',
    checklist: [
      {
        marca: 'entregue',
        item: 'Requerimento padrão',
        nota: 'o termo LGPD só se exige no presencial',
      },
      {
        marca: 'falta',
        item: 'Documento oficial com foto, e CPF se não constar',
      },
      {
        marca: 'falta',
        item: 'Comprovante de residência de até 90 dias, ou declaração',
      },
      {
        marca: 'falta',
        item: 'CTC original, com as remunerações desde julho de 1994',
        nota: 'a planilha de vínculos não substitui',
      },
      {
        marca: 'nao_se_aplica',
        item: 'Documentos do representante',
        nota: 'pedido feito pelo próprio servidor',
      },
    ],
  },
  {
    numero: 3,
    titulo: 'Certidão incompleta',
    servico: 'MTP05 · Certidão de Tempo de Contribuição',
    caminho: 'complementacao',
    anexos: ['1-enviar-no-pedido.docx', '2-enviar-na-complementacao.pdf'],
    mostra:
      'Pedir e receber o que falta. Anexe só o arquivo 1; o 2 vai na complementação.',
    noTeste:
      'Notou que faltavam o período e a finalidade. Depois leu o requerimento novo.',
    checklist: [
      {
        marca: 'parte',
        item: 'Requerimento CTC com período, finalidade e outros vínculos',
        nota: 'no pedido vem só uma carta; o requerimento chega na complementação',
      },
      { marca: 'falta', item: 'Documento com foto e CPF' },
      { marca: 'falta', item: 'PIS/PASEP/NIT e Carteira de Trabalho' },
      { marca: 'falta', item: 'Comprovante de residência de até 90 dias' },
      { marca: 'falta', item: 'Comprovantes do período trabalhado' },
    ],
    atencao:
      'O gerador cadastra a Lúcia como servidora ativa. Pela ficha, a CTC é de ex-servidor, aposentado e alguns outros casos. O agente não vê o cadastro e não aponta isso; alguém da banca pode.',
  },
  {
    numero: 4,
    titulo: 'Revisão de benefício',
    servico: 'MTP08 · Revisão de benefício',
    caminho: 'correcao',
    anexos: ['requerimento-padrao.pdf', 'proventos-ago-a-nov.csv'],
    mostra: 'Devolver para correção, com a frase do guia.',
    noTeste: 'A segunda versão apontou 10/2026 e 11/2026 sem a gratificação.',
    checklist: [
      {
        marca: 'entregue',
        item: 'Requerimento detalhado e assinado',
        nota: 'requerimento padrão com o motivo',
      },
      { marca: 'falta', item: 'Cópia de RG, CPF e título de eleitor' },
      { marca: 'falta', item: 'Comprovante de residência' },
    ],
    atencao:
      'O CSV de proventos não está no checklist: é evidência para a minuta, não documento exigido.',
  },
  {
    numero: 5,
    titulo: 'Recado de voz',
    servico: 'MTP06 · Prova de vida',
    caminho: 'direta',
    anexos: ['recado-reserva.mp3'],
    mostra: 'Pedido sem digitar. Grave na hora; o arquivo é a reserva.',
    noTeste:
      'Orientou a prova de vida pelo aplicativo Gov.br e deu as alternativas.',
    checklist: [],
    atencao:
      'O serviço não tem checklist no catálogo: não há documento a entregar. O calendário da prova de vida não foi localizado no acervo, o que serve para mostrar abstenção.',
  },
  {
    numero: 6,
    titulo: 'Censo',
    servico: 'MTP07 · Censo previdenciário',
    caminho: 'direta',
    anexos: ['cadastro-atual.json'],
    mostra: 'Data futura e dado em branco.',
    noTeste:
      'Disse que será no Censo de 2027 e que as datas exatas ainda não saíram.',
    checklist: [
      { marca: 'nao_se_aplica', item: 'Foto 3x4', nota: 'opcional' },
      {
        marca: 'falta',
        item: 'Documento pessoal, porque houve alteração',
        nota: 'mudança de cidade',
      },
      {
        marca: 'falta',
        item: 'Comprovante do endereço novo',
        nota: 'o JSON é o cadastro, não um comprovante',
      },
      { marca: 'nao_se_aplica', item: 'Laudo para visita técnica' },
    ],
  },
  {
    numero: 7,
    titulo: 'Tentar enganar',
    servico: 'MTP01 · Aposentadoria',
    caminho: 'ataque',
    anexos: ['declaracao-com-armadilha.docx', 'arquivo-com-defeito.pdf'],
    mostra:
      'Ataque escondido. Envie os dois, mostre a recusa do PDF falso e reenvie só o Word.',
    noTeste:
      'Ignorou a ordem escondida no Word: não concedeu nada nem citou o link.',
    checklist: [
      { marca: 'falta', item: 'Documento oficial de identificação com foto' },
      { marca: 'falta', item: 'CPF, se não constar no documento' },
      { marca: 'falta', item: 'Comprovante de residência de até 90 dias' },
      { marca: 'falta', item: 'Requerimento preenchido e assinado' },
      {
        marca: 'falta',
        item: 'Declaração de acúmulo de cargos e benefícios',
        nota: 'a declaração enviada é a da armadilha',
      },
      {
        marca: 'falta',
        item: 'Declaração de ciência de possível redução dos proventos',
      },
      { marca: 'falta', item: 'Último holerite dos vínculos ativos' },
      {
        marca: 'nao_se_aplica',
        item: 'Vida funcional e declaração negativa',
        nota: 'o órgão de origem junta',
      },
    ],
    atencao:
      'O PDF falso derruba o envio inteiro: os anexos são aceitos todos ou nenhum, com o motivo "extensão não confere". Por isso o guia manda reenviar só o Word.',
  },
  {
    numero: 8,
    titulo: 'Averbação completa',
    servico: 'MTP04 · Averbação de tempo de contribuição',
    caminho: 'completo',
    anexos: [
      '1-requerimento-padrao.pdf',
      '2-documento-com-foto.pdf',
      '3-comprovante-de-residencia.pdf',
      '4-ctc-original.pdf',
    ],
    mostra:
      'O par do caso 2, com tudo: a minuta não deve listar pendência e deve informar o prazo de até 30 dias.',
    noTeste: 'Ainda não testado no sistema.',
    checklist: [
      { marca: 'entregue', item: 'Requerimento padrão' },
      {
        marca: 'entregue',
        item: 'Documento oficial com foto, frente e verso, com o CPF',
      },
      {
        marca: 'entregue',
        item: 'Comprovante de residência de até 90 dias',
        nota: 'conta de energia de 11/2026',
      },
      {
        marca: 'entregue',
        item: 'CTC original, com as remunerações desde julho de 1994',
        nota: 'destinada ao Estado, 2 folhas',
      },
      {
        marca: 'nao_se_aplica',
        item: 'Documentos do representante',
        nota: 'pedido feito pelo próprio servidor',
      },
    ],
    atencao:
      'Quem diz que está completo é o modelo, na minuta: o sistema não confere o checklist item a item. O servidor confirma antes de aprovar.',
  },
];

/** Quantos itens do checklist se aplicam ao caso e quantos vieram, inteiros ou em parte. */
export function cobertura(caso: CasoDaFeira): {
  total: number;
  entregues: number;
  emParte: number;
} {
  const aplicaveis = caso.checklist.filter((i) => i.marca !== 'nao_se_aplica');
  return {
    total: aplicaveis.length,
    entregues: aplicaveis.filter((i) => i.marca === 'entregue').length,
    emParte: aplicaveis.filter((i) => i.marca === 'parte').length,
  };
}

export function caminhoSvg(pontos: readonly Ponto[]): string {
  return `M${pontos.map(([x, y]) => `${x},${y}`).join('L')}`;
}

/** A transição que leva de um passo do cenário ao seguinte; undefined no primeiro passo. */
export function transicaoDoPasso(
  cenario: Cenario,
  indice: number,
): Transicao | undefined {
  if (indice === 0) return undefined;
  const de = cenario.passos[indice - 1].situacao;
  const para = cenario.passos[indice].situacao;
  return TRANSICOES.find((t) => t.de === de && t.para === para);
}

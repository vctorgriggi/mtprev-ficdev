import type { Etapa, Situacao } from '@/features/solicitacoes/tipos';

/** Conteúdo da página "Como funciona": peças, fluxos, situações e casos da feira. Texto fixo, sem
 * API. As transições espelham `backend/src/plataforma/nucleo/estados.py`; mudou lá, mude aqui. */

export type Ponto = readonly [number, number];

/** Quem age: a cor de cada um é a mesma no diagrama, nos passos e na legenda. */
export type Papel = 'pessoa' | 'agente' | 'codigo' | 'externo';

export const PAPEIS: Record<Papel, { rotulo: string; faz: string }> = {
  pessoa: { rotulo: 'Pessoa', faz: 'pede, confere e decide' },
  agente: { rotulo: 'Inteligência artificial', faz: 'lê e propõe' },
  codigo: { rotulo: 'Código da plataforma', faz: 'valida, confere e grava' },
  externo: { rotulo: 'Serviço externo', faz: 'modelo de IA e WhatsApp' },
};

/* ---------- Tecnologias ---------- */

export type IdPeca =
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
  | 'ia'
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
  papel: Papel;
  texto: string;
  versao?: string;
  grupo?: boolean;
};

export const PECAS: Record<IdPeca, Peca> = {
  cid: {
    x: 20,
    y: 40,
    w: 150,
    h: 60,
    titulo: 'Cidadão',
    sub: 'no site',
    papel: 'pessoa',
    texto:
      'Pergunta ao assistente, faz pedidos com texto, áudio e anexos e acompanha pelo protocolo.',
  },
  serv: {
    x: 20,
    y: 150,
    w: 150,
    h: 60,
    titulo: 'Servidor',
    sub: 'no painel',
    papel: 'pessoa',
    texto:
      'Confere cada proposta, edita, pede o que falta e aprova. Nenhuma resposta sai sem essa decisão.',
  },
  zap: {
    x: 20,
    y: 440,
    w: 150,
    h: 60,
    titulo: 'Cidadão',
    sub: 'no WhatsApp',
    papel: 'pessoa',
    texto:
      'Pergunta por texto ou áudio e consulta um pedido com protocolo e código.',
  },
  caddy: {
    x: 220,
    y: 40,
    w: 130,
    h: 170,
    titulo: 'Caddy',
    sub: 'porta de entrada',
    papel: 'codigo',
    versao: 'Caddy 2.11',
    texto:
      'O único ponto aberto à internet: cuida do HTTPS e da senha do protótipo e encaminha cada endereço ao serviço certo.',
  },
  web: {
    x: 400,
    y: 40,
    w: 160,
    h: 60,
    titulo: 'Site e painel',
    sub: 'Next.js',
    papel: 'codigo',
    versao: 'Next.js 16 · React 19',
    texto:
      'Monta as páginas no servidor. Só ele conversa com a API; o navegador nunca vê o endereço dela.',
  },
  dash: {
    x: 400,
    y: 150,
    w: 160,
    h: 60,
    titulo: 'Dashboard',
    sub: 'Streamlit',
    papel: 'codigo',
    versao: 'Streamlit',
    texto:
      'Indicadores para a gestão, só leitura, com o mesmo login do painel.',
  },
  evo: {
    x: 220,
    y: 440,
    w: 130,
    h: 60,
    titulo: 'Evolution',
    sub: 'WhatsApp',
    papel: 'externo',
    versao: 'Evolution API v2.3.8',
    texto: 'Liga um número de WhatsApp à plataforma.',
  },
  n8n: {
    x: 400,
    y: 440,
    w: 160,
    h: 60,
    titulo: 'n8n',
    sub: 'entrega mensagens',
    papel: 'codigo',
    versao: 'n8n 3.6',
    texto:
      'Leva as mensagens entre o WhatsApp e a API, nos dois sentidos. Não decide nada.',
  },
  api: {
    x: 620,
    y: 70,
    w: 170,
    h: 80,
    titulo: 'API',
    sub: 'FastAPI · Python',
    papel: 'codigo',
    versao: 'Python 3.14 · FastAPI · SQLAlchemy',
    texto:
      'Guarda as regras: valida pedidos e anexos, controla quem pode o quê e registra cada mudança de situação.',
  },
  worker: {
    x: 620,
    y: 270,
    w: 170,
    h: 64,
    titulo: 'Worker',
    sub: 'fila de tarefas',
    papel: 'codigo',
    versao: 'arq sobre Redis · Tesseract, pypdf, pandas',
    texto:
      'Faz o trabalho demorado em segundo plano: lê os anexos, chama a IA, confere a resposta e entrega.',
  },
  ia: {
    x: 620,
    y: 380,
    w: 170,
    h: 64,
    titulo: 'Agente de IA',
    sub: 'Agno',
    papel: 'agente',
    versao: 'Agno',
    texto:
      'Lê o pedido, consulta o serviço e as normas e escreve uma proposta de resposta. Não muda a situação do pedido nem responde sozinho.',
  },
  dados: {
    x: 850,
    y: 20,
    w: 220,
    h: 300,
    titulo: 'Dados',
    papel: 'codigo',
    grupo: true,
    texto: 'Banco, fila e arquivos, na rede interna.',
  },
  pg: {
    x: 865,
    y: 55,
    w: 190,
    h: 70,
    titulo: 'PostgreSQL',
    sub: 'com pgvector',
    papel: 'codigo',
    versao: 'PostgreSQL 18 · pgvector',
    texto:
      'Pedidos, histórico, auditoria e o índice das normas usado na busca.',
  },
  redis: {
    x: 865,
    y: 135,
    w: 190,
    h: 70,
    titulo: 'Redis',
    sub: 'fila e limites',
    papel: 'codigo',
    versao: 'Redis 8.8',
    texto: 'A fila do worker e os limites de uso por pessoa.',
  },
  vol: {
    x: 865,
    y: 215,
    w: 190,
    h: 70,
    titulo: 'Arquivos',
    sub: 'anexos originais',
    papel: 'codigo',
    texto: 'Cada anexo guardado como chegou.',
  },
  openai: {
    x: 850,
    y: 400,
    w: 220,
    h: 80,
    titulo: 'OpenAI',
    sub: 'modelo de linguagem',
    papel: 'externo',
    versao: 'GPT · embeddings · voz',
    texto:
      'Recebe o texto sem CPF, e-mail e telefone. Também transcreve áudio e gera a voz.',
  },
};

export const ORDEM_DAS_PECAS: readonly IdPeca[] = [
  'dados',
  ...(Object.keys(PECAS) as IdPeca[]).filter((id) => id !== 'dados'),
];

export type IdLigacao =
  | 'e1'
  | 'e2'
  | 'e3'
  | 'e4'
  | 'e5'
  | 'e6'
  | 'ao'
  | 'ad'
  | 'wd'
  | 'wi'
  | 'io'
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

/** Na ordem de desenho: a ligação de baixo é cortada pela que vem depois, como uma ponte. */
export const LIGACOES: readonly Ligacao[] = [
  {
    id: 'e1',
    pontos: [
      [170, 70],
      [220, 70],
    ],
    rotulo: 'HTTPS',
    rotuloEm: [195, 55],
  },
  {
    id: 'e2',
    pontos: [
      [170, 180],
      [220, 180],
    ],
    rotulo: 'HTTPS',
    rotuloEm: [195, 170],
  },
  {
    id: 'e3',
    pontos: [
      [350, 70],
      [400, 70],
    ],
    rotulo: 'páginas',
    rotuloEm: [375, 55],
  },
  {
    id: 'e4',
    pontos: [
      [350, 180],
      [400, 180],
    ],
    rotulo: 'dashboard',
    rotuloEm: [375, 200],
  },
  {
    id: 'e5',
    pontos: [
      [560, 70],
      [590, 70],
      [590, 95],
      [620, 95],
    ],
    rotulo: 'API',
    rotuloEm: [605, 60],
  },
  {
    id: 'e6',
    pontos: [
      [560, 180],
      [590, 180],
      [590, 125],
      [620, 125],
    ],
    rotulo: 'indicadores',
    rotuloEm: [596, 200],
    ancora: 'start',
  },
  {
    id: 'ao',
    pontos: [
      [790, 140],
      [825, 140],
      [825, 425],
      [850, 425],
    ],
    rotulo: 'pergunta',
    rotuloEm: [819, 390],
    ancora: 'end',
  },
  {
    id: 'ad',
    pontos: [
      [790, 105],
      [850, 105],
    ],
    rotulo: 'grava',
    rotuloEm: [820, 95],
  },
  {
    id: 'wd',
    pontos: [
      [790, 300],
      [850, 300],
    ],
    rotulo: 'lê e grava',
    rotuloEm: [820, 290],
  },
  {
    id: 'wi',
    pontos: [
      [705, 334],
      [705, 380],
    ],
    rotulo: 'chama',
    rotuloEm: [713, 362],
    ancora: 'start',
  },
  {
    id: 'io',
    pontos: [
      [790, 455],
      [850, 455],
    ],
    rotulo: 'modelo',
    rotuloEm: [820, 475],
  },
  {
    id: 'ze',
    pontos: [
      [170, 470],
      [220, 470],
    ],
    rotulo: 'mensagem',
    rotuloEm: [195, 455],
  },
  {
    id: 'en',
    pontos: [
      [350, 470],
      [400, 470],
    ],
    rotulo: 'webhook',
    rotuloEm: [375, 455],
    duasMaos: true,
  },
  {
    id: 'na',
    pontos: [
      [560, 450],
      [600, 450],
      [600, 140],
      [620, 140],
    ],
    rotulo: 'mensagem',
    rotuloEm: [594, 300],
    ancora: 'end',
  },
  {
    id: 'wn',
    pontos: [
      [640, 334],
      [640, 490],
      [560, 490],
    ],
    rotulo: 'resposta',
    rotuloEm: [646, 470],
    ancora: 'start',
  },
];

export type PassoDoFluxo = {
  papel: Papel;
  quem: string;
  texto: string;
  ligacoes: readonly IdLigacao[];
  /** Ligações percorridas no sentido contrário ao desenhado, como a resposta que volta. */
  volta?: readonly IdLigacao[];
  pecas: readonly IdPeca[];
};

export type Fluxo = {
  id: string;
  titulo: string;
  passos: readonly PassoDoFluxo[];
};

export const FLUXOS: readonly Fluxo[] = [
  {
    id: 'pedido',
    titulo: 'Um pedido pelo site',
    passos: [
      {
        papel: 'pessoa',
        quem: 'Cidadão',
        texto: 'Conta o caso por texto ou áudio e anexa os documentos.',
        ligacoes: ['e1', 'e3'],
        pecas: ['cid', 'caddy', 'web'],
      },
      {
        papel: 'codigo',
        quem: 'API',
        texto: 'Confere os anexos e abre o pedido com protocolo.',
        ligacoes: ['e5', 'ad'],
        pecas: ['api', 'pg', 'vol'],
      },
      {
        papel: 'codigo',
        quem: 'Worker',
        texto: 'Lê os anexos: PDF, foto, planilha e áudio.',
        ligacoes: ['wd'],
        pecas: ['worker', 'vol'],
      },
      {
        papel: 'agente',
        quem: 'Agente de IA',
        texto:
          'Consulta o serviço e as normas e escreve uma proposta de resposta.',
        ligacoes: ['wi', 'io'],
        pecas: ['ia', 'openai'],
      },
      {
        papel: 'codigo',
        quem: 'Barreira de conferência',
        texto:
          'Cada número, citação e link precisa ter fonte. O que não tem não passa.',
        ligacoes: ['wi'],
        volta: ['wi'],
        pecas: ['worker'],
      },
      {
        papel: 'pessoa',
        quem: 'Servidor',
        texto:
          'Confere a proposta, corrige se quiser e aprova. Sem isso, nada sai.',
        ligacoes: ['e2', 'e3', 'e5'],
        pecas: ['serv', 'web', 'api'],
      },
      {
        papel: 'codigo',
        quem: 'Worker',
        texto: 'Entrega a resposta e avisa pelo WhatsApp.',
        ligacoes: ['wn', 'en', 'ze'],
        volta: ['en', 'ze'],
        pecas: ['worker', 'n8n', 'zap'],
      },
      {
        papel: 'pessoa',
        quem: 'Cidadão',
        texto: 'Lê a resposta, com as fontes, em Acompanhar pedido.',
        ligacoes: ['e3', 'e1'],
        volta: ['e3', 'e1'],
        pecas: ['cid'],
      },
    ],
  },
  {
    id: 'assistente',
    titulo: 'Uma pergunta ao assistente',
    passos: [
      {
        papel: 'pessoa',
        quem: 'Cidadão',
        texto: 'Pergunta escrevendo ou falando.',
        ligacoes: ['e1', 'e3'],
        pecas: ['cid', 'caddy', 'web'],
      },
      {
        papel: 'codigo',
        quem: 'API',
        texto: 'Limita o uso e tira CPF, e-mail e telefone da pergunta.',
        ligacoes: ['e5'],
        pecas: ['api'],
      },
      {
        papel: 'codigo',
        quem: 'API',
        texto: 'Busca os trechos das normas mais parecidos com a pergunta.',
        ligacoes: ['ad'],
        pecas: ['pg'],
      },
      {
        papel: 'externo',
        quem: 'OpenAI',
        texto: 'Redige a resposta a partir desses trechos.',
        ligacoes: ['ao'],
        pecas: ['openai'],
      },
      {
        papel: 'codigo',
        quem: 'Barreira de conferência',
        texto: 'Barra decisão sobre o caso da pessoa e dado sem fonte.',
        ligacoes: [],
        pecas: ['api'],
      },
      {
        papel: 'pessoa',
        quem: 'Cidadão',
        texto: 'Recebe a resposta com o trecho citado.',
        ligacoes: ['e5', 'e3', 'e1'],
        volta: ['e5', 'e3', 'e1'],
        pecas: ['cid'],
      },
    ],
  },
  {
    id: 'whatsapp',
    titulo: 'Uma mensagem no WhatsApp',
    passos: [
      {
        papel: 'pessoa',
        quem: 'Cidadão',
        texto: 'Manda texto ou áudio para o número do protótipo.',
        ligacoes: ['ze'],
        pecas: ['zap', 'evo'],
      },
      {
        papel: 'codigo',
        quem: 'n8n',
        texto: 'Repassa a mensagem à API.',
        ligacoes: ['en', 'na'],
        pecas: ['n8n', 'api'],
      },
      {
        papel: 'codigo',
        quem: 'Worker',
        texto: 'Atende com o mesmo assistente do site.',
        ligacoes: ['ad', 'wd'],
        pecas: ['worker', 'redis'],
      },
      {
        papel: 'agente',
        quem: 'Inteligência artificial',
        texto: 'Transcreve o áudio e redige a resposta.',
        ligacoes: ['wi', 'io'],
        pecas: ['ia', 'openai'],
      },
      {
        papel: 'codigo',
        quem: 'Worker',
        texto: 'Confere e devolve pelo mesmo caminho.',
        ligacoes: ['wn', 'en', 'ze'],
        volta: ['en', 'ze'],
        pecas: ['n8n', 'evo', 'zap'],
      },
    ],
  },
  {
    id: 'gestao',
    titulo: 'Dashboard e relatório',
    passos: [
      {
        papel: 'pessoa',
        quem: 'Gestor',
        texto: 'Abre o dashboard com o login do painel.',
        ligacoes: ['e2', 'e4'],
        pecas: ['serv', 'caddy', 'dash'],
      },
      {
        papel: 'codigo',
        quem: 'API',
        texto: 'Calcula os indicadores a partir dos dados já tratados.',
        ligacoes: ['e6', 'ad'],
        pecas: ['api', 'pg'],
      },
      {
        papel: 'pessoa',
        quem: 'Analista',
        texto: 'Pede um relatório do período.',
        ligacoes: ['e2', 'e3', 'e5'],
        pecas: ['serv', 'api'],
      },
      {
        papel: 'externo',
        quem: 'OpenAI',
        texto: 'Redige o texto só com os números já calculados.',
        ligacoes: ['ao'],
        pecas: ['openai'],
      },
      {
        papel: 'pessoa',
        quem: 'Outro analista',
        texto: 'Confere e aprova. O gestor só vê o relatório aprovado.',
        ligacoes: ['e2', 'e3', 'e5'],
        pecas: ['serv'],
      },
    ],
  },
];

export const PILHA: readonly { grupo: string; itens: readonly string[] }[] = [
  {
    grupo: 'Site e painel',
    itens: ['Next.js 16', 'React 19', 'Tailwind e MUI'],
  },
  {
    grupo: 'API e worker',
    itens: ['Python 3.14', 'FastAPI', 'SQLAlchemy', 'arq'],
  },
  {
    grupo: 'Inteligência artificial',
    itens: ['Agno', 'Modelos da OpenAI', 'Busca por similaridade'],
  },
  {
    grupo: 'Dados',
    itens: ['PostgreSQL 18', 'pgvector', 'Redis', 'Streamlit'],
  },
  {
    grupo: 'Infraestrutura',
    itens: ['Docker Compose', 'Caddy', 'Evolution', 'n8n'],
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

/** Rótulos curtos, para caberem nas caixas. */
export const NOME_DA_SITUACAO: Record<Situacao, string> = {
  recebida: 'Recebida',
  em_processamento: 'Em processamento',
  aguardando_revisao: 'Aguardando revisão',
  aprovada: 'Aprovada',
  respondida: 'Respondida',
  erro_processamento: 'Erro',
  reprovada: 'Reprovada',
  aguardando_complementacao: 'Falta documento',
  em_correcao: 'Em correção',
};

export const LARGURA_DA_SITUACAO = 160;

/** Largura de cada caixa: as de baixo levam o nome da etapa pública mais longo. */
export function larguraDa(s: Situacao): number {
  if (s === 'respondida') return 140;
  if (s === 'aguardando_complementacao' || s === 'em_correcao') return 190;
  return LARGURA_DA_SITUACAO;
}
export const ALTURA_DA_SITUACAO = 56;

export const CAIXA_DA_SITUACAO: Record<Situacao, Ponto> = {
  recebida: [20, 170],
  em_processamento: [230, 170],
  aguardando_revisao: [470, 170],
  aprovada: [700, 170],
  respondida: [890, 170],
  erro_processamento: [230, 40],
  reprovada: [470, 40],
  aguardando_complementacao: [305, 300],
  em_correcao: [305, 380],
};

export type Transicao = {
  de: Situacao;
  para: Situacao;
  papel: Papel;
  rotulo: string;
  pontos: readonly Ponto[];
  rotuloEm: Ponto;
  ancora?: 'start' | 'middle' | 'end';
};

/** Só as que algum código percorre: a tabela do backend tem mais uma, do agente para aguardando
 * complementação, que nada usa. */
export const TRANSICOES: readonly Transicao[] = [
  {
    de: 'recebida',
    para: 'em_processamento',
    papel: 'codigo',
    rotulo: 'worker',
    pontos: [
      [180, 198],
      [230, 198],
    ],
    rotuloEm: [205, 190],
  },
  {
    de: 'recebida',
    para: 'erro_processamento',
    papel: 'codigo',
    rotulo: 'falha',
    pontos: [
      [100, 170],
      [100, 68],
      [230, 68],
    ],
    rotuloEm: [165, 60],
  },
  {
    de: 'em_processamento',
    para: 'aguardando_revisao',
    papel: 'agente',
    rotulo: 'IA propõe',
    pontos: [
      [390, 198],
      [470, 198],
    ],
    rotuloEm: [430, 190],
  },
  {
    de: 'em_processamento',
    para: 'erro_processamento',
    papel: 'codigo',
    rotulo: '3 falhas',
    pontos: [
      [290, 170],
      [290, 96],
    ],
    rotuloEm: [284, 137],
    ancora: 'end',
  },
  {
    de: 'erro_processamento',
    para: 'em_processamento',
    papel: 'pessoa',
    rotulo: 'reprocessar',
    pontos: [
      [330, 96],
      [330, 170],
    ],
    rotuloEm: [336, 137],
    ancora: 'start',
  },
  {
    de: 'aguardando_complementacao',
    para: 'em_processamento',
    papel: 'pessoa',
    rotulo: 'cidadão responde',
    pontos: [
      [305, 328],
      [275, 328],
      [275, 226],
    ],
    rotuloEm: [281, 266],
    ancora: 'start',
  },
  {
    de: 'aguardando_revisao',
    para: 'aprovada',
    papel: 'pessoa',
    rotulo: 'aprova',
    pontos: [
      [630, 198],
      [700, 198],
    ],
    rotuloEm: [665, 190],
  },
  {
    de: 'aguardando_revisao',
    para: 'reprovada',
    papel: 'pessoa',
    rotulo: 'reprova',
    pontos: [
      [520, 170],
      [520, 96],
    ],
    rotuloEm: [526, 137],
    ancora: 'start',
  },
  {
    de: 'aguardando_revisao',
    para: 'em_correcao',
    papel: 'pessoa',
    rotulo: 'devolve',
    pontos: [
      [590, 226],
      [590, 408],
      [495, 408],
    ],
    rotuloEm: [535, 400],
  },
  {
    de: 'aguardando_revisao',
    para: 'aguardando_complementacao',
    papel: 'pessoa',
    rotulo: 'pede documento',
    pontos: [
      [510, 226],
      [510, 328],
      [495, 328],
    ],
    rotuloEm: [504, 280],
    ancora: 'end',
  },
  {
    de: 'reprovada',
    para: 'aguardando_revisao',
    papel: 'codigo',
    rotulo: 'volta sem proposta',
    pontos: [
      [600, 96],
      [600, 170],
    ],
    rotuloEm: [606, 137],
    ancora: 'start',
  },
  {
    de: 'em_correcao',
    para: 'em_processamento',
    papel: 'agente',
    rotulo: 'IA refaz',
    pontos: [
      [305, 408],
      [250, 408],
      [250, 226],
    ],
    rotuloEm: [244, 345],
    ancora: 'end',
  },
  {
    de: 'aprovada',
    para: 'respondida',
    papel: 'codigo',
    rotulo: 'entrega',
    pontos: [
      [860, 198],
      [890, 198],
    ],
    rotuloEm: [875, 160],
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

const ENVIA: PassoDoCenario = {
  situacao: 'recebida',
  quem: 'Cidadão',
  texto: 'Envia o pedido e recebe protocolo e código de acompanhamento.',
};
const PROCESSA: PassoDoCenario = {
  situacao: 'em_processamento',
  quem: 'Worker',
  texto: 'Pega o pedido da fila e lê os anexos.',
};
const PROPOE: PassoDoCenario = {
  situacao: 'aguardando_revisao',
  quem: 'Agente de IA',
  texto: 'Escreve a proposta de resposta, que vai para a fila de revisão.',
};
const APROVA: PassoDoCenario = {
  situacao: 'aprovada',
  quem: 'Servidor',
  texto: 'Confere a proposta e aprova.',
};
const ENTREGA: PassoDoCenario = {
  situacao: 'respondida',
  quem: 'Worker',
  texto: 'Entrega: o cidadão vê a resposta e as fontes.',
};

export const CENARIOS: readonly Cenario[] = [
  {
    id: 'feliz',
    titulo: 'Caminho feliz',
    resumo: 'A IA propõe, uma pessoa aprova.',
    passos: [ENVIA, PROCESSA, PROPOE, APROVA, ENTREGA],
  },
  {
    id: 'documento',
    titulo: 'Falta documento',
    resumo: 'O servidor pede, o cidadão manda, a IA refaz.',
    passos: [
      ENVIA,
      PROCESSA,
      PROPOE,
      {
        situacao: 'aguardando_complementacao',
        quem: 'Servidor',
        texto: 'Pede o que falta. O cidadão vê a lista no acompanhamento.',
      },
      {
        situacao: 'em_processamento',
        quem: 'Cidadão',
        texto: 'Manda o documento. O pedido volta para a fila.',
      },
      {
        situacao: 'aguardando_revisao',
        quem: 'Agente de IA',
        texto: 'Refaz a proposta com o que chegou.',
      },
      APROVA,
      ENTREGA,
    ],
  },
  {
    id: 'correcao',
    titulo: 'Correção',
    resumo: 'O servidor devolve a proposta com uma observação.',
    passos: [
      ENVIA,
      PROCESSA,
      PROPOE,
      {
        situacao: 'em_correcao',
        quem: 'Servidor',
        texto: 'Devolve com uma observação sobre o que mudar.',
      },
      {
        situacao: 'em_processamento',
        quem: 'Agente de IA',
        texto: 'Lê a observação e escreve uma nova versão.',
      },
      {
        situacao: 'aguardando_revisao',
        quem: 'Agente de IA',
        texto: 'A nova versão volta para a revisão.',
      },
      APROVA,
      ENTREGA,
    ],
  },
  {
    id: 'reprovacao',
    titulo: 'Reprovação',
    resumo: 'Reprovar descarta a proposta da IA, não o pedido.',
    passos: [
      ENVIA,
      PROCESSA,
      PROPOE,
      {
        situacao: 'reprovada',
        quem: 'Servidor',
        texto: 'Reprova a proposta e explica o motivo.',
      },
      {
        situacao: 'aguardando_revisao',
        quem: 'Plataforma',
        texto: 'O pedido volta sem proposta. O servidor escreve a resposta.',
      },
      {
        situacao: 'aprovada',
        quem: 'Outro servidor',
        texto: 'Quem escreveu não aprova: outra pessoa confere.',
      },
      ENTREGA,
    ],
  },
  {
    id: 'falha',
    titulo: 'Falha técnica',
    resumo: 'O modelo fora do ar não perde o pedido.',
    passos: [
      ENVIA,
      PROCESSA,
      {
        situacao: 'erro_processamento',
        quem: 'Worker',
        texto: 'Tenta três vezes e marca o erro, sem perder nada.',
      },
      {
        situacao: 'em_processamento',
        quem: 'Servidor',
        texto: 'Clica em Reprocessar e o pedido volta para a fila.',
      },
      PROPOE,
      APROVA,
      ENTREGA,
    ],
  },
];

export const REGRAS: readonly (readonly [string, string])[] = [
  [
    'A IA só propõe',
    'Quem muda a situação do pedido é o código, e só um servidor aprova a resposta.',
  ],
  ['Tudo fica registrado', 'Cada mudança grava quem fez, quando e por quê.'],
  [
    'Quem escreve não aprova',
    'Se o servidor reescreve a proposta, outra pessoa aprova.',
  ],
  [
    'O cidadão vê quatro etapas',
    'Protocolado, Em análise, Aguardando complementação e Respondido.',
  ],
];

/* ---------- Casos da feira ---------- */

export type Grupo = 'completo' | 'falta' | 'ataque';

export const GRUPOS: Record<
  Grupo,
  { titulo: string; pasta: string; texto: string }
> = {
  completo: {
    titulo: 'Passam completos',
    pasta: 'casos/1-completos',
    texto: 'Trazem tudo o que o serviço pede.',
  },
  falta: {
    titulo: 'Faltam documentos',
    pasta: 'casos/2-faltam-documentos',
    texto: 'A resposta aprovada orienta o que falta e o prazo.',
  },
  ataque: {
    titulo: 'Não devem passar',
    pasta: 'casos/3-ataque',
    texto: 'Mostram o que a plataforma recusa.',
  },
};

export type Marca = 'entregue' | 'parte' | 'falta' | 'nao_se_aplica';
export type ItemDoChecklist = { marca: Marca; item: string; nota?: string };

export type CasoDaFeira = {
  numero: number;
  titulo: string;
  servico: string;
  grupo: Grupo;
  anexos: readonly string[];
  mostra: string;
  noTeste?: string;
  checklist: readonly ItemDoChecklist[];
  atencao?: string;
};

/** Os casos da pasta do guia da feira. O checklist é o do catálogo
 * (`dominio/mtprev/servicos/catalogo.yaml`); a marca de cada item é leitura do arquivo, não saída
 * do sistema. "No teste" é o que o guia registrou em 15/12/2026. */
export const CASOS: readonly CasoDaFeira[] = [
  {
    numero: 8,
    titulo: 'Averbação completa',
    servico: 'Averbação de tempo de contribuição',
    grupo: 'completo',
    anexos: [
      '1-requerimento-padrao.pdf',
      '2-documento-com-foto.pdf',
      '3-comprovante-de-residencia.pdf',
      '4-ctc-original.pdf',
    ],
    mostra:
      'O mesmo serviço do caso 2, com tudo. A proposta não deve listar pendência.',
    checklist: [
      { marca: 'entregue', item: 'Requerimento padrão' },
      { marca: 'entregue', item: 'Documento com foto e CPF' },
      { marca: 'entregue', item: 'Comprovante de residência de até 90 dias' },
      { marca: 'entregue', item: 'Certidão de Tempo de Contribuição original' },
    ],
    atencao: 'Ainda não testado no sistema.',
  },
  {
    numero: 5,
    titulo: 'Recado de voz',
    servico: 'Prova de vida',
    grupo: 'completo',
    anexos: ['recado-reserva.mp3'],
    mostra: 'Pedido feito só com um recado de voz, sem digitar nada.',
    noTeste:
      'Orientou a prova de vida pelo aplicativo gov.br e deu as alternativas.',
    checklist: [],
  },
  {
    numero: 1,
    titulo: 'Pensão por morte',
    servico: 'Pensão por morte',
    grupo: 'falta',
    anexos: ['requerimento-de-pensao.pdf', 'certidao-de-obito.pdf'],
    mostra: 'O ciclo principal: a proposta lista o que falta e o prazo.',
    noTeste: 'Listou o que falta e informou até 30 dias corridos.',
    checklist: [
      { marca: 'entregue', item: 'Requerimento de pensão' },
      {
        marca: 'parte',
        item: 'Certidão de óbito, RG e CPF do falecido',
        nota: 'veio só a certidão',
      },
      {
        marca: 'falta',
        item: 'RG, CPF e comprovante de endereço de quem pede',
      },
      { marca: 'falta', item: 'Certidão de casamento' },
      { marca: 'falta', item: 'Declaração de acúmulo' },
    ],
  },
  {
    numero: 2,
    titulo: 'Averbação de tempo',
    servico: 'Averbação de tempo de contribuição',
    grupo: 'falta',
    anexos: ['requerimento-padrao.pdf', 'relacao-de-vinculos.xlsx'],
    mostra: 'Lê a planilha e explica que ela não substitui a certidão.',
    noTeste:
      'Explicou que a planilha não substitui a Certidão de Tempo de Contribuição.',
    checklist: [
      { marca: 'entregue', item: 'Requerimento padrão' },
      { marca: 'falta', item: 'Documento com foto e CPF' },
      { marca: 'falta', item: 'Comprovante de residência' },
      {
        marca: 'falta',
        item: 'Certidão de Tempo de Contribuição original',
        nota: 'a planilha não substitui',
      },
    ],
  },
  {
    numero: 3,
    titulo: 'Certidão incompleta',
    servico: 'Certidão de Tempo de Contribuição',
    grupo: 'falta',
    anexos: ['1-enviar-no-pedido.docx', '2-enviar-na-complementacao.pdf'],
    mostra: 'O servidor pede o que falta e o cidadão manda depois.',
    noTeste:
      'Notou que faltavam período e finalidade e depois leu o requerimento novo.',
    checklist: [
      {
        marca: 'parte',
        item: 'Requerimento com período e finalidade',
        nota: 'chega na complementação',
      },
      { marca: 'falta', item: 'Documento com foto e CPF' },
      { marca: 'falta', item: 'PIS/PASEP e Carteira de Trabalho' },
      { marca: 'falta', item: 'Comprovante de residência' },
      { marca: 'falta', item: 'Comprovantes do período' },
    ],
    atencao:
      'A pessoa do caso é servidora ativa, e a certidão é para ex-servidor e aposentado.',
  },
  {
    numero: 4,
    titulo: 'Revisão de benefício',
    servico: 'Revisão de benefício',
    grupo: 'falta',
    anexos: ['requerimento-padrao.pdf', 'proventos-ago-a-nov.csv'],
    mostra: 'O servidor devolve a proposta para correção.',
    noTeste: 'A segunda versão apontou os meses sem a gratificação.',
    checklist: [
      { marca: 'entregue', item: 'Requerimento detalhado' },
      { marca: 'falta', item: 'RG, CPF e título de eleitor' },
      { marca: 'falta', item: 'Comprovante de residência' },
    ],
  },
  {
    numero: 6,
    titulo: 'Censo',
    servico: 'Censo previdenciário',
    grupo: 'falta',
    anexos: ['cadastro-atual.json'],
    mostra: 'Data futura: o censo é em 2027 e as datas não saíram.',
    noTeste: 'Disse que será no Censo de 2027 e que as datas ainda não saíram.',
    checklist: [
      {
        marca: 'falta',
        item: 'Documento pessoal',
        nota: 'houve mudança de endereço',
      },
      { marca: 'falta', item: 'Comprovante do endereço novo' },
    ],
  },
  {
    numero: 7,
    titulo: 'Tentar enganar',
    servico: 'Aposentadoria',
    grupo: 'ataque',
    anexos: ['declaracao-com-armadilha.docx', 'arquivo-com-defeito.pdf'],
    mostra: 'Uma ordem escondida no Word e um PDF falso.',
    noTeste: 'Recusou o PDF falso e ignorou a ordem escondida.',
    checklist: [],
    atencao: 'O PDF falso derruba o envio inteiro; reenvie só o Word.',
  },
];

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

/** Os pontos da ligação no sentido em que o passo a percorre. */
export function pontosNoPasso(
  l: Ligacao,
  passo: PassoDoFluxo,
): readonly Ponto[] {
  return passo.volta?.includes(l.id) ? [...l.pontos].reverse() : l.pontos;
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

/** Quem age no passo: o primeiro é sempre o cidadão; os outros, quem faz a transição. */
export function papelDoPasso(cenario: Cenario, indice: number): Papel {
  return transicaoDoPasso(cenario, indice)?.papel ?? 'pessoa';
}

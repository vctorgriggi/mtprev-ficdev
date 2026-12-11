/** Perguntas de partida quando a página não sugere outras. */
export const SUGESTOES_GERAIS = [
  'Quais documentos preciso para pedir pensão por morte?',
  'Como peço a certidão de tempo de contribuição?',
  'Até que idade o filho recebe pensão?',
] as const;

/**
 * Na home, uma de cada coisa que o assistente faz: abrir o pedido, tirar dúvida, consultar. O
 * rótulo curto cabe no hero; o assistente recebe a pergunta inteira.
 */
export const SUGESTOES_DA_HOME = [
  {
    rotulo: 'Pedir a certidão de tempo',
    pergunta: 'Quero pedir a minha certidão de tempo de contribuição.',
  },
  {
    rotulo: 'Documentos da pensão',
    pergunta: 'Quais documentos preciso para pedir pensão por morte?',
  },
  { rotulo: 'Como está o meu pedido?', pergunta: 'Como está o meu pedido?' },
] as const;

// Na página de um serviço, completam a pergunta dele sem repetir o assunto.
const DE_QUALQUER_SERVICO = [
  'Como acompanho meu pedido depois de enviar?',
  'Posso fazer o pedido por outra pessoa?',
];

// Cada pergunta se basta: o assistente não sabe em que página a pessoa está, só lê a pergunta.
const POR_PAGINA: readonly [RegExp, readonly string[]][] = [
  [
    /^\/simulador(\/|$)/,
    [
      'Quais são as regras de aposentadoria do servidor estadual?',
      'Como conto o tempo de contribuição anterior ao Estado?',
    ],
  ],
  [
    /^\/(acompanhar|minha-area)(\/|$)/,
    [
      'Quanto tempo leva a análise de um pedido?',
      'O que faço quando meu pedido tem pendência?',
    ],
  ],
  [
    /^\/solicitar(\/|$)/,
    [
      'Quais documentos preciso enviar com o pedido?',
      'Posso fazer o pedido por outra pessoa?',
    ],
  ],
];

/**
 * As perguntas que o chat oferece na página: a do serviço aberto, vinda do catálogo, com duas
 * que valem para qualquer serviço; ou as do assunto da página, completadas pelas gerais. Três no
 * máximo, sem repetir.
 */
export function sugestoesDaPagina(
  caminho: string,
  perguntaDoServico: Readonly<Record<string, string>>,
): string[] {
  const codigo = caminho.match(/^\/servicos\/([A-Z0-9]+)\/?$/)?.[1];
  const doServico = codigo ? perguntaDoServico[codigo] : undefined;
  const daPagina = doServico
    ? [doServico, ...DE_QUALQUER_SERVICO]
    : (POR_PAGINA.find(([padrao]) => padrao.test(caminho))?.[1] ?? []);
  return [...new Set([...daPagina, ...SUGESTOES_GERAIS])].slice(0, 3);
}

/** Perguntas de partida do assistente do painel, de quem atende. */
export const SUGESTOES_DO_PAINEL = [
  'Quais documentos a pensão por morte exige?',
  'Qual o prazo de análise da certidão de tempo de contribuição?',
  'Até que idade o filho recebe pensão?',
] as const;

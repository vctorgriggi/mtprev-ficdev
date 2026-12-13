import { describe, expect, it } from 'vitest';

import {
  blocosDoTexto,
  celula,
  legivel,
  mes,
  percentual,
  periodo,
  recorte,
  versaoDosDados,
} from './apresentacao';

describe('apresentação dos quadros', () => {
  it('mostra o mês inteiro, como a API o conta', () => {
    expect(mes('2026-07-01')).toBe('jul/2026');
    expect(mes('2026-12-01')).toBe('dez/2026');
  });

  it('escreve a taxa como percentual com uma casa', () => {
    expect(percentual(0.6667)).toBe('66,7%');
    expect(percentual(0.5)).toBe('50%');
    expect(percentual(1)).toBe('100%');
  });

  it('traduz os códigos da base, como o dashboard', () => {
    expect(legivel('ctc')).toBe('CTC');
    expect(legivel('concessao_aposentadoria')).toBe(
      'Concessão de aposentadoria',
    );
    expect(legivel('chat_whatsapp')).toBe('Chat whatsapp');
    expect(legivel('nao_informado')).toBe('Sem desfecho informado');
  });

  it('não confunde taxa sem denominador com zero', () => {
    expect(celula(null, 'taxa')).toBe('—');
    expect(celula(0, 'taxa')).toBe('0%');
    expect(celula(1250, 'inteiro')).toBe('1.250');
    expect(celula('2026-08-01', 'mes')).toBe('ago/2026');
  });
});

const SEM_FILTRO = {
  de: null,
  ate: null,
  categoria: null,
  situacao: null,
  servico: null,
  situacaoSolicitacao: null,
};

describe('recorte do relatório', () => {
  it('diz o período em uma linha', () => {
    expect(periodo({ de: '2026-07-01', ate: '2026-08-01' })).toBe(
      'jul/2026 a ago/2026',
    );
    expect(periodo({ de: '2026-07-01', ate: '2026-07-01' })).toBe('jul/2026');
    expect(periodo({ de: '2026-07-01', ate: null })).toBe('desde jul/2026');
    expect(periodo({ de: null, ate: null })).toBe('Todo o período');
  });

  it('junta o período e só o que o relatório filtrou', () => {
    expect(
      recorte({
        de: '2026-07-01',
        ate: '2026-08-01',
        categoria: 'ctc',
        situacao: 'nao_resolvido',
        servico: null,
        situacaoSolicitacao: null,
      }),
    ).toBe('Jul/2026 a ago/2026 · CTC · não resolvido');
    expect(recorte({ ...SEM_FILTRO })).toBe('Todo o período');
  });

  it('acrescenta serviço e situação do pedido quando o relatório os filtrou', () => {
    const filtros = {
      ...SEM_FILTRO,
      servico: 'MTP08' as const,
      situacaoSolicitacao: 'respondida' as const,
    };
    expect(recorte(filtros, { MTP08: 'Revisão de benefício' })).toBe(
      'Todo o período · Revisão de benefício · pedidos: respondida',
    );
    expect(recorte({ ...SEM_FILTRO, servico: 'MTP08' })).toBe(
      'Todo o período · MTP08',
    );
  });
});

describe('versão dos dados', () => {
  it('resume os lotes e deixa o identificador de fora', () => {
    expect(
      versaoDosDados(
        'atendimentos: 2 lote(s), último 275f697edbf2; solicitacoes: 1 lote(s), último 82c7e180280e',
      ),
    ).toBe('Atendimentos: 2 lotes · Solicitações: 1 lote');
  });

  it('passa como veio o que não reconhece', () => {
    expect(versaoDosDados('atendimentos: sem dados carregados')).toBe(
      'atendimentos: sem dados carregados',
    );
  });
});

describe('texto da minuta', () => {
  it('separa títulos, parágrafos e listas', () => {
    expect(
      blocosDoTexto(
        '## Escopo\nDe julho a agosto.\nDados de 1 lote.\n\n## Pendências\n- sem avaliação\n- recusados\n',
      ),
    ).toEqual([
      { tipo: 'titulo', texto: 'Escopo' },
      { tipo: 'paragrafo', texto: 'De julho a agosto.\nDados de 1 lote.' },
      { tipo: 'titulo', texto: 'Pendências' },
      { tipo: 'lista', itens: ['sem avaliação', 'recusados'] },
    ]);
  });

  it('mostra como escrito o que não é título nem lista', () => {
    expect(blocosDoTexto('<b>negrito</b> e #semtitulo')).toEqual([
      { tipo: 'paragrafo', texto: '<b>negrito</b> e #semtitulo' },
    ]);
  });
});

import { describe, expect, it } from 'vitest';

import { SITUACOES } from '@/features/solicitacoes/tipos';

import {
  CASOS,
  CENARIOS,
  cobertura,
  ETAPA_DA_SITUACAO,
  transicaoDoPasso,
} from './dados';

describe('por dentro', () => {
  it('todo passo de cenário depois do primeiro segue uma transição desenhada', () => {
    for (const c of CENARIOS) {
      c.passos.slice(1).forEach((_, i) => {
        expect(
          transicaoDoPasso(c, i + 1),
          `${c.id}, passo ${i + 2}`,
        ).toBeDefined();
      });
    }
  });

  it('todo cenário termina com a resposta entregue', () => {
    for (const c of CENARIOS)
      expect(c.passos.at(-1)?.situacao).toBe('respondida');
  });

  it('só recebida, aguardando complementação e respondida têm etapa própria', () => {
    const proprias = SITUACOES.filter(
      (s) => ETAPA_DA_SITUACAO[s] !== 'em_analise',
    );
    expect(proprias).toEqual([
      'recebida',
      'aguardando_complementacao',
      'respondida',
    ]);
  });

  it('só o caso marcado como completo cobre o checklist inteiro', () => {
    for (const c of CASOS) {
      const k = cobertura(c);
      const inteiro = k.total > 0 && k.entregues === k.total;
      expect(inteiro, c.titulo).toBe(c.caminho === 'completo');
    }
  });

  it('cobertura ignora o que não se aplica', () => {
    const averbacao = CASOS.find((c) => c.numero === 2);
    expect(averbacao && cobertura(averbacao)).toEqual({
      total: 4,
      entregues: 1,
      emParte: 0,
    });
  });
});

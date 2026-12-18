import { describe, expect, it } from 'vitest';

import { SITUACOES } from '@/features/solicitacoes/tipos';

import {
  CASOS,
  CENARIOS,
  cobertura,
  ETAPA_DA_SITUACAO,
  FLUXOS,
  papelDoPasso,
  transicaoDoPasso,
} from './dados';

describe('como funciona', () => {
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

  it('só uma pessoa aprova, nos cenários e no pedido pelo site', () => {
    for (const c of CENARIOS) {
      c.passos.forEach((p, i) => {
        if (p.situacao === 'aprovada')
          expect(papelDoPasso(c, i), c.id).toBe('pessoa');
      });
    }
    const pedido = FLUXOS.find((f) => f.id === 'pedido');
    const aprova = pedido?.passos.find((p) => p.texto.includes('aprova'));
    expect(aprova?.papel).toBe('pessoa');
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

  it('caso com checklist inteiro fica entre os completos, e o resto não', () => {
    for (const c of CASOS) {
      const k = cobertura(c);
      const inteiro = k.total > 0 && k.entregues === k.total;
      if (inteiro) expect(c.grupo, c.titulo).toBe('completo');
      if (c.grupo === 'falta')
        expect(k.entregues, c.titulo).toBeLessThan(k.total);
    }
  });
});

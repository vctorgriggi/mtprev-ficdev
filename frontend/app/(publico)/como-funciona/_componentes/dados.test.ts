import { describe, expect, it } from 'vitest';

import { SITUACOES } from '@/features/solicitacoes/tipos';

import {
  type Caixa,
  CAIXA_DA_SITUACAO,
  CASOS,
  CENARIOS,
  cobertura,
  ETAPA_DA_SITUACAO,
  FLUXOS,
  type IdPeca,
  LIGACOES,
  papelDoPasso,
  type Peca,
  PECAS,
  pecasDoPasso,
  type Ponto,
  transicaoDoPasso,
  TRANSICOES,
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

describe('fluxos do diagrama das peças', () => {
  const dentro = ([x, y]: Ponto, p: Peca) =>
    x >= p.x - 1 && x <= p.x + p.w + 1 && y >= p.y - 1 && y <= p.y + p.h + 1;
  const caixaNa = (ponto: Ponto) =>
    (Object.keys(PECAS) as IdPeca[]).find(
      (id) => !PECAS[id].grupo && dentro(ponto, PECAS[id]),
    );

  it('toda ligação começa e termina numa caixa', () => {
    for (const l of LIGACOES) {
      expect(caixaNa(l.pontos[0]), `${l.id}, início`).toBeDefined();
      expect(caixaNa(l.pontos.at(-1)!), `${l.id}, fim`).toBeDefined();
    }
  });

  it('as caixas nas pontas de cada ligação do passo acendem', () => {
    for (const f of FLUXOS) {
      f.passos.forEach((p, i) => {
        for (const id of p.ligacoes) {
          const l = LIGACOES.find((x) => x.id === id)!;
          for (const ponto of [l.pontos[0], l.pontos.at(-1)!]) {
            expect(
              [...pecasDoPasso(p)],
              `${f.id}, passo ${i + 1}, ${id}`,
            ).toContain(caixaNa(ponto));
          }
        }
      });
    }
  });
});

describe('diagrama do percurso', () => {
  const naBorda = ([x, y]: Ponto, c: Caixa) =>
    x >= c.x - 1 && x <= c.x + c.w + 1 && y >= c.y - 1 && y <= c.y + c.h + 1;

  it('toda transição sai da caixa de origem e chega na de destino', () => {
    for (const t of TRANSICOES) {
      const nome = `${t.de} → ${t.para}`;
      expect(naBorda(t.pontos[0], CAIXA_DA_SITUACAO[t.de]), nome).toBe(true);
      expect(naBorda(t.pontos.at(-1)!, CAIXA_DA_SITUACAO[t.para]), nome).toBe(
        true,
      );
    }
  });
});

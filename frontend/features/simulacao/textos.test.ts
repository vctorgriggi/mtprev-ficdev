import { describe, expect, it } from 'vitest';

import { anosEMeses, dataCurta, mesEAno } from './textos';

describe('anosEMeses', () => {
  it('arredonda o exigido para cima e o que a pessoa tem para baixo', () => {
    expect(anosEMeses(27.53, 'cima')).toBe('27 anos e 7 meses');
    expect(anosEMeses(27.53, 'baixo')).toBe('27 anos e 6 meses');
  });

  it('ano redondo não ganha mês pelo erro do ponto flutuante', () => {
    expect(anosEMeses(30, 'cima')).toBe('30 anos');
    expect(anosEMeses(35.0, 'cima')).toBe('35 anos');
  });

  it('singular e só meses', () => {
    expect(anosEMeses(1.09, 'baixo')).toBe('1 ano e 1 mês');
    expect(anosEMeses(0.5, 'baixo')).toBe('6 meses');
  });
});

describe('datas da API', () => {
  it('lê "AAAA-MM-DD" sem passar pelo fuso', () => {
    expect(mesEAno('2032-05-01')).toBe('maio de 2032');
    expect(dataCurta('2032-05-01')).toBe('01/05/2032');
  });
});

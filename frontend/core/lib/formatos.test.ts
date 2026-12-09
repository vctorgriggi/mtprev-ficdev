import { describe, expect, it } from 'vitest';

import { cpf, data, dataHora, haQuantoTempo, ouTraco, TRACO } from './formatos';

describe('formatos', () => {
  it('mostra a hora de Cuiabá, não a do servidor', () => {
    expect(dataHora('2026-12-08T03:30:00Z')).toBe('07/12/2026, 23:30');
  });

  it('mostra o CPF com pontos e traço', () => {
    expect(cpf('00000000101')).toBe('000.000.001-01');
    expect(cpf('123')).toBe('123');
  });

  it('mostra a data sem hora da API no formato daqui', () => {
    expect(data('2026-05-01')).toBe('01/05/2026');
    expect(data(null)).toBe(TRACO);
    expect(data('01/05/2026')).toBe(TRACO);
  });

  it('sem data, ou com data que não se lê, mostra traço', () => {
    expect(dataHora(null)).toBe(TRACO);
    expect(dataHora('')).toBe(TRACO);
    expect(dataHora('ontem')).toBe(TRACO);
  });

  it('conta os dias pelo calendário de Cuiabá', () => {
    const agora = new Date('2026-12-09T03:30:00Z'); // 08/12, 23:30 em Cuiabá
    expect(haQuantoTempo('2026-12-08T04:30:00Z', agora)).toBe('hoje');
    expect(haQuantoTempo('2026-12-08T03:30:00Z', agora)).toBe('ontem');
    expect(haQuantoTempo('2026-11-28T15:00:00Z', agora)).toBe('há 10 dias');
  });

  it('troca vazio por traço', () => {
    expect(ouTraco(null)).toBe(TRACO);
    expect(ouTraco('  ')).toBe(TRACO);
    expect(ouTraco(0)).toBe('0');
  });
});

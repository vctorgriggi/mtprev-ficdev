import { describe, expect, it } from 'vitest';

import { EXTENSOES_ACEITAS } from './anexos';
import { duracao, formatoDaGravacao } from './gravacao';

describe('formatoDaGravacao', () => {
  it('prefere webm e cai para mp4 no Safari', () => {
    expect(formatoDaGravacao(() => true)?.extensao).toBe('.webm');
    expect(formatoDaGravacao((m) => m === 'audio/mp4')?.extensao).toBe('.m4a');
    expect(formatoDaGravacao(() => false)).toBeNull();
  });

  it('só grava em extensão que o anexo aceita', () => {
    for (const mime of [
      'audio/webm;codecs=opus',
      'audio/ogg;codecs=opus',
      'audio/mp4',
    ]) {
      const f = formatoDaGravacao((m) => m === mime);
      expect(EXTENSOES_ACEITAS).toContain(f?.extensao);
    }
  });
});

describe('duracao', () => {
  it('mostra minutos e segundos', () => {
    expect(duracao(0)).toBe('0:00');
    expect(duracao(65.4)).toBe('1:05');
  });
});

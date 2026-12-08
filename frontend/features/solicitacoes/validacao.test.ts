import { describe, expect, it } from 'vitest';

import {
  erroNaJustificativa,
  erroNaMinuta,
  validarConsulta,
  validarPedido,
} from './validacao';

describe('validarPedido', () => {
  it('aceita e normaliza', () => {
    const r = validarPedido({
      servico: 'MTP05',
      texto: '  Preciso da CTC  ',
      cpf: '123.456.789-00',
    });
    expect(r).toEqual({
      ok: true,
      dados: { servico: 'MTP05', texto: 'Preciso da CTC', cpf: '12345678900' },
    });
  });

  it('CPF vazio vira null', () => {
    const r = validarPedido({
      servico: 'MTP01',
      texto: 'Quero me aposentar',
      cpf: '',
    });
    expect(r.ok && r.dados.cpf).toBeNull();
  });

  it('aponta cada campo inválido', () => {
    const r = validarPedido({ servico: 'MTP99', texto: 'a', cpf: '123' });
    expect(r).toEqual({
      ok: false,
      erros: {
        servico: 'Escolha o serviço.',
        texto: 'Conte em poucas palavras o que você precisa.',
        cpf: 'O CPF tem 11 números.',
      },
    });
  });
});

describe('validarConsulta', () => {
  it('aceita o código como o cidadão digitar', () => {
    expect(
      validarConsulta({ protocolo: ' mtp-2026-000001 ', codigo: 'k7qx m4pt' }),
    ).toEqual({
      ok: true,
      dados: { protocolo: 'MTP-2026-000001', codigo: 'K7QX-M4PT' },
    });
  });

  it('recusa símbolo fora do alfabeto e protocolo malformado', () => {
    const r = validarConsulta({ protocolo: '123', codigo: 'K7QX-M4P0' });
    expect(r.ok).toBe(false);
    expect(!r.ok && Object.keys(r.erros).sort()).toEqual([
      'codigo',
      'protocolo',
    ]);
  });
});

describe('erroNaJustificativa', () => {
  it('aprovar dispensa justificativa', () => {
    expect(erroNaJustificativa('aprovada', '  ')).toBeNull();
  });

  it('as outras decisões exigem justificativa', () => {
    expect(erroNaJustificativa('reprovada', '   ')).toMatch(/motivo/);
    expect(erroNaJustificativa('em_correcao', 'Fonte errada.')).toBeNull();
  });

  it('limita o tamanho', () => {
    expect(erroNaJustificativa('reprovada', 'x'.repeat(2001))).toMatch(/2.000/);
  });
});

describe('erroNaMinuta', () => {
  it('recusa minuta vazia ou só com espaços', () => {
    expect(erroNaMinuta('   ')).toMatch(/Escreva/);
  });

  it('aceita texto e limita o tamanho', () => {
    expect(erroNaMinuta('Resposta revisada.')).toBeNull();
    expect(erroNaMinuta('x'.repeat(5001))).toMatch(/5.000/);
  });
});

import { describe, expect, it } from 'vitest';

import { validarPedido } from './validacao';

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

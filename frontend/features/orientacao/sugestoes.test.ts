import { describe, expect, it } from 'vitest';

import { SUGESTOES_GERAIS, sugestoesDaPagina } from './sugestoes';

const CATALOGO = { MTP03: 'Quem tem direito à pensão por morte?' };

describe('sugestões do chat por página', () => {
  it('na página de um serviço, a pergunta do catálogo vem primeiro', () => {
    expect(sugestoesDaPagina('/servicos/MTP03', CATALOGO)).toEqual([
      'Quem tem direito à pensão por morte?',
      'Como acompanho meu pedido depois de enviar?',
      'Posso fazer o pedido por outra pessoa?',
    ]);
  });

  it('serviço sem pergunta no catálogo cai nas gerais', () => {
    expect(sugestoesDaPagina('/servicos/MTP99', CATALOGO)).toEqual([
      ...SUGESTOES_GERAIS,
    ]);
  });

  it('o assunto da página escolhe as perguntas', () => {
    expect(sugestoesDaPagina('/simulador', {})[0]).toMatch(/aposentadoria/);
    expect(
      sugestoesDaPagina('/minha-area/pedidos/MTP-2026-000001', {})[0],
    ).toMatch(/análise/);
    expect(sugestoesDaPagina('/acompanhar', {})[1]).toMatch(/pendência/);
  });

  it('o resto do site usa as gerais, sem repetir nem passar de três', () => {
    expect(sugestoesDaPagina('/', {})).toEqual([...SUGESTOES_GERAIS]);
    expect(sugestoesDaPagina('/servicosX', CATALOGO)).toEqual([
      ...SUGESTOES_GERAIS,
    ]);
    expect(sugestoesDaPagina('/acompanhar', {})).toHaveLength(3);
  });
});

import { describe, expect, it } from 'vitest';

import { type DetalheCru, paraAndamento, paraDetalhe } from './mapper';

const cru: DetalheCru = {
  protocolo: 'MTP-2026-000001',
  servico_codigo: 'MTP03',
  situacao: 'aguardando_complementacao',
  canal: 'portal',
  criada_em: '2026-12-08T12:00:00Z',
  atualizada_em: '2026-12-08T13:00:00Z',
  texto_original: 'Texto com dado pessoal',
  historico: [
    {
      de: null,
      para: 'recebida',
      ator_tipo: 'solicitante',
      perfil: null,
      justificativa: null,
      em: '2026-12-08T12:00:00Z',
    },
    {
      de: 'aguardando_revisao',
      para: 'aguardando_complementacao',
      ator_tipo: 'humano',
      perfil: 'atendente',
      justificativa: 'Nota interna',
      em: '2026-12-08T13:00:00Z',
    },
  ],
};

describe('mapper de solicitações', () => {
  it('o painel recebe histórico com ator e justificativa', () => {
    const detalhe = paraDetalhe(cru);
    expect(detalhe.texto).toBe('Texto com dado pessoal');
    expect(detalhe.historico[1]).toMatchObject({
      ator: 'humano',
      justificativa: 'Nota interna',
    });
  });

  it('o andamento público não leva texto, ator nem justificativa', () => {
    const andamento = paraAndamento(cru);
    const serializado = JSON.stringify(andamento);
    expect(serializado).not.toContain('Texto com dado pessoal');
    expect(serializado).not.toContain('Nota interna');
    expect(serializado).not.toContain('atendente');
    expect(andamento.etapas.map((e) => e.situacao)).toEqual([
      'recebida',
      'aguardando_complementacao',
    ]);
  });
});

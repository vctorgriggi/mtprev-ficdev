import { describe, expect, it } from 'vitest';

import {
  type AndamentoCru,
  type DetalheCru,
  paraAndamento,
  paraDetalhe,
} from './mapper';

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

  it('o andamento público vira etapas com situação e data', () => {
    const andamentoCru: AndamentoCru = {
      protocolo: cru.protocolo,
      servico_codigo: cru.servico_codigo,
      situacao: cru.situacao,
      criada_em: cru.criada_em,
      etapas: cru.historico.map((h) => ({ situacao: h.para, em: h.em })),
    };
    expect(paraAndamento(andamentoCru).etapas).toEqual([
      { situacao: 'recebida', em: '2026-12-08T12:00:00Z' },
      { situacao: 'aguardando_complementacao', em: '2026-12-08T13:00:00Z' },
    ]);
  });
});

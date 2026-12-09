import { describe, expect, it } from 'vitest';

import {
  type AndamentoCru,
  type DetalheCru,
  paraAndamento,
  paraDetalhe,
  paraRecusas,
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
  arquivos: [
    {
      id: 7,
      nome_original: 'certidao.pdf',
      tipo_mime: 'application/pdf',
      tamanho_bytes: 2048,
      criado_em: '2026-12-08T12:00:00Z',
      complementacao_id: null,
    },
    {
      id: 8,
      nome_original: 'vinculo.pdf',
      tipo_mime: 'application/pdf',
      tamanho_bytes: 1024,
      criado_em: '2026-12-08T14:00:00Z',
      complementacao_id: 3,
    },
  ],
  complementacoes: [
    {
      id: 3,
      texto: 'Segue o documento do vínculo.',
      pendencias: ['Documento que comprove o vínculo'],
      criada_em: '2026-12-08T14:00:00Z',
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
    expect(detalhe.anexos.map((a) => [a.nome, a.complementacaoId])).toEqual([
      ['certidao.pdf', null],
      ['vinculo.pdf', 3],
    ]);
    expect(detalhe.complementacoes).toEqual([
      {
        id: 3,
        texto: 'Segue o documento do vínculo.',
        pendencias: ['Documento que comprove o vínculo'],
        em: '2026-12-08T14:00:00Z',
      },
    ]);
  });

  it('o painel recebe a minuta com fontes e revisão', () => {
    const detalhe = paraDetalhe({
      ...cru,
      dicionario: {
        esquema_versao: 1,
        protocolo: cru.protocolo,
        categoria: 'MTP03',
        versao: 2,
        situacao: 'reprovada',
        minuta_resposta: 'Texto da minuta',
        fontes: [
          {
            documento_id: 'MTPREV-DOC-03',
            titulo: 'Ficha da pensão',
            pagina: 2,
            trecho: 'certidão de óbito',
          },
          {
            documento_id: 'MTPREV-DOC-09',
            titulo: 'LC 560/2014',
            secao: 'Art. 2º',
            trecho: 'gestão única',
          },
        ],
        pendencias: [{ descricao: 'Falta a certidão' }],
        revisao: {
          decisao: 'reprovada',
          responsavel_id: 'analista',
          perfil: 'analista_beneficios',
          em: '2026-12-08T14:00:00Z',
          versao_revisada: 2,
          justificativa: 'Fonte errada',
        },
      },
    });
    expect(detalhe.minuta).toMatchObject({
      versao: 2,
      texto: 'Texto da minuta',
      fontes: [
        { documento: 'MTPREV-DOC-03', versao: null, pagina: 2, secao: null },
        { documento: 'MTPREV-DOC-09', pagina: null, secao: 'Art. 2º' },
      ],
      pendencias: ['Falta a certidão'],
      revisao: { decisao: 'reprovada', justificativa: 'Fonte errada' },
    });
    expect(paraDetalhe(cru).minuta).toBeNull();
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

  it('as pendências só chegam ao cidadão quando o pedido espera por ele', () => {
    const base: AndamentoCru = {
      protocolo: cru.protocolo,
      servico_codigo: cru.servico_codigo,
      situacao: 'aguardando_revisao',
      criada_em: cru.criada_em,
      etapas: [],
      pendencias: ['Falta a certidão'],
    };
    // Antes da complementação, a lista é proposta do agente que ninguém revisou.
    expect(paraAndamento(base).pendencias).toEqual([]);
    expect(
      paraAndamento({ ...base, situacao: 'aguardando_complementacao' })
        .pendencias,
    ).toEqual(['Falta a certidão']);
  });
});

describe('paraRecusas', () => {
  it('lê os anexos recusados do 422', () => {
    expect(
      paraRecusas({
        arquivos: [
          { indice: 1, nome: 'foto.pdf', motivo: 'extensao_nao_confere' },
        ],
      }),
    ).toEqual([{ nome: 'foto.pdf', motivo: 'extensao_nao_confere' }]);
  });

  it('422 de outra coisa não vira recusa de anexo', () => {
    expect(
      paraRecusas([{ type: 'missing', loc: ['body', 'texto'] }]),
    ).toBeNull();
    expect(paraRecusas(undefined)).toBeNull();
    expect(
      paraRecusas({ arquivos: [{ nome: 'x.pdf', motivo: 'inventado' }] }),
    ).toBeNull();
  });
});

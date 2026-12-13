import { describe, expect, it } from 'vitest';

import { aguardamRevisao, filtroDaUrl, urlDaLista } from './lista';
import type { ResumoRelatorio, SituacaoRelatorio } from './tipos';

const resumo = (id: number, situacao: SituacaoRelatorio): ResumoRelatorio => ({
  id,
  situacao,
  filtros: {
    de: null,
    ate: null,
    categoria: null,
    situacao: null,
    servico: null,
    situacaoSolicitacao: null,
  },
  versaoDados: 'atendimentos: 1 lote(s)',
  versaoAtual: 1,
  criadoPor: 'Ana',
  criadoEm: '2026-12-10T12:00:00Z',
  atualizadoEm: '2026-12-10T12:00:00Z',
});

describe('lista de relatórios', () => {
  it('lê a URL e volta ao padrão no que não reconhece', () => {
    expect(filtroDaUrl({ situacao: 'aprovado', pagina: '2' })).toMatchObject({
      situacao: 'aprovado',
      pagina: 2,
    });
    expect(filtroDaUrl({ situacao: 'deferido', pagina: '-1' })).toMatchObject({
      situacao: '',
      pagina: 1,
    });
  });

  it('escreve na URL só o que foge do padrão', () => {
    expect(urlDaLista(filtroDaUrl({}))).toBe('/painel/relatorios');
    expect(urlDaLista({ ...filtroDaUrl({}), situacao: 'em_revisao' })).toBe(
      '/painel/relatorios?situacao=em_revisao',
    );
  });

  it('conta como fila o que está em revisão ou em correção', () => {
    expect(
      aguardamRevisao([
        resumo(1, 'em_revisao'),
        resumo(2, 'em_correcao'),
        resumo(3, 'aprovado'),
        resumo(4, 'reprovado'),
      ]),
    ).toBe(2);
  });
});

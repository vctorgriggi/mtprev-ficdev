import type { components } from '@/core/api/esquema';
import type { Igual } from '@/core/lib/tipos';

import type {
  Decisao,
  Filtros,
  Quadro,
  Relatorio,
  ResumoRelatorio,
  SituacaoAtendimento,
  SituacaoRelatorio,
  TipoColuna,
} from './tipos';

type Esquemas = components['schemas'];
export type RelatorioCru = Esquemas['Relatorio'];
export type ResumoRelatorioCru = Esquemas['ResumoRelatorio'];
export type FiltrosCru = Esquemas['Filtros'];
export type DecisaoCru = Esquemas['DecisaoSobreRelatorio'];
export type EdicaoCru = Esquemas['EdicaoDoTexto'];
type QuadroCru = Esquemas['Quadro'];

// Falha no typecheck se a API mudar as listas; os rótulos são Record e acompanham.
const _situacoes: Igual<Esquemas['SituacaoRelatorio'], SituacaoRelatorio> =
  true;
const _decisoes: Igual<Esquemas['DecisaoRelatorio'], Decisao> = true;
const _atendimento: Igual<
  Esquemas['SituacaoAtendimento'],
  SituacaoAtendimento
> = true;
const _colunas: Igual<Esquemas['Coluna']['tipo'], TipoColuna> = true;

const paraFiltros = (cru: FiltrosCru): Filtros => ({
  de: cru.de ?? null,
  ate: cru.ate ?? null,
  categoria: cru.categoria ?? null,
  situacao: cru.situacao ?? null,
  servico: cru.servico ?? null,
  situacaoSolicitacao: cru.situacao_solicitacao ?? null,
});

export const paraCru = (f: Filtros): FiltrosCru => ({
  de: f.de,
  ate: f.ate,
  categoria: f.categoria,
  situacao: f.situacao,
  servico: f.servico,
  situacao_solicitacao: f.situacaoSolicitacao,
});

export const paraQuadro = (cru: QuadroCru): Quadro => ({
  nome: cru.nome,
  titulo: cru.titulo,
  descricao: cru.descricao,
  colunas: cru.colunas,
  linhas: cru.linhas,
  denominador: cru.denominador,
  tratamento: cru.tratamento,
});

export const paraResumo = (cru: ResumoRelatorioCru): ResumoRelatorio => ({
  id: cru.id,
  situacao: cru.situacao,
  filtros: paraFiltros(cru.filtros),
  versaoDados: cru.versao_dados,
  versaoAtual: cru.versao_atual,
  criadoPor: cru.criado_por,
  criadoEm: cru.criado_em,
  atualizadoEm: cru.atualizado_em,
});

export const paraRelatorio = (cru: RelatorioCru): Relatorio => ({
  ...paraResumo(cru),
  texto: cru.texto,
  alertas: cru.alertas,
  quadros: cru.quadros.map(paraQuadro),
  autores: cru.autores,
  versoes: cru.versoes.map((v) => ({
    numero: v.numero,
    texto: v.texto,
    doAgente: v.autor === 'agente',
    editadoPor: v.editado_por,
    alertas: v.alertas,
    criadaEm: v.criada_em,
  })),
  revisoes: cru.revisoes.map((r) => ({
    versao: r.versao,
    decisao: r.decisao,
    justificativa: r.justificativa ?? null,
    revisor: r.revisor,
    em: r.em,
  })),
});

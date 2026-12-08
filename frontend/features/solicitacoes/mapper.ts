import type { components } from '@/core/api/esquema';
import type { Igual } from '@/core/lib/tipos';

import type {
  Andamento,
  Ator,
  Canal,
  Situacao,
  SolicitacaoDetalhe,
  SolicitacaoResumo,
} from './tipos';

type Esquemas = components['schemas'];
export type ResumoCru = Esquemas['SolicitacaoResumo'];
export type DetalheCru = Esquemas['SolicitacaoDetalhe'];
export type AndamentoCru = Esquemas['AndamentoPublico'];
export type NovaSolicitacaoCru = Esquemas['NovaSolicitacao'];
export type RegistradaCru = Esquemas['SolicitacaoRegistrada'];
export type ConsultaCru = Esquemas['ConsultaAndamento'];

// Falham no typecheck se a API mudar a lista; os rótulos são Record e acompanham.
const _situacoes: Igual<Esquemas['SituacaoSolicitacao'], Situacao> = true;
const _canais: Igual<Esquemas['Canal'], Canal> = true;
const _atores: Igual<Esquemas['TipoAtor'], Ator> = true;

export const paraResumo = (cru: ResumoCru): SolicitacaoResumo => ({
  protocolo: cru.protocolo,
  servico: cru.servico_codigo,
  situacao: cru.situacao,
  canal: cru.canal,
  criadaEm: cru.criada_em,
  atualizadaEm: cru.atualizada_em,
});

export const paraDetalhe = (cru: DetalheCru): SolicitacaoDetalhe => ({
  ...paraResumo(cru),
  texto: cru.texto_original,
  historico: cru.historico.map((h) => ({
    de: h.de,
    para: h.para,
    ator: h.ator_tipo,
    perfil: h.perfil,
    justificativa: h.justificativa,
    em: h.em,
  })),
});

export const paraAndamento = (cru: AndamentoCru): Andamento => ({
  protocolo: cru.protocolo,
  servico: cru.servico_codigo,
  situacao: cru.situacao,
  criadaEm: cru.criada_em,
  etapas: cru.etapas.map((e) => ({ situacao: e.situacao, em: e.em })),
});

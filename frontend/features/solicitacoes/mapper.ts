import type { components } from '@/core/api/esquema';
import type { Igual } from '@/core/lib/tipos';

import type {
  Andamento,
  Ator,
  Canal,
  Decisao,
  Minuta,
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
export type DecisaoCru = Esquemas['DecisaoRevisao'];
export type EdicaoCru = Esquemas['EdicaoMinuta'];
type DicionarioCru = Esquemas['DicionarioResposta'];

// Falham no typecheck se a API mudar a lista; os rótulos são Record e acompanham.
const _situacoes: Igual<Esquemas['SituacaoSolicitacao'], Situacao> = true;
const _canais: Igual<Esquemas['Canal'], Canal> = true;
const _atores: Igual<Esquemas['TipoAtor'], Ator> = true;
const _decisoes: Igual<DecisaoCru['decisao'], Decisao> = true;

export const paraMinuta = (cru: DicionarioCru): Minuta => ({
  versao: cru.versao,
  texto: cru.minuta_resposta ?? null,
  conclusao: cru.resultado_proposto?.conclusao ?? null,
  fontes: (cru.fontes ?? []).map((f) => ({
    documento: f.documento_id,
    titulo: f.titulo,
    versao: f.versao ?? null,
    pagina: f.pagina ?? null,
    secao: f.secao ?? null,
    trecho: f.trecho,
  })),
  verificacoes: (cru.verificacoes ?? []).map((v) => ({
    regra: v.regra,
    resultado: v.resultado,
    detalhe: v.detalhe ?? '',
  })),
  pendencias: (cru.pendencias ?? []).map((p) => p.descricao),
  revisao: cru.revisao
    ? {
        decisao: cru.revisao.decisao,
        responsavel: cru.revisao.responsavel_id,
        em: cru.revisao.em,
        justificativa: cru.revisao.justificativa ?? null,
      }
    : null,
  edicao: cru.edicao
    ? { responsavel: cru.edicao.responsavel_id, em: cru.edicao.em }
    : null,
});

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
  minuta: cru.dicionario ? paraMinuta(cru.dicionario) : null,
});

export const paraAndamento = (cru: AndamentoCru): Andamento => ({
  protocolo: cru.protocolo,
  servico: cru.servico_codigo,
  situacao: cru.situacao,
  criadaEm: cru.criada_em,
  etapas: cru.etapas.map((e) => ({ situacao: e.situacao, em: e.em })),
  resposta: cru.resposta ?? null,
  fontes: cru.fontes ?? [],
  // Só quando o pedido espera o cidadão; antes disso a lista ainda não passou por revisão.
  pendencias:
    cru.situacao === 'aguardando_complementacao' ? (cru.pendencias ?? []) : [],
});

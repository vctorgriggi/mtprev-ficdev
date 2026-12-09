import type { components } from '@/core/api/esquema';
import type { Igual } from '@/core/lib/tipos';
import { paraAndamento } from '@/features/solicitacoes/mapper';

import type {
  AvaliacaoDoAtendimento,
  MeuAndamento,
  MeuPedido,
  Nota,
  SeguradoLogado,
  SessaoDoSegurado,
} from './tipos';

type Esquemas = components['schemas'];
export type SeguradoCru = Esquemas['SeguradoLogado'];
export type SessaoCru = Esquemas['SessaoSeguradoAberta'];
export type CredenciaisCru = Esquemas['CredenciaisSegurado'];
export type MeuPedidoCru = Esquemas['MinhaSolicitacao'];
export type NovoPedidoCru = Esquemas['NovaSolicitacaoDoSegurado'];
export type ComplementacaoCru = Esquemas['ComplementacaoDoSegurado'];
export type MeuAndamentoCru = Esquemas['MeuAndamento'];
export type NovaAvaliacaoCru = Esquemas['NovaAvaliacao'];
export type AvaliacaoCru = Esquemas['AvaliacaoDoAtendimento'];

// Falha no typecheck se a API mudar a escala; os rótulos são Record e acompanham.
const _notas: Igual<Esquemas['Avaliacao'], Nota> = true;

export const paraSegurado = (cru: SeguradoCru): SeguradoLogado => ({
  nome: cru.nome,
});

export const paraSessao = (cru: SessaoCru): SessaoDoSegurado => ({
  token: cru.token,
  expiraEm: new Date(cru.expira_em),
  segurado: paraSegurado(cru.segurado),
});

export const paraMeuPedido = (cru: MeuPedidoCru): MeuPedido => ({
  protocolo: cru.protocolo,
  servico: cru.servico_codigo,
  etapa: cru.etapa,
  criadaEm: cru.criada_em,
  atualizadaEm: cru.atualizada_em,
});

export const paraAvaliacao = (cru: AvaliacaoCru): AvaliacaoDoAtendimento => ({
  nota: cru.nota,
  comentario: cru.comentario ?? null,
  criadaEm: cru.criada_em,
});

export const paraMeuAndamento = (cru: MeuAndamentoCru): MeuAndamento => ({
  ...paraAndamento(cru),
  avaliacao: cru.avaliacao ? paraAvaliacao(cru.avaliacao) : null,
});

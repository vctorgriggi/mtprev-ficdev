import type { components } from '@/core/api/esquema';

import type { MeuPedido, SeguradoLogado, SessaoDoSegurado } from './tipos';

type Esquemas = components['schemas'];
export type SeguradoCru = Esquemas['SeguradoLogado'];
export type SessaoCru = Esquemas['SessaoSeguradoAberta'];
export type CredenciaisCru = Esquemas['CredenciaisSegurado'];
export type MeuPedidoCru = Esquemas['MinhaSolicitacao'];
export type NovoPedidoCru = Esquemas['NovaSolicitacaoDoSegurado'];
export type ComplementacaoCru = Esquemas['ComplementacaoDoSegurado'];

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

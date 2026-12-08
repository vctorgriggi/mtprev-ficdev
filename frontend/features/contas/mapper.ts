import type { components } from '@/core/api/esquema';

import type { Conta } from './tipos';

type Esquemas = components['schemas'];
export type ContaCru = Esquemas['ContaPainel'];
export type NovaContaCru = Esquemas['NovaConta'];
export type ContaCriadaCru = Esquemas['ContaCriada'];
export type AlteracaoCru = Esquemas['AlteracaoConta'];
export type SenhaTemporariaCru = Esquemas['SenhaTemporaria'];

export const paraConta = (cru: ContaCru): Conta => ({
  login: cru.login,
  nome: cru.nome,
  perfil: cru.perfil,
  ativo: cru.ativo,
  trocaSenhaPendente: cru.troca_senha_pendente,
  ultimoAcessoEm: cru.ultimo_acesso_em ?? null,
  criadoEm: cru.criado_em,
});

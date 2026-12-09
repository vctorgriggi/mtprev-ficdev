import type { components } from '@/core/api/esquema';
import type { Igual } from '@/core/lib/tipos';

import type { Perfil, SessaoAberta, UsuarioLogado } from './tipos';

type Esquemas = components['schemas'];
export type UsuarioCru = Esquemas['UsuarioLogado'];
export type SessaoCru = Esquemas['SessaoAberta'];
export type CredenciaisCru = Esquemas['Credenciais'];
export type TrocaSenhaCru = Esquemas['TrocaSenha'];
export type NovoNomeCru = Esquemas['NovoNome'];
export type TrocaDeDemonstracaoCru = Esquemas['TrocaDeDemonstracao'];

// Falha no typecheck se a API mudar a lista de perfis.
const _perfis: Igual<Esquemas['Perfil'], Perfil> = true;

export const paraUsuario = (cru: UsuarioCru): UsuarioLogado => ({
  login: cru.login,
  nome: cru.nome,
  perfil: cru.perfil,
  trocaSenhaPendente: cru.troca_senha_pendente,
  demonstracao: cru.demonstracao,
});

export const paraSessao = (cru: SessaoCru): SessaoAberta => ({
  token: cru.token,
  expiraEm: new Date(cru.expira_em),
  usuario: paraUsuario(cru.usuario),
});

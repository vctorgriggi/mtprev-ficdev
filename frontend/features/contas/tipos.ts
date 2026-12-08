import type { Perfil } from '@/features/autenticacao/tipos';

export interface Conta {
  login: string;
  nome: string;
  perfil: Perfil;
  ativo: boolean;
  trocaSenhaPendente: boolean;
  ultimoAcessoEm: string | null;
  criadoEm: string;
}

export interface NovaConta {
  login: string;
  nome: string;
  perfil: Perfil;
}

/** O login da API: minúsculas, números e `.`, `_`, `-`; de 3 a 60, começando por letra ou número. */
export const LOGIN = /^[a-z0-9][a-z0-9._-]{2,59}$/;

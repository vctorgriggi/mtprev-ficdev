export const PERFIS = [
  'atendente',
  'analista_beneficios',
  'analista_gestao',
  'gestor',
  'curador_acervo',
  'auditor',
  'admin',
] as const;
export type Perfil = (typeof PERFIS)[number];

/** Rótulo do perfil na tela; o código autoriza pelo perfil, nunca pelo rótulo. */
export const ROTULO_PERFIL: Record<Perfil, string> = {
  atendente: 'Atendimento',
  analista_beneficios: 'Análise de benefícios',
  analista_gestao: 'Gestão estratégica',
  gestor: 'Gestão',
  curador_acervo: 'Curadoria do acervo',
  auditor: 'Controle interno',
  admin: 'Administração',
};

export interface UsuarioLogado {
  login: string;
  nome: string;
  perfil: Perfil;
}

export interface SessaoAberta {
  token: string;
  expiraEm: Date;
  usuario: UsuarioLogado;
}

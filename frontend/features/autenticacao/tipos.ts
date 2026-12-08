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

/** O que cada perfil faz, do plano do produto (§2); aparece onde o perfil é escolhido. */
export const DESCRICAO_PERFIL: Record<Perfil, string> = {
  atendente:
    'Tria, pede complementação e responde dúvidas. Não aprova resposta.',
  analista_beneficios:
    'Analisa a solicitação, edita a minuta e aprova ou reprova a resposta individual.',
  analista_gestao: 'Gera e aprova ou reprova o relatório gerencial.',
  gestor:
    'Vê o dashboard e os relatórios aprovados. Não aprova resposta individual.',
  curador_acervo:
    'Cadastra, autoriza, versiona, indexa e exclui documentos do acervo.',
  auditor:
    'Somente leitura: trilha por protocolo, execuções do agente e custos.',
  admin: 'Cria contas do painel e define o perfil de cada uma.',
};

/**
 * As áreas do painel que cada perfil abre, na ordem do menu; a primeira é onde ele cai ao
 * entrar. A API decide o acesso de verdade; isto só evita mostrar o que ela recusaria.
 */
export const AREAS_DO_PERFIL: Record<Perfil, readonly string[]> = {
  atendente: ['/painel/solicitacoes'],
  analista_beneficios: ['/painel/solicitacoes'],
  auditor: ['/painel/solicitacoes'],
  admin: ['/painel/contas'],
  analista_gestao: [],
  gestor: [],
  curador_acervo: [],
};

export const inicioDoPerfil = (perfil: Perfil): string =>
  AREAS_DO_PERFIL[perfil][0] ?? '/painel';

export interface UsuarioLogado {
  login: string;
  nome: string;
  perfil: Perfil;
  trocaSenhaPendente: boolean;
}

export interface SessaoAberta {
  token: string;
  expiraEm: Date;
  usuario: UsuarioLogado;
}

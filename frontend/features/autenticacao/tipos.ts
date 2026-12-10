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
  analista_gestao: ['/painel/relatorios'],
  gestor: ['/painel/relatorios'],
  curador_acervo: ['/painel/acervo'],
};

/**
 * Quem abre o dashboard de indicadores (RF07). Ele roda fora do Next, em `/painel/dashboard`: não
 * é área (o login não leva até lá), é link de página inteira. A API decide.
 */
export const VEEM_O_DASHBOARD: readonly Perfil[] = [
  'gestor',
  'analista_gestao',
];

export const inicioDoPerfil = (perfil: Perfil): string =>
  AREAS_DO_PERFIL[perfil][0] ?? '/painel';

/** Minha conta: todo perfil abre. */
const CONTA = '/painel/conta';

/**
 * Depois de entrar: o link que a pessoa tinha aberto, se for uma tela do painel que o perfil
 * abre; qualquer outra coisa (outro site, área de outro perfil) leva ao início do perfil.
 */
export function destinoAposEntrar(
  volta: string | null | undefined,
  perfil: Perfil,
): string {
  const inicio = inicioDoPerfil(perfil);
  if (!volta?.startsWith('/painel/')) return inicio;
  const caminho = volta.split(/[?#]/)[0];
  const abre = [...AREAS_DO_PERFIL[perfil], CONTA].some(
    (area) => caminho === area || caminho.startsWith(`${area}/`),
  );
  return abre ? volta : inicio;
}

export interface UsuarioLogado {
  login: string;
  nome: string;
  perfil: Perfil;
  trocaSenhaPendente: boolean;
  /** Conta de demonstração: troca de perfil pelo menu, sem novo login. */
  demonstracao: boolean;
}

export interface SessaoAberta {
  token: string;
  expiraEm: Date;
  usuario: UsuarioLogado;
}

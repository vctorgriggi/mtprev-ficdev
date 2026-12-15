import { LEEM_A_TRILHA } from '@/features/auditoria/tipos';
import {
  AREAS_DO_PERFIL,
  type Perfil,
  PERFIS_DE_CONTA,
  VEEM_O_DASHBOARD,
} from '@/features/autenticacao/tipos';
import { REVISAM_RELATORIO } from '@/features/relatorios/tipos';
import {
  DECISOES_DO_PERFIL,
  EDITAM_MINUTA,
  REPROCESSAM,
} from '@/features/solicitacoes/tipos';

/**
 * O que cada perfil faz no painel. Cada linha chama as mesmas regras que mostram ou escondem os
 * controles nas telas: a tabela não tem regra própria para se desatualizar. A API decide.
 */
export const CAPACIDADES: readonly {
  rotulo: string;
  pode: (perfil: Perfil) => boolean;
}[] = [
  {
    rotulo: 'Ver a fila e a ficha das solicitações',
    pode: (p) => AREAS_DO_PERFIL[p].includes('/painel/solicitacoes'),
  },
  {
    rotulo: 'Pedir complementação ao solicitante',
    pode: (p) =>
      DECISOES_DO_PERFIL[p]?.includes('aguardando_complementacao') ?? false,
  },
  {
    rotulo: 'Pôr de volta na fila um pedido com erro',
    pode: (p) => REPROCESSAM.includes(p),
  },
  { rotulo: 'Reescrever a minuta', pode: (p) => EDITAM_MINUTA.includes(p) },
  {
    rotulo: 'Aprovar, reprovar ou devolver a resposta para correção',
    pode: (p) => DECISOES_DO_PERFIL[p]?.includes('aprovada') ?? false,
  },
  {
    rotulo: 'Ler a trilha de auditoria: execuções do agente, tempos e custos',
    pode: (p) => LEEM_A_TRILHA.includes(p),
  },
  {
    rotulo: 'Cuidar do acervo: atualizar, suspender e autorizar documentos',
    pode: (p) => AREAS_DO_PERFIL[p].includes('/painel/acervo'),
  },
  {
    rotulo: 'Ver o dashboard de indicadores',
    pode: (p) => VEEM_O_DASHBOARD.includes(p),
  },
  {
    rotulo: 'Ler os relatórios gerenciais aprovados',
    pode: (p) => AREAS_DO_PERFIL[p].includes('/painel/relatorios'),
  },
  {
    rotulo: 'Gerar, editar e aprovar ou reprovar o relatório gerencial',
    pode: (p) => REVISAM_RELATORIO.includes(p),
  },
  {
    rotulo: 'Criar contas e definir o perfil de cada uma',
    pode: (p) => AREAS_DO_PERFIL[p].includes('/painel/contas'),
  },
];

const temTela = (p: Perfil) =>
  AREAS_DO_PERFIL[p].length > 0 || VEEM_O_DASHBOARD.includes(p);

/**
 * As colunas da tabela: os perfis que já têm tela, no painel ou no dashboard. A tabela explica os
 * papéis do produto; o coringa da apresentação faz tudo e fica fora.
 */
export const PERFIS_COM_TELA = PERFIS_DE_CONTA.filter(temTela);

/** Os perfis cuja tela ainda não existe: a tabela os cita à parte, em vez de uma coluna vazia. */
export const PERFIS_SEM_TELA = PERFIS_DE_CONTA.filter((p) => !temTela(p));

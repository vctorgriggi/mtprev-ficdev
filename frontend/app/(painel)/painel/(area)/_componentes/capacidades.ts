import {
  AREAS_DO_PERFIL,
  type Perfil,
  PERFIS,
} from '@/features/autenticacao/tipos';
import {
  DECISOES_DO_PERFIL,
  EDITA_MINUTA,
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
  { rotulo: 'Reescrever a minuta', pode: (p) => p === EDITA_MINUTA },
  {
    rotulo: 'Aprovar, reprovar ou devolver a resposta para correção',
    pode: (p) => DECISOES_DO_PERFIL[p]?.includes('aprovada') ?? false,
  },
  {
    rotulo: 'Cuidar do acervo: atualizar, suspender e autorizar documentos',
    pode: (p) => AREAS_DO_PERFIL[p].includes('/painel/acervo'),
  },
  {
    rotulo: 'Criar contas e definir o perfil de cada uma',
    pode: (p) => AREAS_DO_PERFIL[p].includes('/painel/contas'),
  },
];

/** As colunas da tabela: os perfis que já têm área no painel. */
export const PERFIS_COM_TELA = PERFIS.filter(
  (p) => AREAS_DO_PERFIL[p].length > 0,
);

/** Os perfis cuja área ainda não existe: a tabela os cita à parte, em vez de uma coluna vazia. */
export const PERFIS_SEM_TELA = PERFIS.filter(
  (p) => AREAS_DO_PERFIL[p].length === 0,
);

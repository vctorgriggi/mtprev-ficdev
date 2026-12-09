import { AREA_DO_SEGURADO, ENTRAR_NA_AREA } from '@/core/auth/cookie';
import type { CodigoServico } from '@/features/servicos/tipos';
import type { Andamento, Etapa } from '@/features/solicitacoes/tipos';

export interface SeguradoLogado {
  nome: string;
}

export interface SessaoDoSegurado {
  token: string;
  expiraEm: Date;
  segurado: SeguradoLogado;
}

/** Uma linha de "minhas solicitações": a etapa pública, como o portal mostra. */
export interface MeuPedido {
  protocolo: string;
  servico: CodigoServico;
  etapa: Etapa;
  criadaEm: string;
  atualizadaEm: string;
}

export const caminhoDoPedido = (protocolo: string): string =>
  `${AREA_DO_SEGURADO}/pedidos/${protocolo}`;

export const caminhoDoAudio = (protocolo: string): string =>
  `${caminhoDoPedido(protocolo)}/audio`;

/** Depois de entrar: o link da área que a pessoa tinha aberto; qualquer outro leva ao início. */
export function destinoNaArea(volta: string | null | undefined): string {
  if (!volta?.startsWith(`${AREA_DO_SEGURADO}/`)) return AREA_DO_SEGURADO;
  const caminho = volta.split(/[?#]/)[0];
  return caminho === ENTRAR_NA_AREA ? AREA_DO_SEGURADO : volta;
}

/** Da pior para a melhor, como a escala aparece na tela. */
export const NOTAS = ['pessimo', 'ruim', 'regular', 'bom', 'otimo'] as const;
export type Nota = (typeof NOTAS)[number];

export const ehNota = (valor: string): valor is Nota =>
  (NOTAS as readonly string[]).includes(valor);

export const ROTULO_NOTA: Record<Nota, string> = {
  pessimo: 'Péssimo',
  ruim: 'Ruim',
  regular: 'Regular',
  bom: 'Bom',
  otimo: 'Ótimo',
};

export interface AvaliacaoDoAtendimento {
  nota: Nota;
  comentario: string | null;
  criadaEm: string;
}

/** O andamento do portal e a avaliação que a pessoa já deu, se deu. */
export interface MeuAndamento extends Andamento {
  avaliacao: AvaliacaoDoAtendimento | null;
}

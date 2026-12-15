import type { components } from '@/core/api/esquema';
import type { Igual } from '@/core/lib/tipos';
import type { Ator } from '@/features/solicitacoes/tipos';

import type { ExecucaoDoAgente, PassoDoAgente, TipoPasso } from './agente';
import type { Execucao, StatusExecucao } from './tipos';

type Esquemas = components['schemas'];
export type ExecucaoCru = Esquemas['EventoAuditoria'];
export type ExecucaoDoAgenteCru = Esquemas['ExecucaoDoAgente'];
type PassoCru = Esquemas['PassoDoAgente'];

// Falha no typecheck se a API mudar as listas; os rótulos são Record e acompanham.
const _status: Igual<Esquemas['StatusEvento'], StatusExecucao> = true;
const _atores: Igual<Esquemas['TipoAtor'], Ator> = true;
const _passos: Igual<PassoCru['tipo'], TipoPasso> = true;

export const paraExecucao = (cru: ExecucaoCru): Execucao => ({
  id: cru.id,
  etapa: cru.etapa,
  ferramenta: cru.ferramenta,
  ator: cru.ator,
  responsavel: cru.responsavel,
  modelo: cru.modelo,
  versaoPrompt: cru.versao_prompt,
  fontes: cru.fontes,
  inicio: cru.inicio,
  duracaoMs: cru.duracao_ms,
  tentativa: cru.tentativa,
  status: cru.status,
  erro: cru.erro,
  tokensEntrada: cru.tokens_entrada,
  tokensSaida: cru.tokens_saida,
  custoUsd: cru.custo_usd,
  hashEntrada: cru.hash_entrada,
  hashSaida: cru.hash_saida,
});

const paraPasso = (cru: PassoCru): PassoDoAgente => ({
  tipo: cru.tipo,
  titulo: cru.titulo,
  detalhe: cru.detalhe,
  fontes: cru.fontes,
  inicio: cru.inicio,
  fim: cru.fim,
  duracaoMs: cru.duracao_ms,
  ok: cru.status === 'ok',
  tentativa: cru.tentativa,
  modelo: cru.modelo,
});

export const paraExecucaoDoAgente = (
  cru: ExecucaoDoAgenteCru,
): ExecucaoDoAgente => ({
  emAndamento: cru.em_andamento,
  desde: cru.desde,
  agora: cru.agora,
  passos: cru.passos.map(paraPasso),
});

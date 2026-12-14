import type { components } from '@/core/api/esquema';
import type { Igual } from '@/core/lib/tipos';
import type { Ator } from '@/features/solicitacoes/tipos';

import type { Execucao, StatusExecucao } from './tipos';

type Esquemas = components['schemas'];
export type ExecucaoCru = Esquemas['EventoAuditoria'];

// Falha no typecheck se a API mudar as listas; os rótulos são Record e acompanham.
const _status: Igual<Esquemas['StatusEvento'], StatusExecucao> = true;
const _atores: Igual<Esquemas['TipoAtor'], Ator> = true;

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

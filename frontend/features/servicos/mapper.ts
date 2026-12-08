import type { components } from '@/core/api/esquema';
import type { Igual } from '@/core/lib/tipos';

import type { CodigoServico, Servico } from './tipos';

export type ServicoCru = components['schemas']['ServicoCatalogo'];

// Falha no typecheck se a API ganhar ou perder um código de serviço.
const _codigos: Igual<components['schemas']['CodigoServico'], CodigoServico> =
  true;

export const paraServico = (cru: ServicoCru): Servico => ({
  codigo: cru.codigo,
  nome: cru.nome,
  perguntaExemplo: cru.pergunta_exemplo,
  quemPode: cru.quem_pode,
  documentos: cru.documentos,
  comoPedir: cru.como_pedir,
  prazo: cru.prazo,
  canais: cru.canais,
  fontes: cru.urls,
  cobertura: cru.cobertura,
  lacunas: cru.lacunas ?? [],
});

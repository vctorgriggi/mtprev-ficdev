import 'server-only';

import { chamarApi } from '@/core/api/cliente';
import { type Resultado, sucesso } from '@/core/lib/resultado';

import { paraPedidoCru, paraSimulacao, type SimulacaoCru } from './mapper';
import type { PedidoSimulacao, Simulacao } from './tipos';

export async function simularAposentadoria(
  pedido: PedidoSimulacao,
): Promise<Resultado<Simulacao>> {
  const r = await chamarApi<SimulacaoCru>('/simulacao/aposentadoria', {
    method: 'POST',
    body: JSON.stringify(paraPedidoCru(pedido)),
  });
  return r.ok ? sucesso(paraSimulacao(r.dados)) : r;
}

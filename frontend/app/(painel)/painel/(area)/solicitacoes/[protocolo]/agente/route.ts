import { acompanharAgente } from '@/features/auditoria/api';

/** Os passos do agente, que a ficha busca de novo enquanto ele trabalha. */
export async function GET(
  _req: Request,
  ctx: RouteContext<'/painel/solicitacoes/[protocolo]/agente'>,
) {
  const r = await acompanharAgente((await ctx.params).protocolo);
  // A tela não mostra o texto do servidor: basta saber que falhou.
  return r.ok
    ? Response.json(r.dados)
    : Response.json(null, {
        status: r.falha.tipo === 'nao_encontrado' ? 404 : 502,
      });
}

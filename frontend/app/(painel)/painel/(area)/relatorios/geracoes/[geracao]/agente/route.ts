import { acompanharGeracao } from '@/features/auditoria/api';

/** Os passos da geração que o diálogo de gerar acompanha enquanto o modelo trabalha. */
export async function GET(
  _req: Request,
  ctx: RouteContext<'/painel/relatorios/geracoes/[geracao]/agente'>,
) {
  const r = await acompanharGeracao((await ctx.params).geracao);
  // A tela não mostra o texto do servidor: basta saber que falhou.
  return r.ok
    ? Response.json(r.dados)
    : Response.json(null, {
        status: r.falha.tipo === 'nao_encontrado' ? 404 : 502,
      });
}

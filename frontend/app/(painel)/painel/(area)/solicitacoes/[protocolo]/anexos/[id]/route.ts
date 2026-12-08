import { baixarAnexo } from '@/features/solicitacoes/api';

const REPASSADOS = ['content-type', 'content-disposition', 'content-length'];

/** O navegador nunca fala com a API: o original passa por aqui, com o token da sessão. */
export async function GET(
  _requisicao: Request,
  ctx: RouteContext<'/painel/solicitacoes/[protocolo]/anexos/[id]'>,
) {
  const { protocolo, id } = await ctx.params;
  const r = await baixarAnexo(protocolo, id);
  if (!r.ok)
    return new Response(r.falha.mensagem, {
      status: r.falha.tipo === 'nao_encontrado' ? 404 : 502,
      headers: { 'content-type': 'text/plain; charset=utf-8' },
    });
  const cabecalhos = new Headers({
    'x-content-type-options': 'nosniff',
    'cache-control': 'no-store',
  });
  for (const nome of REPASSADOS) {
    const valor = r.dados.headers.get(nome);
    if (valor) cabecalhos.set(nome, valor);
  }
  return new Response(r.dados.body, { headers: cabecalhos });
}

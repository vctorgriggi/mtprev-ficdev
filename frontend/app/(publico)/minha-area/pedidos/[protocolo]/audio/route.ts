import { baixarAudioDaResposta } from '@/features/segurado/api';

/** O navegador nunca fala com a API: o áudio passa por aqui, com o token da área do segurado. */
export async function GET(
  _requisicao: Request,
  ctx: RouteContext<'/minha-area/pedidos/[protocolo]/audio'>,
) {
  const { protocolo } = await ctx.params;
  const r = await baixarAudioDaResposta(protocolo);
  if (!r.ok)
    return new Response(r.falha.mensagem, {
      status: r.falha.tipo === 'nao_encontrado' ? 404 : 502,
      headers: { 'content-type': 'text/plain; charset=utf-8' },
    });
  return new Response(r.dados.body, {
    headers: {
      'content-type': 'audio/mpeg',
      'x-content-type-options': 'nosniff',
      'cache-control': 'private, max-age=3600',
    },
  });
}

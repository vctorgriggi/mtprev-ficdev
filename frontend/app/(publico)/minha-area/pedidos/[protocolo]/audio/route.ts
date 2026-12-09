import type { Falha } from '@/core/lib/resultado';
import { baixarAudioDaResposta } from '@/features/segurado/api';

const STATUS: Partial<Record<Falha['tipo'], number>> = {
  nao_encontrado: 404,
  sem_permissao: 403,
  conflito: 409,
  indisponivel: 503,
};

/** O navegador nunca fala com a API: o áudio passa por aqui, com o token da área do segurado. */
export async function GET(
  _requisicao: Request,
  ctx: RouteContext<'/minha-area/pedidos/[protocolo]/audio'>,
) {
  const { protocolo } = await ctx.params;
  const r = await baixarAudioDaResposta(protocolo);
  if (!r.ok)
    return new Response(r.falha.mensagem, {
      status: STATUS[r.falha.tipo] ?? 502,
      headers: { 'content-type': 'text/plain; charset=utf-8' },
    });
  // Formato e cache são da API, que gerou o áudio; daqui só sai o corpo como veio.
  const cabecalhos = new Headers({ 'x-content-type-options': 'nosniff' });
  for (const nome of ['content-type', 'content-length', 'cache-control']) {
    const valor = r.dados.headers.get(nome);
    if (valor) cabecalhos.set(nome, valor);
  }
  return new Response(r.dados.body, { headers: cabecalhos });
}

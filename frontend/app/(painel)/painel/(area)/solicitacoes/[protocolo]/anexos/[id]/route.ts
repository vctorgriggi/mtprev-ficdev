import { baixarAnexo } from '@/features/solicitacoes/api';
import { previaDe } from '@/features/solicitacoes/previa';

const REPASSADOS = ['content-type', 'content-disposition', 'content-length'];

/**
 * O navegador nunca fala com a API: o original passa por aqui, com o token da sessão. `?ver=1`
 * abre na própria página só PDF e áudio, cujo tipo a API leu do conteúdo; o resto é sempre
 * download, e a prévia de texto lê o corpo por fetch.
 */
export async function GET(
  requisicao: Request,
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
    'x-frame-options': 'SAMEORIGIN',
  });
  for (const nome of REPASSADOS) {
    const valor = r.dados.headers.get(nome);
    if (valor) cabecalhos.set(nome, valor);
  }
  const tipo = (cabecalhos.get('content-type') ?? '').split(';')[0].trim();
  const previa = previaDe(tipo);
  const disposicao = cabecalhos.get('content-disposition');
  if (
    new URL(requisicao.url).searchParams.get('ver') === '1' &&
    (previa === 'pdf' || previa === 'audio') &&
    disposicao
  )
    cabecalhos.set(
      'content-disposition',
      disposicao.replace(/^attachment/, 'inline'),
    );
  return new Response(r.dados.body, { headers: cabecalhos });
}

import { Aviso } from '@/core/publico/blocos';
import { sairDaArea } from '@/features/segurado/acoes';
import { seguradoAtual } from '@/features/segurado/api';

/** Quem está na área e o botão de sair; sem sessão, `seguradoAtual` já mandou para a entrada. */
export async function BarraDaSessao() {
  const r = await seguradoAtual();
  if (!r.ok)
    return (
      <Aviso tom="atencao" titulo="Não foi possível carregar" id="erro-sessao">
        <p>{r.falha.mensagem}</p>
      </Aviso>
    );
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-card border border-border bg-surface px-5 py-3 shadow-card print:hidden">
      <p className="text-sm text-text-muted">
        Você entrou como{' '}
        <span className="font-semibold text-text-strong">{r.dados.nome}</span>
      </p>
      <form action={sairDaArea}>
        <button type="submit" className="link-texto text-sm font-semibold">
          Sair
        </button>
      </form>
    </div>
  );
}

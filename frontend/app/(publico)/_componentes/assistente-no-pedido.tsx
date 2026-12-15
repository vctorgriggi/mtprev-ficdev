import { dataHora } from '@/core/lib/formatos';
import { Icone } from '@/core/publico/icone';
import {
  type AssistenteNoPedido as Assistente,
  INTERVALO_DO_ACOMPANHAMENTO_MS,
} from '@/features/solicitacoes/tipos';

import { AtualizarEnquanto } from './atualizar-enquanto';
import { AvatarAssistente } from './avatar-assistente';

/**
 * O assistente no pedido: o que leu e consultou, e a ida a um servidor. Enquanto ele trabalha, a
 * página se relê e os passos entram um a um. Quem decide a resposta é sempre um servidor.
 */
export function AssistenteNoPedido({
  assistente: a,
}: {
  assistente: Assistente;
}) {
  if (!a.trabalhando && a.passos.length === 0) return null;
  return (
    <section
      id="assistente"
      aria-labelledby="assistente-titulo"
      className="rounded-card border border-border bg-surface p-6 shadow-card"
    >
      <AtualizarEnquanto
        ativo={a.trabalhando}
        intervaloMs={INTERVALO_DO_ACOMPANHAMENTO_MS}
      />
      <div className="flex items-center gap-3">
        <AvatarAssistente />
        <div>
          <h2
            id="assistente-titulo"
            className="text-lg font-bold text-text-strong"
          >
            {a.trabalhando
              ? 'O assistente está trabalhando no seu pedido'
              : 'O que o assistente fez no seu pedido'}
          </h2>
          <p className="text-sm text-text-muted">
            Um programa de inteligência artificial lê e prepara; a resposta só
            sai depois que um servidor do MTPrev confere e decide.
          </p>
        </div>
      </div>
      <ol className="mt-5 space-y-4" aria-live="polite">
        {a.passos.map((p) => (
          <li key={p.titulo} className="rise-in flex gap-3">
            <span
              aria-hidden="true"
              className="mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-success text-white [&_svg]:size-3.5"
            >
              <Icone nome="conferido" />
            </span>
            <div className="min-w-0">
              <p className="font-semibold text-text-strong">{p.titulo}</p>
              {p.detalhe && (
                <p className="text-sm text-pretty text-text-muted">
                  {p.detalhe}
                </p>
              )}
              <p className="text-xs text-text-muted">{dataHora(p.em)}</p>
            </div>
          </li>
        ))}
        {a.trabalhando && (
          <li className="rise-in flex items-center gap-3">
            <span
              aria-hidden="true"
              className="size-6 shrink-0 animate-spin rounded-full border-2 border-primary border-t-transparent motion-reduce:animate-none"
            />
            <p className="font-semibold text-text-strong">
              {a.agora ?? 'O assistente está trabalhando'}
            </p>
          </li>
        )}
      </ol>
    </section>
  );
}

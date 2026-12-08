// Strings literais de propósito: o Tailwind lê este arquivo; classe montada por concatenação some.

export type VarianteBotao = 'primary' | 'ghost';

const BOTAO_BASE =
  'inline-flex items-center justify-center gap-1.5 rounded-btn px-5 py-2.5 text-sm font-semibold transition-[background-color,border-color,color,box-shadow] duration-150 ease-out-cubic disabled:cursor-not-allowed disabled:opacity-60';

const BOTAO_VARIANTE: Record<VarianteBotao, string> = {
  // Borda transparente no primário: as duas variantes ficam da mesma altura lado a lado.
  primary:
    'border border-transparent bg-primary text-primary-fg shadow-card hover:bg-primary-hover hover:shadow-card-hover',
  ghost: 'border border-primary text-link hover:bg-primary/10',
};

export const classeBotao = (variante: VarianteBotao = 'primary') =>
  `${BOTAO_BASE} ${BOTAO_VARIANTE[variante]}`;

export const ROTULO = 'text-sm font-semibold text-text-strong';
export const DICA = 'text-sm text-pretty text-text-muted';
export const CONTROLE =
  'w-full rounded-btn border border-control-border bg-surface px-3 py-2 text-base text-text-strong focus:border-primary';
export const CONTROLE_ERRO = 'border-2 border-danger';
export const GRADE_CARDS = 'grid gap-6 sm:grid-cols-2 lg:grid-cols-3';

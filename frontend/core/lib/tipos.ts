/** Verdadeiro só se A e B são o mesmo conjunto: trava domínio e contrato da API juntos. */
export type Igual<A, B> = [A] extends [B]
  ? [B] extends [A]
    ? true
    : false
  : false;

/** Tom visual de um estado; cada lado (Tailwind e MUI) o traduz para as suas cores. */
export type Tom = 'info' | 'warning' | 'success' | 'danger' | 'neutral';

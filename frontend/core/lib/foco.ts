const FOCAVEIS =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

/**
 * Tab e Shift+Tab dão a volta dentro do recipiente. Para o painel que cobre a tela no celular:
 * sem isto, o foco segue para a página escondida atrás dele.
 */
export function prenderFoco(
  evento: { key: string; shiftKey: boolean; preventDefault: () => void },
  recipiente: HTMLElement | null,
): void {
  if (evento.key !== 'Tab' || !recipiente) return;
  const focaveis = [
    ...recipiente.querySelectorAll<HTMLElement>(FOCAVEIS),
  ].filter((el) => el.getClientRects().length > 0 && !el.closest('[inert]'));
  const primeiro = focaveis[0];
  const ultimo = focaveis.at(-1);
  if (!primeiro || !ultimo) return;
  const atual = document.activeElement;
  if (evento.shiftKey && (atual === primeiro || !recipiente.contains(atual))) {
    evento.preventDefault();
    ultimo.focus();
  } else if (!evento.shiftKey && atual === ultimo) {
    evento.preventDefault();
    primeiro.focus();
  }
}

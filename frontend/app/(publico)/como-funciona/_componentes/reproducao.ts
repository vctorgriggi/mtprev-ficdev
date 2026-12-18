/** O passo que a tela mostra. Na troca de fluxo, o estado antigo ainda vale nesta renderização e
 * pode passar do fim do fluxo novo, mais curto: aí a tela leria um passo que não existe. */
export function passoVisivel(
  passo: number,
  total: number,
  trocouDeFluxo: boolean,
): number {
  if (trocouDeFluxo) return 0;
  return Math.max(0, Math.min(total - 1, passo));
}

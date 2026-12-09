export interface CamposSenha {
  atual: string;
  nova: string;
  confirmacao: string;
}
export type ErrosSenha = Partial<Record<keyof CamposSenha, string>>;

export const SENHA_MINIMA = 12;
export const SENHA_MAXIMA = 200;

/** As regras da API (`TrocaSenha`) e a confirmação, que só a tela tem. */
export function validarTrocaSenha(
  campos: CamposSenha,
): { ok: true } | { ok: false; erros: ErrosSenha } {
  const erros: ErrosSenha = {};
  if (!campos.atual) erros.atual = 'Informe a senha atual.';
  if (campos.nova.length < SENHA_MINIMA)
    erros.nova = `Use pelo menos ${SENHA_MINIMA} caracteres.`;
  else if (campos.nova.length > SENHA_MAXIMA)
    erros.nova = `Use no máximo ${SENHA_MAXIMA} caracteres.`;
  else if (campos.nova === campos.atual)
    erros.nova = 'A senha nova precisa ser diferente da atual.';
  if (campos.confirmacao !== campos.nova)
    erros.confirmacao = 'As duas senhas não são iguais.';
  return Object.keys(erros).length > 0 ? { ok: false, erros } : { ok: true };
}

/** As regras da API para o nome (`NovoNome`, `NovaConta`); `null` quando está bom. */
export function erroNoNome(nome: string): string | null {
  const limpo = nome.trim();
  if (limpo.length < 3) return 'Informe o nome completo.';
  if (limpo.length > 120) return 'Use no máximo 120 caracteres.';
  return null;
}

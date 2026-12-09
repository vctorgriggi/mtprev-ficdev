import { ehNota } from './tipos';

export interface CamposEntrada {
  cpf: string;
  senha: string;
}

/** As regras da API (`CredenciaisSegurado`): o CPF vai só com os 11 números. */
export function validarEntrada(
  campos: CamposEntrada,
): { ok: true; dados: CamposEntrada } | { ok: false; erro: string } {
  const cpf = campos.cpf.replace(/\D/g, '');
  if (cpf.length !== 11 || !campos.senha)
    return { ok: false, erro: 'Informe o CPF, com 11 números, e a senha.' };
  return { ok: true, dados: { cpf, senha: campos.senha } };
}

export const COMENTARIO_MAXIMO = 1000;

/** As regras da API (`NovaAvaliacao`); `null` quando está bom. */
export function erroNaAvaliacao(
  nota: string,
  comentario: string,
): string | null {
  if (!ehNota(nota)) return 'Escolha uma nota para o atendimento.';
  if (comentario.trim().length > COMENTARIO_MAXIMO)
    return `Use no máximo ${COMENTARIO_MAXIMO.toLocaleString('pt-BR')} caracteres no comentário.`;
  return null;
}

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

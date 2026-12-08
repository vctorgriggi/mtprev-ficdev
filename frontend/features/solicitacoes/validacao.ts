import { ehCodigoServico } from '@/features/servicos/tipos';

import type { NovaSolicitacao } from './tipos';

export interface CamposPedido {
  servico: string;
  texto: string;
  cpf: string;
}
export type ErrosPedido = Partial<Record<keyof CamposPedido, string>>;

/** As mesmas regras da API (`NovaSolicitacao`), com a frase de cada campo para a tela. */
export function validarPedido(
  campos: CamposPedido,
): { ok: true; dados: NovaSolicitacao } | { ok: false; erros: ErrosPedido } {
  const erros: ErrosPedido = {};
  const texto = campos.texto.trim();
  const cpf = campos.cpf.replace(/\D/g, '');

  if (!ehCodigoServico(campos.servico)) erros.servico = 'Escolha o serviço.';
  if (texto.length < 3)
    erros.texto = 'Conte em poucas palavras o que você precisa.';
  else if (texto.length > 5000) erros.texto = 'Use no máximo 5.000 caracteres.';
  if (cpf && cpf.length !== 11) erros.cpf = 'O CPF tem 11 números.';

  if (Object.keys(erros).length > 0 || !ehCodigoServico(campos.servico))
    return { ok: false, erros };
  return {
    ok: true,
    dados: { servico: campos.servico, texto, cpf: cpf || null },
  };
}

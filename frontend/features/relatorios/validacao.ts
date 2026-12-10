import type { Decisao } from './tipos';

/** O mesmo limite da API (`TEXTO_MAX`). */
export const TEXTO_MAXIMO = 8000;
export const JUSTIFICATIVA_MAXIMA = 2000;

export function erroNaJustificativa(
  decisao: Decisao,
  justificativa: string,
): string | null {
  const texto = justificativa.trim();
  if (decisao !== 'aprovar' && !texto)
    return decisao === 'solicitar_correcao'
      ? 'Diga o que corrigir: o modelo recebe este texto ao refazer a minuta.'
      : 'Explique o motivo. Ele fica no histórico do relatório.';
  if (texto.length > JUSTIFICATIVA_MAXIMA)
    return 'Use no máximo 2.000 caracteres.';
  return null;
}

export function erroNoTexto(texto: string): string | null {
  const limpo = texto.trim();
  if (!limpo) return 'Escreva o texto do relatório.';
  if (limpo.length > TEXTO_MAXIMO) return 'Use no máximo 8.000 caracteres.';
  return null;
}

const MES = /^\d{4}-(0[1-9]|1[0-2])$/;

/**
 * O período do formulário, em AAAA-MM (o campo de mês): vazio é "sem limite". A API conta meses
 * inteiros, então o mês vira o primeiro dia dele.
 */
export function periodoDoFormulario(
  de: string,
  ate: string,
):
  | { ok: true; de: string | null; ate: string | null }
  | { ok: false; erro: string } {
  for (const m of [de, ate])
    if (m && !MES.test(m)) return { ok: false, erro: 'Escolha um mês válido.' };
  if (de && ate && de > ate)
    return { ok: false, erro: 'O mês inicial vem depois do final.' };
  return {
    ok: true,
    de: de ? `${de}-01` : null,
    ate: ate ? `${ate}-01` : null,
  };
}

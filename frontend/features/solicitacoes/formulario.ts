import type { EstadoComplementacao, EstadoPedido } from './acoes';
import {
  arquivosEscolhidos,
  ehArquivoDeAudio,
  fraseDaRecusa,
  recusasNaEscolha,
} from './anexos';
import type { FalhaNoEnvio } from './api';
import type { NovaComplementacao, NovaSolicitacao } from './tipos';
import {
  type CamposPedido,
  erroNaComplementacao,
  validarPedido,
} from './validacao';

/**
 * O que o formulário do pedido manda conferir antes da API, pelo portal ou pela conta: campos e
 * anexos. Falhou, devolve o estado da tela com o que a pessoa escreveu.
 */
export function conferirPedido(
  form: FormData,
  campos: CamposPedido,
): { ok: true; pedido: NovaSolicitacao } | { ok: false; estado: EstadoPedido } {
  const anexos = arquivosEscolhidos(form);
  const validado = validarPedido(campos, anexos.some(ehArquivoDeAudio));
  const recusados = recusasNaEscolha(anexos);
  if (validado.ok && recusados.length === 0)
    return { ok: true, pedido: { ...validado.dados, anexos } };
  return {
    ok: false,
    estado: {
      erros: validado.ok ? undefined : validado.erros,
      recusas: recusados.length > 0 ? recusados.map(fraseDaRecusa) : undefined,
      campos,
    },
  };
}

export const pedidoQueFalhou = (
  falha: FalhaNoEnvio,
  campos: CamposPedido,
): EstadoPedido =>
  falha.tipo === 'anexos'
    ? { recusas: falha.recusas.map(fraseDaRecusa), campos }
    : { erro: falha.mensagem, campos };

/** A mesma conferência para a complementação: texto, arquivo ou os dois. */
export function conferirComplementacao(
  form: FormData,
):
  | { ok: true; complementacao: NovaComplementacao }
  | { ok: false; estado: EstadoComplementacao } {
  const texto = String(form.get('texto') ?? '');
  const anexos = arquivosEscolhidos(form);
  const erro = erroNaComplementacao(texto, anexos.length);
  if (erro) return { ok: false, estado: { erro, texto } };
  const recusados = recusasNaEscolha(anexos);
  if (recusados.length > 0)
    return {
      ok: false,
      estado: { recusas: recusados.map(fraseDaRecusa), texto },
    };
  return { ok: true, complementacao: { texto: texto.trim(), anexos } };
}

export const complementacaoQueFalhou = (
  falha: FalhaNoEnvio,
  texto: string,
): EstadoComplementacao =>
  falha.tipo === 'anexos'
    ? { recusas: falha.recusas.map(fraseDaRecusa), texto }
    : { erro: falha.mensagem, texto };

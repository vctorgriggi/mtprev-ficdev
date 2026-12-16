import { ehCodigoServico, viraPedido } from '@/features/servicos/tipos';

import {
  type Decisao,
  type NovaSolicitacao,
  type PedidoRegistrado,
  PROTOCOLO,
} from './tipos';

/** O limite da API para o texto do pedido, da complementação e da minuta (`max_length`). */
export const TEXTO_MAXIMO = 5000;
const TEXTO_LONGO = 'Use no máximo 5.000 caracteres.';

export interface CamposPedido {
  servico: string;
  texto: string;
  whatsapp: string;
}
export type ErrosPedido = Partial<Record<keyof CamposPedido, string>>;

// DDD sem zero e nove dígitos começando por 9 (`CelularBrasileiro` na API).
const CELULAR = /^[1-9]{2}9\d{8}$/;

/** Só os dígitos, sem o +55 que o preenchimento automático do celular põe na frente. */
const soCelular = (valor: string) => {
  const digitos = valor.replace(/\D/g, '');
  return digitos.length > 11 ? digitos.replace(/^55/, '') : digitos;
};

/** As mesmas regras da API (`NovaSolicitacao`), com a frase de cada campo para a tela. */
export function validarPedido(
  campos: CamposPedido,
  temAudio = false,
):
  | { ok: true; dados: Omit<NovaSolicitacao, 'anexos'> }
  | { ok: false; erros: ErrosPedido } {
  const erros: ErrosPedido = {};
  const texto = campos.texto.trim();
  const whatsapp = soCelular(campos.whatsapp);

  if (!ehCodigoServico(campos.servico)) erros.servico = 'Escolha o serviço.';
  else if (!viraPedido(campos.servico))
    erros.servico =
      'Para saber o andamento de um pedido, use Acompanhar pedido, com o protocolo e o código.';
  if (!texto && !temAudio)
    erros.texto = 'Escreva o que você precisa ou envie um áudio.';
  else if (texto && texto.length < 3)
    erros.texto = 'Conte em poucas palavras o que você precisa.';
  else if (texto.length > TEXTO_MAXIMO) erros.texto = TEXTO_LONGO;
  // Pelo que foi digitado: só letras viraria vazio, e o número sumiria sem aviso.
  if (campos.whatsapp.trim() && !CELULAR.test(whatsapp))
    erros.whatsapp = 'Informe o celular com DDD, como (65) 90000-0000.';

  if (Object.keys(erros).length > 0 || !ehCodigoServico(campos.servico))
    return { ok: false, erros };
  return {
    ok: true,
    dados: {
      servico: campos.servico,
      texto,
      whatsapp: whatsapp || null,
    },
  };
}

export interface CamposConsulta {
  protocolo: string;
  codigo: string;
}
export type ErrosConsulta = Partial<Record<keyof CamposConsulta, string>>;

// O mesmo alfabeto da API: sem 0, O, 1 e I.
const SIMBOLOS_CODIGO = /^[A-HJ-NP-Z2-9]{8}$/;

/** Aceita o código como o cidadão digitar (minúsculas, sem hífen, com espaço). */
export function validarConsulta(
  campos: CamposConsulta,
): { ok: true; dados: PedidoRegistrado } | { ok: false; erros: ErrosConsulta } {
  const erros: ErrosConsulta = {};
  const protocolo = campos.protocolo.trim().toUpperCase();
  const codigo = campos.codigo.toUpperCase().replace(/[^A-Z0-9]/g, '');

  if (!PROTOCOLO.test(protocolo))
    erros.protocolo = 'O protocolo tem o formato MTP-2026-000001.';
  if (!SIMBOLOS_CODIGO.test(codigo))
    erros.codigo = 'O código tem 8 letras e números, como K7QX-M4PT.';

  if (Object.keys(erros).length > 0) return { ok: false, erros };
  return {
    ok: true,
    dados: { protocolo, codigo: `${codigo.slice(0, 4)}-${codigo.slice(4)}` },
  };
}

/** A API exige justificativa em toda decisão que não seja aprovar; ela fica no histórico. */
export function erroNaJustificativa(
  decisao: Decisao,
  justificativa: string,
): string | null {
  const texto = justificativa.trim();
  if (decisao !== 'aprovada' && !texto)
    return 'Explique o motivo. Ele fica no histórico da solicitação.';
  if (texto.length > 2000) return 'Use no máximo 2.000 caracteres.';
  return null;
}

/** Um item por linha, sem as vazias: é a lista que o solicitante vê. */
export const pendenciasDoTexto = (texto: string): string[] =>
  texto
    .split('\n')
    .map((l) => l.trim())
    .filter(Boolean);

/** Os limites da API (`DecisaoRevisao.pendencias`). */
export function erroNasPendencias(pendencias: string[]): string | null {
  if (pendencias.length === 0)
    return 'Diga ao solicitante o que falta, um item por linha.';
  if (pendencias.length > 20) return 'Use no máximo 20 itens.';
  if (pendencias.some((p) => p.length > 500))
    return 'Cada item pode ter no máximo 500 caracteres.';
  return null;
}

/** Os limites da API (`EdicaoMinuta`). */
export function erroNaMinuta(texto: string): string | null {
  const t = texto.trim();
  if (!t) return 'Escreva a resposta que vai para o solicitante.';
  if (t.length > TEXTO_MAXIMO) return TEXTO_LONGO;
  return null;
}

/** O limite da API (`NovaComplementacao`): texto, arquivo ou os dois. */
export function erroNaComplementacao(
  texto: string,
  arquivos: number,
): string | null {
  const t = texto.trim();
  if (!t && arquivos === 0)
    return 'Escreva o que falta ou escolha ao menos um arquivo.';
  if (t.length > TEXTO_MAXIMO) return TEXTO_LONGO;
  return null;
}

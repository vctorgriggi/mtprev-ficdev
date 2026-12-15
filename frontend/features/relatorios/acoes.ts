'use server';

import { refresh } from 'next/cache';
import { redirect } from 'next/navigation';

import {
  decidirRelatorio,
  editarTexto,
  gerarRelatorio,
  regerarRelatorio,
} from './api';
import {
  type Decisao,
  type SituacaoAtendimento,
  SITUACOES_DO_ATENDIMENTO,
} from './tipos';
import {
  erroNaJustificativa,
  erroNoTexto,
  periodoDoFormulario,
} from './validacao';

export type ResultadoAcao = { ok: true } | { ok: false; erro: string };

async function concluir(
  r: Promise<{ ok: true } | { ok: false; falha: { mensagem: string } }>,
): Promise<ResultadoAcao> {
  const feito = await r;
  if (!feito.ok) return { ok: false, erro: feito.falha.mensagem };
  refresh();
  return { ok: true };
}

const situacaoDoFormulario = (v: string): SituacaoAtendimento | null =>
  (SITUACOES_DO_ATENDIMENTO as readonly string[]).includes(v)
    ? (v as SituacaoAtendimento)
    : null;

/** Gera a minuta e abre o relatório; a geração leva o tempo do modelo. */
export async function gerar(
  campos: {
    de: string;
    ate: string;
    categoria: string;
    situacao: string;
  },
  geracao?: string,
): Promise<ResultadoAcao> {
  const periodo = periodoDoFormulario(campos.de, campos.ate);
  if (!periodo.ok) return { ok: false, erro: periodo.erro };
  const r = await gerarRelatorio(
    {
      de: periodo.de,
      ate: periodo.ate,
      categoria: campos.categoria.trim() || null,
      situacao: situacaoDoFormulario(campos.situacao),
      servico: null,
      situacaoSolicitacao: null,
    },
    geracao,
  );
  if (!r.ok) return { ok: false, erro: r.falha.mensagem };
  redirect(`/painel/relatorios/${r.dados.id}`);
}

export async function regerar(
  id: number,
  geracao?: string,
): Promise<ResultadoAcao> {
  return concluir(regerarRelatorio(id, geracao));
}

export async function salvarTexto(
  id: number,
  texto: string,
): Promise<ResultadoAcao> {
  const erro = erroNoTexto(texto);
  if (erro) return { ok: false, erro };
  return concluir(editarTexto(id, texto.trim()));
}

export async function decidir(
  id: number,
  decisao: Decisao,
  justificativa: string,
): Promise<ResultadoAcao> {
  const erro = erroNaJustificativa(decisao, justificativa);
  if (erro) return { ok: false, erro };
  return concluir(decidirRelatorio(id, decisao, justificativa.trim() || null));
}

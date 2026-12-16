import type { components } from '@/core/api/esquema';
import type { Igual } from '@/core/lib/tipos';

import {
  type AnexoRecusado,
  type MotivoRecusa,
  MOTIVOS_RECUSA,
} from './anexos';
import type {
  Andamento,
  Ator,
  Canal,
  Decisao,
  Etapa,
  Minuta,
  Situacao,
  SolicitacaoDetalhe,
  SolicitacaoResumo,
} from './tipos';

type Esquemas = components['schemas'];
export type ResumoCru = Esquemas['SolicitacaoResumo'];
export type PaginaCru = Esquemas['PaginaSolicitacoes'];
export type DetalheCru = Esquemas['SolicitacaoDetalhe'];
export type AndamentoCru = Esquemas['AndamentoPublico'];
export type NovaSolicitacaoCru = Esquemas['NovaSolicitacao'];
export type ComplementacaoCru = Esquemas['NovaComplementacao'];
export type RegistradaCru = Esquemas['SolicitacaoRegistrada'];
export type ConsultaCru = Esquemas['ConsultaAndamento'];
export type DecisaoCru = Esquemas['DecisaoRevisao'];
export type EdicaoCru = Esquemas['EdicaoMinuta'];
type DicionarioCru = Esquemas['DicionarioResposta'];
type RecusaCru = Esquemas['RecusaDeAnexos'];

// Falham no typecheck se a API mudar a lista; os rótulos são Record e acompanham.
const _situacoes: Igual<Esquemas['SituacaoSolicitacao'], Situacao> = true;
const _etapas: Igual<Esquemas['EtapaPublica'], Etapa> = true;
const _canais: Igual<Esquemas['Canal'], Canal> = true;
const _atores: Igual<Esquemas['TipoAtor'], Ator> = true;
const _decisoes: Igual<DecisaoCru['decisao'], Decisao> = true;
const _motivos: Igual<RecusaCru['arquivos'][number]['motivo'], MotivoRecusa> =
  true;

export const paraMinuta = (cru: DicionarioCru): Minuta => ({
  versao: cru.versao,
  texto: cru.minuta_resposta ?? null,
  conclusao: cru.resultado_proposto?.conclusao ?? null,
  dados: Object.entries(cru.dados_extraidos ?? {}).map(([campo, c]) => ({
    campo,
    valor: c.valor ?? null,
    origem: {
      tipo: c.origem.tipo,
      arquivoSha256: c.origem.arquivo_sha256 ?? null,
      pagina: c.origem.pagina ?? null,
      linha: c.origem.linha ?? null,
      trecho: c.origem.trecho ?? null,
    },
  })),
  fontes: (cru.fontes ?? []).map((f) => ({
    documento: f.documento_id,
    titulo: f.titulo,
    versao: f.versao ?? null,
    pagina: f.pagina ?? null,
    secao: f.secao ?? null,
    trecho: f.trecho,
  })),
  verificacoes: (cru.verificacoes ?? []).map((v) => ({
    regra: v.regra,
    resultado: v.resultado,
    detalhe: v.detalhe ?? '',
  })),
  pendencias: (cru.pendencias ?? []).map((p) => p.descricao),
  revisao: cru.revisao
    ? {
        decisao: cru.revisao.decisao,
        responsavel: cru.revisao.responsavel_id,
        em: cru.revisao.em,
        justificativa: cru.revisao.justificativa ?? null,
        pendencias: cru.revisao.pendencias ?? [],
      }
    : null,
  edicao: cru.edicao
    ? { responsavel: cru.edicao.responsavel_id, em: cru.edicao.em }
    : null,
});

export const paraResumo = (cru: ResumoCru): SolicitacaoResumo => ({
  protocolo: cru.protocolo,
  servico: cru.servico_codigo,
  situacao: cru.situacao,
  canal: cru.canal,
  criadaEm: cru.criada_em,
  atualizadaEm: cru.atualizada_em,
});

export const paraDetalhe = (cru: DetalheCru): SolicitacaoDetalhe => ({
  ...paraResumo(cru),
  texto: cru.texto_original,
  historico: cru.historico.map((h) => ({
    de: h.de,
    para: h.para,
    ator: h.ator_tipo,
    perfil: h.perfil,
    justificativa: h.justificativa,
    em: h.em,
  })),
  minuta: cru.dicionario ? paraMinuta(cru.dicionario) : null,
  autoresDaMinuta: cru.autores_da_minuta ?? [],
  solicitante: cru.solicitante
    ? {
        cpf: cru.solicitante.cpf,
        verificado: cru.solicitante.verificado,
        cadastro: cru.solicitante.cadastro
          ? {
              matricula: cru.solicitante.cadastro.matricula,
              nome: cru.solicitante.cadastro.nome,
            }
          : null,
      }
    : null,
  anexos: cru.arquivos.map((a) => ({
    id: a.id,
    sha256: a.sha256,
    nome: a.nome_original,
    tipo: a.tipo_mime,
    tamanho: a.tamanho_bytes,
    complementacaoId: a.complementacao_id ?? null,
  })),
  complementacoes: cru.complementacoes.map((c) => ({
    id: c.id,
    texto: c.texto,
    pendencias: c.pendencias,
    em: c.criada_em,
  })),
});

const ehMotivo = (valor: unknown): valor is MotivoRecusa =>
  (MOTIVOS_RECUSA as readonly unknown[]).includes(valor);

/** Os anexos recusados de um 422; `null` quando o 422 é de outra coisa. */
export function paraRecusas(detalhe: unknown): AnexoRecusado[] | null {
  const arquivos = (detalhe as Partial<RecusaCru> | null)?.arquivos;
  if (!Array.isArray(arquivos)) return null;
  const recusas = arquivos.flatMap((a: unknown) => {
    const { nome, motivo } = (a ?? {}) as Record<string, unknown>;
    return typeof nome === 'string' && ehMotivo(motivo)
      ? [{ nome, motivo }]
      : [];
  });
  return recusas.length > 0 ? recusas : null;
}

export const paraAndamento = (cru: AndamentoCru): Andamento => ({
  protocolo: cru.protocolo,
  servico: cru.servico_codigo,
  etapa: cru.etapa,
  criadaEm: cru.criada_em,
  etapas: cru.etapas.map((e) => ({ etapa: e.etapa, em: e.em })),
  resposta: cru.resposta ?? null,
  fontes: cru.fontes ?? [],
  // Só quando o pedido espera o cidadão; antes disso a lista ainda não passou por revisão.
  pendencias:
    cru.etapa === 'aguardando_complementacao' ? (cru.pendencias ?? []) : [],
  assistente: {
    trabalhando: cru.assistente?.trabalhando ?? false,
    agora: cru.assistente?.agora ?? null,
    passos: (cru.assistente?.passos ?? []).map((p) => ({
      titulo: p.titulo,
      detalhe: p.detalhe ?? null,
      em: p.em,
    })),
  },
});

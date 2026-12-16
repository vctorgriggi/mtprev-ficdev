import type { components } from '@/core/api/esquema';
import type { Igual } from '@/core/lib/tipos';

import type {
  AcaoDoAcervo,
  DocumentoNoAcervo,
  EventoDoAcervo,
  FichaDoAcervo,
  SituacaoNoIndice,
  SituacaoVigencia,
} from './tipos';

type Esquemas = components['schemas'];
export type DocumentoNoAcervoCru = Esquemas['DocumentoNoAcervo'];
export type FichaDoAcervoCru = Esquemas['FichaDoAcervo'];
export type SuspensaoCru = Esquemas['Suspensao'];
export type PedidoDeAtualizacaoCru = Esquemas['PedidoDeAtualizacao'];

// Falha no typecheck se a API mudar as listas; os rótulos são Record e acompanham.
const _situacoes: Igual<Esquemas['SituacaoAcervo'], SituacaoNoIndice> = true;
const _vigencia: Igual<Esquemas['SituacaoVigencia'], SituacaoVigencia> = true;
const _acoes: Igual<Esquemas['AcaoAcervo'], AcaoDoAcervo> = true;

export const paraDocumentoNoAcervo = (
  cru: DocumentoNoAcervoCru,
): DocumentoNoAcervo => ({
  documento: {
    identificador: cru.documento.identificador,
    titulo: cru.documento.titulo,
    orgao: cru.documento.orgao,
    tipo: cru.documento.tipo,
    formato: cru.documento.formato,
    url: cru.documento.url,
    dataPublicacao: cru.documento.data_publicacao,
    dataAcesso: cru.documento.data_acesso,
    versao: cru.documento.versao ?? null,
    vigencia: cru.documento.vigencia
      ? {
          texto: cru.documento.vigencia.texto ?? null,
          situacao: cru.documento.vigencia.situacao ?? null,
          fim: cru.documento.vigencia.fim ?? null,
        }
      : null,
    servicosRelacionados: cru.documento.servicos_relacionados ?? [],
    finalidade: cru.documento.finalidade,
  },
  estado: {
    situacao: cru.estado.situacao,
    motivo: cru.estado.motivo,
    paginas: cru.estado.paginas,
    trechos: cru.estado.trechos,
    suspenso: cru.estado.suspenso,
    foraDeVigencia: cru.estado.fora_de_vigencia,
    naFila: cru.estado.na_fila,
    arquivo: cru.estado.arquivo,
    coletadoEm: cru.estado.coletado_em,
    indexadoEm: cru.estado.indexado_em,
  },
  pendenteNaCuradoria: cru.pendente_na_curadoria,
  recorte: cru.recorte,
  recebeArquivo: cru.recebe_arquivo,
});

const paraEvento = (
  cru: FichaDoAcervoCru['eventos'][number],
): EventoDoAcervo => ({
  acao: cru.acao,
  detalhe: cru.detalhe,
  autor: cru.autor,
  em: cru.em,
});

export const paraFichaDoAcervo = (cru: FichaDoAcervoCru): FichaDoAcervo => ({
  ...paraDocumentoNoAcervo(cru),
  eventos: cru.eventos.map(paraEvento),
});

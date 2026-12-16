import type { components } from '@/core/api/esquema';
import type { Igual } from '@/core/lib/tipos';

import type { FonteOrientacao, Orientacao, SituacaoOrientacao } from './tipos';

type Esquemas = components['schemas'];
export type ConsultaCru = Esquemas['ConsultaOrientacao'];
export type RespostaCru = Esquemas['RespostaOrientacao'];
export type FaladaCru = Esquemas['PerguntaFalada'];
type FonteCru = Esquemas['FonteOrientacao'];

const _situacoes: Igual<Esquemas['SituacaoOrientacao'], SituacaoOrientacao> =
  true;

const lugar = (f: FonteCru) => (f.pagina ? `p. ${f.pagina}` : f.secao);

/** Um item por documento: a resposta costuma citar vários trechos do mesmo. */
function porDocumento(fontes: FonteCru[]): FonteOrientacao[] {
  const grupos = new Map<string, FonteOrientacao>();
  for (const f of fontes) {
    const grupo = grupos.get(f.documento_id) ?? {
      documento: f.documento_id,
      titulo: f.titulo,
      versao: f.versao,
      url: f.url,
      lugares: [],
      trechos: [],
    };
    const l = lugar(f);
    if (l && !grupo.lugares.includes(l)) grupo.lugares.push(l);
    const texto = f.trecho.trim();
    if (texto && !grupo.trechos.some((t) => t.texto === texto))
      grupo.trechos.push({ lugar: l ?? null, texto });
    grupos.set(f.documento_id, grupo);
  }
  return [...grupos.values()];
}

export const paraOrientacao = (cru: RespostaCru): Orientacao => ({
  situacao: cru.situacao,
  texto: cru.resposta,
  fontes: porDocumento(cru.fontes),
  servico: cru.servico,
});

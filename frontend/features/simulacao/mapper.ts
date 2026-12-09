import type { components } from '@/core/api/esquema';
import type { Igual } from '@/core/lib/tipos';

import type {
  Bloco,
  Categoria,
  Leitura,
  Media,
  PedidoSimulacao,
  ResultadoRegra,
  Sexo,
  Simulacao,
  TipoRequisito,
} from './tipos';

type Esquemas = components['schemas'];
export type PedidoCru = Esquemas['PedidoSimulacao'];
export type SimulacaoCru = Esquemas['Simulacao'];
type LeituraCru = Esquemas['Leitura'];
type RegraCru = Esquemas['ResultadoRegra'];

const _sexos: Igual<Esquemas['Sexo'], Sexo> = true;
const _categorias: Igual<Esquemas['Categoria'], Categoria> = true;
const _blocos: Igual<Esquemas['Bloco'], Bloco> = true;
const _requisitos: Igual<Esquemas['Requisito']['tipo'], TipoRequisito> = true;
const _medias: Igual<NonNullable<Esquemas['Provento']['media']>, Media> = true;

export const paraPedidoCru = (p: PedidoSimulacao): PedidoCru => ({
  nascimento: p.nascimento,
  sexo: p.sexo,
  categoria: p.categoria,
  ingresso_servico_publico: p.ingressoServicoPublico,
  ingresso_estado: p.ingressoEstado,
  ingresso_cargo: p.ingressoCargo,
  contribuicao_anterior: p.contribuicaoAnterior,
  tempo_especifico_anterior: p.tempoEspecificoAnterior,
});

const paraRegra = (r: RegraCru): ResultadoRegra => ({
  codigo: r.codigo,
  nome: r.nome,
  fundamento: r.fundamento,
  cumpreHoje: r.cumpre_hoje,
  cumpreEm: r.cumpre_em,
  requisitos: r.requisitos.map((q) => ({
    tipo: q.tipo,
    exigido: q.exigido,
    pedagio: q.pedagio ?? null,
    atual: q.atual,
    cumprido: q.cumprido,
  })),
  provento: r.provento
    ? {
        integral: r.provento.integral,
        percentual: r.provento.percentual ?? null,
        media: r.provento.media ?? null,
      }
    : null,
  divergencias: r.divergencias.map((d) => ({
    descricao: d.descricao,
    fonte: d.fonte,
    cumpreEm: d.cumpre_em,
  })),
});

function paraLeitura(l: LeituraCru): Leitura {
  const regras = l.regras.map(paraRegra);
  const porCodigo = (codigo: string | null) =>
    regras.find((r) => r.codigo === codigo) ?? null;
  return {
    criterios: l.criterios,
    bloco: l.bloco,
    regras,
    melhorHoje: porCodigo(l.melhor_hoje),
    maisProxima: porCodigo(l.mais_proxima),
  };
}

export const paraSimulacao = (cru: SimulacaoCru): Simulacao => ({
  referencia: cru.referencia,
  compulsoriaEm: cru.compulsoria_em,
  leituras: cru.leituras.map(paraLeitura),
  conflitoDeFontes: cru.conflito_de_fontes,
});

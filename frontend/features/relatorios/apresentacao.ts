import { TRACO } from '@/core/lib/formatos';
import type { NomesServico } from '@/features/servicos/tipos';
import { ROTULO_SITUACAO as ROTULO_PEDIDO } from '@/features/solicitacoes/tipos';

import {
  type Filtros,
  ROTULO_ATENDIMENTO,
  type SituacaoAtendimento,
  type TipoColuna,
  type Valor,
} from './tipos';

const MESES = [
  'jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez',
]; // prettier-ignore

/** 2026-07-01 → jul/2026: o mês inteiro, como a API o conta. */
export function mes(iso: string): string {
  const [ano, m] = iso.split('-');
  const nome = MESES[Number(m) - 1];
  return nome && ano ? `${nome}/${ano}` : iso;
}

const PERCENTUAL = new Intl.NumberFormat('pt-BR', {
  style: 'percent',
  maximumFractionDigits: 1,
});
const INTEIRO = new Intl.NumberFormat('pt-BR');

/** 0,6667 → 66,7%: a taxa vem de 0 a 1, com o denominador explicado no quadro. */
export const percentual = (taxa: number): string => PERCENTUAL.format(taxa);

/**
 * Os códigos da base em texto: sublinhado vira espaço e código de até três letras é sigla
 * (`ctc` → CTC), como no dashboard.
 */
export function legivel(codigo: string): string {
  if (codigo in ROTULO_ATENDIMENTO)
    return ROTULO_ATENDIMENTO[codigo as SituacaoAtendimento];
  if (codigo.length <= 3) return codigo.toUpperCase();
  const texto = codigo.replaceAll('_', ' ');
  return texto.charAt(0).toUpperCase() + texto.slice(1);
}

/** Uma célula do quadro; taxa nula é falta de denominador, não zero. */
export function celula(valor: Valor, tipo: TipoColuna): string {
  if (valor === null) return TRACO;
  switch (tipo) {
    case 'mes':
      return mes(String(valor));
    case 'taxa':
      return percentual(Number(valor));
    case 'inteiro':
      return INTEIRO.format(Number(valor));
    case 'texto':
      return legivel(String(valor));
  }
}

/** O período em uma linha: "jul/2026 a ago/2026", "desde jul/2026", "todo o período". */
export function periodo({ de, ate }: Pick<Filtros, 'de' | 'ate'>): string {
  if (de && ate)
    return de.slice(0, 7) === ate.slice(0, 7)
      ? mes(de)
      : `${mes(de)} a ${mes(ate)}`;
  if (de) return `desde ${mes(de)}`;
  if (ate) return `até ${mes(ate)}`;
  return 'Todo o período';
}

/** O serviço do recorte pelo nome do catálogo; sem o catálogo, o código. */
export const servicoDoRecorte = (
  codigo: NonNullable<Filtros['servico']>,
  nomes: NomesServico,
): string => nomes[codigo] ?? codigo;

/**
 * O recorte inteiro, para a lista: período, assunto e situação do atendimento e, quando o
 * relatório os filtrou, serviço e situação do pedido.
 */
export function recorte(filtros: Filtros, nomes: NomesServico = {}): string {
  const p = periodo(filtros);
  return [
    p.charAt(0).toUpperCase() + p.slice(1),
    filtros.categoria ? legivel(filtros.categoria) : 'todos os assuntos',
    filtros.situacao
      ? ROTULO_ATENDIMENTO[filtros.situacao].toLowerCase()
      : 'todas as situações',
    filtros.servico && servicoDoRecorte(filtros.servico, nomes),
    filtros.situacaoSolicitacao &&
      `pedidos: ${ROTULO_PEDIDO[filtros.situacaoSolicitacao].toLowerCase()}`,
  ]
    .filter(Boolean)
    .join(' · ');
}

export type Bloco =
  | { tipo: 'titulo'; texto: string }
  | { tipo: 'lista'; itens: string[] }
  | { tipo: 'paragrafo'; texto: string };

/**
 * O texto da minuta em blocos: o modelo escreve seções com `## ` e parágrafos, às vezes listas
 * com `- `. Só isso é interpretado, sem HTML: o resto aparece como foi escrito.
 */
export function blocosDoTexto(texto: string): Bloco[] {
  const blocos: Bloco[] = [];
  let corrente: string[] = [];
  const fechar = () => {
    const linhas = corrente.map((l) => l.trim()).filter(Boolean);
    corrente = [];
    if (linhas.length === 0) return;
    if (linhas.every((l) => /^[-*] /.test(l)))
      blocos.push({ tipo: 'lista', itens: linhas.map((l) => l.slice(2)) });
    else blocos.push({ tipo: 'paragrafo', texto: linhas.join('\n') });
  };
  for (const linha of texto.split('\n')) {
    const titulo = /^#{1,3} (.+)$/.exec(linha.trim());
    if (titulo) {
      fechar();
      blocos.push({ tipo: 'titulo', texto: titulo[1] });
    } else if (!linha.trim()) fechar();
    else corrente.push(linha);
  }
  fechar();
  return blocos;
}

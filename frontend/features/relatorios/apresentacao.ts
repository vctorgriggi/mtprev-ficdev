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

/** 116879 → 116.879, também nos eixos dos gráficos. */
export const inteiro = (valor: number): string => INTEIRO.format(valor);

const NOME_DO_CONJUNTO: Record<string, string> = {
  atendimentos: 'Atendimentos',
  solicitacoes: 'Solicitações',
};

/**
 * A versão dos dados em leitura de gente: "atendimentos: 2 lote(s), último 275f…" vira
 * "Atendimentos: 2 lotes". O texto original, com o identificador do último lote, fica para
 * quem precisa conferir. Formato que não reconhece passa como veio.
 */
export function versaoDosDados(texto: string): string {
  const partes = texto.split('; ').map((parte) => {
    const achada = /^([a-z_]+): (\d+) lote\(s\), último \S+$/.exec(parte);
    if (!achada) return null;
    const [, conjunto, lotes] = achada;
    const nome = NOME_DO_CONJUNTO[conjunto] ?? legivel(conjunto);
    return `${nome}: ${lotes} ${lotes === '1' ? 'lote' : 'lotes'}`;
  });
  return partes.every(Boolean) ? partes.join(' · ') : texto;
}

/** 0,6667 → 66,7%: a taxa vem de 0 a 1, com o denominador explicado no quadro. */
export const percentual = (taxa: number): string => PERCENTUAL.format(taxa);

// Os assuntos da base de atendimentos vêm sem acento; os conhecidos ganham o nome escrito.
const ROTULO_ASSUNTO: Record<string, string> = {
  alteracao_cadastral: 'Alteração cadastral',
  censo_mt_ms: 'Censo MT/MS',
  censo_prova_de_vida: 'Censo e prova de vida',
  concessao_aposentadoria: 'Concessão de aposentadoria',
  concessao_beneficios: 'Concessão de benefícios',
  consulta_processo: 'Consulta de processo',
  formulario_ctc: 'Formulário da CTC',
  isencao_ir: 'Isenção de IR',
  outras_duvidas: 'Outras dúvidas',
  pensao: 'Pensão',
  resultado_ctc: 'Resultado da CTC',
};

/**
 * Os códigos da base em texto: o nome do assunto quando é conhecido; senão, sublinhado vira
 * espaço e código de até três letras é sigla (`ctc` → CTC), como no dashboard.
 */
export function legivel(codigo: string): string {
  if (codigo in ROTULO_ATENDIMENTO)
    return ROTULO_ATENDIMENTO[codigo as SituacaoAtendimento];
  if (codigo in ROTULO_ASSUNTO) return ROTULO_ASSUNTO[codigo];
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
      return inteiro(Number(valor));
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

/** Alertas gravados antes da frase nova começam em minúscula ("afirma causa…"). */
export const alertaLegivel = (alerta: string): string =>
  alerta.charAt(0).toUpperCase() + alerta.slice(1);

/** O serviço do recorte pelo nome do catálogo; sem o catálogo, o código. */
export const servicoDoRecorte = (
  codigo: NonNullable<Filtros['servico']>,
  nomes: NomesServico,
): string => nomes[codigo] ?? codigo;

/**
 * O recorte em uma linha, para a lista: o período e só o que o relatório filtrou (assunto e
 * situação do atendimento, serviço e situação do pedido). A coluna é estreita: o que não filtra
 * não ocupa lugar.
 */
export function recorte(filtros: Filtros, nomes: NomesServico = {}): string {
  const p = periodo(filtros);
  return [
    p.charAt(0).toUpperCase() + p.slice(1),
    filtros.categoria && legivel(filtros.categoria),
    filtros.situacao && ROTULO_ATENDIMENTO[filtros.situacao].toLowerCase(),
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

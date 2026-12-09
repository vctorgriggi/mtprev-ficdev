import type { Provento, Requisito, TipoRequisito } from './tipos';

const MESES = [
  'janeiro',
  'fevereiro',
  'março',
  'abril',
  'maio',
  'junho',
  'julho',
  'agosto',
  'setembro',
  'outubro',
  'novembro',
  'dezembro',
];

/** "maio de 2032". A data vem da API como "AAAA-MM-DD", sem hora: lida em partes, sem fuso. */
export function mesEAno(iso: string): string {
  const [ano, mes] = iso.split('-').map(Number);
  return `${MESES[mes - 1]} de ${ano}`;
}

/** "02/05/2032". */
export function dataCurta(iso: string): string {
  const [ano, mes, dia] = iso.split('-');
  return `${dia}/${mes}/${ano}`;
}

/**
 * "27 anos e 7 meses". O exigido arredonda o mês para cima e o que a pessoa tem, para baixo:
 * a tela nunca mostra um requisito como cumprido antes da hora.
 */
export function anosEMeses(anos: number, arredondar: 'cima' | 'baixo'): string {
  // Os anos chegam com duas casas: 30,00 × 12 não pode virar 360,0000001 e ganhar um mês.
  const totalMeses = Math.round(anos * 12 * 100) / 100;
  const meses =
    arredondar === 'cima' ? Math.ceil(totalMeses) : Math.floor(totalMeses);
  const a = Math.floor(meses / 12);
  const m = meses % 12;
  const parteAnos = `${a} ${a === 1 ? 'ano' : 'anos'}`;
  if (m === 0) return parteAnos;
  const parteMeses = `${m} ${m === 1 ? 'mês' : 'meses'}`;
  return a === 0 ? parteMeses : `${parteAnos} e ${parteMeses}`;
}

const PONTOS = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 });

export const ROTULO_DO_REQUISITO: Record<TipoRequisito, string> = {
  idade: 'Idade',
  contribuicao: 'Tempo de contribuição',
  magisterio: 'Tempo de magistério',
  atividade_policial: 'Atividade policial',
  servico_publico: 'Serviço público',
  cargo: 'No cargo atual',
  pontos: 'Pontos (idade + tempo)',
};

export const exigidoDoRequisito = (q: Requisito): string =>
  q.tipo === 'pontos'
    ? `${PONTOS.format(q.exigido)} pontos`
    : anosEMeses(q.exigido, 'cima');

export const atualDoRequisito = (q: Requisito): string =>
  q.tipo === 'pontos'
    ? `${PONTOS.format(q.atual)} pontos`
    : anosEMeses(q.atual, 'baixo');

export function fraseDoProvento(p: Provento): string {
  if (p.integral)
    return 'integral, com paridade (a remuneração do cargo, reajustada junto com a dos servidores ativos).';
  const media =
    p.media === 'maiores_80'
      ? 'da média das 80% maiores contribuições'
      : 'da média de todas as contribuições';
  return `${p.percentual}% ${media}, reajustado para manter o valor real.`;
}

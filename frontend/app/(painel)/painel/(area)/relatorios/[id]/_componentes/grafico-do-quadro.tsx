'use client';

import { BarChart } from '@mui/x-charts/BarChart';
import { LineChart } from '@mui/x-charts/LineChart';

import {
  inteiro,
  legivel,
  mes,
  percentual,
} from '@/features/relatorios/apresentacao';
import type { Quadro, Valor } from '@/features/relatorios/tipos';

// Uma série: a cor da marca, que o tema troca no escuro. Várias (os canais): as mesmas do
// dashboard, em ordem fixa, para filtrar não repintar o canal que sobra.
const COR_UNICA = 'var(--mtprev-palette-primary-main)';
const COR_DO_CANAL: Record<string, string> = {
  presencial: '#257de0',
  telefone: '#f47230',
  digital: '#00b894',
};
const ALTURA = 260;

type Linha = Record<string, Valor>;
const numero = (v: Valor): number | null =>
  v === null || v === undefined ? null : Number(v);
const meses = (linhas: Linha[]) => [
  ...new Set(linhas.map((l) => String(l.mes))),
];
const formatoTaxa = (v: number | null) => (v === null ? '—' : percentual(v));
const contagem = (v: number | null) => (v === null ? '—' : inteiro(v));

function PorCanal({ linhas }: { linhas: Linha[] }) {
  const eixo = meses(linhas);
  const canais = [...new Set(linhas.map((l) => String(l.canal)))];
  return (
    <LineChart
      height={ALTURA}
      xAxis={[{ scaleType: 'point', data: eixo, valueFormatter: mes }]}
      yAxis={[
        { label: 'Atendimentos', tickMinStep: 1, valueFormatter: contagem },
      ]}
      series={canais.map((canal) => ({
        label: legivel(canal),
        valueFormatter: contagem,
        color: COR_DO_CANAL[canal] ?? COR_UNICA,
        data: eixo.map((m) =>
          numero(
            linhas.find((l) => l.mes === m && l.canal === canal)
              ?.atendimentos ?? null,
          ),
        ),
      }))}
    />
  );
}

function Taxa({
  linhas,
  campo,
  rotulo,
}: {
  linhas: Linha[];
  campo: string;
  rotulo: string;
}) {
  return (
    <LineChart
      height={ALTURA}
      hideLegend
      xAxis={[
        {
          scaleType: 'point',
          data: linhas.map((l) => String(l.mes)),
          valueFormatter: mes,
        },
      ]}
      yAxis={[{ label: rotulo, min: 0, max: 1, valueFormatter: formatoTaxa }]}
      series={[
        {
          label: rotulo,
          color: COR_UNICA,
          data: linhas.map((l) => numero(l[campo] ?? null)),
          valueFormatter: formatoTaxa,
        },
      ]}
    />
  );
}

function Barras({
  rotulos,
  valores,
  titulo,
}: {
  rotulos: string[];
  valores: number[];
  titulo: string;
}) {
  return (
    <BarChart
      height={Math.max(160, rotulos.length * 40 + 60)}
      layout="horizontal"
      hideLegend
      borderRadius={4}
      yAxis={[{ scaleType: 'band', data: rotulos, width: 140 }]}
      xAxis={[{ label: titulo, tickMinStep: 1, valueFormatter: contagem }]}
      series={[
        {
          label: titulo,
          color: COR_UNICA,
          data: valores,
          valueFormatter: contagem,
        },
      ]}
    />
  );
}

/**
 * O gráfico de cada quadro, na mesma forma do dashboard. Quadro sem gráfico definido, sem as
 * colunas esperadas ou sem linhas fica só na tabela, que vem logo abaixo.
 */
export function GraficoDoQuadro({ quadro }: { quadro: Quadro }) {
  const { linhas } = quadro;
  const tem = (...campos: string[]) =>
    linhas.length > 0 && campos.every((c) => c in linhas[0]);
  switch (quadro.nome) {
    case 'atendimentos_por_canal':
      return tem('mes', 'canal', 'atendimentos') ? (
        <PorCanal linhas={linhas} />
      ) : null;
    case 'atendimentos_por_assunto': {
      if (!tem('assunto', 'atendimentos')) return null;
      const dez = linhas.slice(0, 10);
      return (
        <Barras
          rotulos={dez.map((l) => legivel(String(l.assunto)))}
          valores={dez.map((l) => Number(l.atendimentos))}
          titulo="Atendimentos"
        />
      );
    }
    case 'satisfacao_mensal':
      return tem('mes', 'taxa_satisfacao') ? (
        <Taxa linhas={linhas} campo="taxa_satisfacao" rotulo="Satisfação" />
      ) : null;
    case 'canal_digital':
      return tem('mes', 'participacao_digital') ? (
        <Taxa
          linhas={linhas}
          campo="participacao_digital"
          rotulo="Participação do digital"
        />
      ) : null;
    case 'qualidade_dos_dados': {
      if (!tem('medida', 'quantidade')) return null;
      const recusas = linhas.filter((l) =>
        String(l.medida).startsWith('recusados_'),
      );
      if (recusas.length === 0) return null;
      return (
        <Barras
          rotulos={recusas.map((l) =>
            legivel(String(l.medida).replace(/^recusados_/, '')),
          )}
          valores={recusas.map((l) => Number(l.quantidade))}
          titulo="Registros recusados"
        />
      );
    }
    default:
      return null;
  }
}

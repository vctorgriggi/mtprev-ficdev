import Link from 'next/link';
import type { RefObject } from 'react';

import type { Tom } from '@/core/lib/tipos';
import { Assinatura, Aviso, Pill } from '@/core/publico/blocos';
import { classeBotao } from '@/core/publico/estilos';
import { Icone } from '@/core/publico/icone';
import {
  anosEMeses,
  atualDoRequisito,
  dataCurta,
  exigidoDoRequisito,
  fraseDoProvento,
  mesEAno,
  ROTULO_DO_REQUISITO,
} from '@/features/simulacao/textos';
import type {
  Leitura,
  ResultadoRegra,
  Simulacao,
} from '@/features/simulacao/tipos';

export const SIMULACAO_OFICIAL = '/solicitar?servico=MTP02';

function situacao(r: ResultadoRegra): { tom: Tom; texto: string } {
  if (r.cumpreHoje) return { tom: 'success', texto: 'Já cumpre' };
  if (r.cumpreEm)
    return { tom: 'info', texto: `A partir de ${mesEAno(r.cumpreEm)}` };
  return { tom: 'neutral', texto: 'Não alcança antes dos 75 anos' };
}

function Conclusao({
  leitura,
  compulsoriaEm,
}: {
  leitura: Leitura;
  compulsoriaEm: string;
}) {
  const { melhorHoje, maisProxima } = leitura;
  const [titulo, texto] = melhorHoje
    ? [
        'Você já cumpre os requisitos para se aposentar',
        `A mais vantajosa hoje é a ${melhorHoje.nome.toLowerCase()}.${melhorHoje.provento ? ` Provento: ${fraseDoProvento(melhorHoje.provento)}` : ''}`,
      ]
    : maisProxima?.cumpreEm
      ? [
          `Sua data mais próxima: ${mesEAno(maisProxima.cumpreEm)}`,
          `Pela ${maisProxima.nome.toLowerCase()}, se você continuar contribuindo sem interrupção no mesmo cargo.`,
        ]
      : [
          'Nenhuma regra voluntária antes dos 75 anos',
          `Aos 75 anos, em ${dataCurta(compulsoriaEm)}, a aposentadoria é compulsória, com provento proporcional ao tempo de contribuição.`,
        ];
  return (
    <div
      className={`rounded-card border-l-4 p-5 sm:p-6 ${melhorHoje ? 'border-success bg-success-bg' : 'border-primary bg-primary-tint'}`}
    >
      <p className="text-xl font-bold tracking-tight text-text-strong">
        {titulo}
      </p>
      <p className="mt-2 max-w-prose text-pretty text-text-strong">{texto}</p>
    </div>
  );
}

function Requisitos({ regra }: { regra: ResultadoRegra }) {
  return (
    <table className="w-full text-left text-sm">
      <caption className="sr-only">Requisitos da {regra.nome}</caption>
      <thead className="text-text-muted">
        <tr className="border-b border-border">
          <th scope="col" className="py-2 pr-3 font-medium">
            Requisito
          </th>
          <th scope="col" className="py-2 pr-3 font-medium">
            Exigido
          </th>
          <th scope="col" className="py-2 font-medium">
            Você tem hoje
          </th>
        </tr>
      </thead>
      <tbody>
        {regra.requisitos.map((q) => (
          <tr
            key={q.tipo}
            className="border-b border-border align-top last:border-0"
          >
            <th
              scope="row"
              className="py-2.5 pr-3 font-medium text-text-strong"
            >
              {ROTULO_DO_REQUISITO[q.tipo]}
            </th>
            <td className="py-2.5 pr-3 text-text-strong">
              {exigidoDoRequisito(q)}
              {q.pedagio !== null && q.pedagio > 0 && (
                <span className="block text-xs text-text-muted">
                  inclui {anosEMeses(q.pedagio, 'cima')} de pedágio
                </span>
              )}
            </td>
            <td className="py-2.5 text-text-strong">
              {atualDoRequisito(q)}
              {q.cumprido ? (
                <span className="flex items-center gap-1 text-xs font-semibold text-success">
                  <Icone nome="sucesso" className="size-3.5" />
                  Cumprido
                </span>
              ) : (
                <span className="block text-xs font-semibold text-text-muted">
                  Falta
                </span>
              )}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Regra({
  regra,
  referencia,
}: {
  regra: ResultadoRegra;
  referencia: string;
}) {
  const s = situacao(regra);
  return (
    <li className="rounded-card border border-border bg-surface p-5 shadow-card sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
        <div>
          <h4 className="text-lg font-semibold tracking-tight">{regra.nome}</h4>
          <p className="text-sm text-text-muted">{regra.fundamento}</p>
        </div>
        <Pill tom={s.tom}>{s.texto}</Pill>
      </div>
      <div className="mt-4">
        <Requisitos regra={regra} />
      </div>
      {regra.provento && (
        <p className="mt-4 text-sm text-text-strong">
          <span className="font-semibold">Provento: </span>
          {fraseDoProvento(regra.provento)}
        </p>
      )}
      {regra.divergencias.map((d) => (
        <p
          key={d.fonte}
          className="mt-4 rounded-btn bg-warning-bg p-3 text-sm text-text-strong"
        >
          <span className="font-semibold">Fontes divergem: </span>
          {d.descricao}{' '}
          {d.cumpreEm === null
            ? 'Pelo outro valor, a regra não é alcançada antes dos 75 anos.'
            : d.cumpreEm <= referencia
              ? 'Pelo outro valor, você já cumpriria esta regra.'
              : `Pelo outro valor, você cumpriria a partir de ${mesEAno(d.cumpreEm)}.`}
          <span className="mt-1 block text-xs text-text-muted">{d.fonte}</span>
        </p>
      ))}
    </li>
  );
}

function LeituraSimulada({
  leitura,
  simulacao,
  numero,
}: {
  leitura: Leitura;
  simulacao: Simulacao;
  numero: number | null;
}) {
  return (
    <section
      aria-labelledby={`leitura-${numero ?? 0}`}
      className="mt-subsection first:mt-8"
    >
      {numero !== null ? (
        <>
          <h3
            id={`leitura-${numero}`}
            className="text-xl font-bold tracking-tight"
          >
            Leitura {numero}:{' '}
            {leitura.bloco === 'transicao'
              ? 'regras de transição'
              : 'regra geral'}
          </h3>
          <ul className="mt-1 text-sm text-text-muted">
            {leitura.criterios.map((c) => (
              <li key={c.fonte + c.descricao}>
                {c.descricao} ({c.fonte}).
              </li>
            ))}
          </ul>
        </>
      ) : (
        <h3 id="leitura-0" className="sr-only">
          {leitura.bloco === 'transicao'
            ? 'Regras de transição'
            : 'Regra geral'}
        </h3>
      )}
      <div className="mt-4">
        <Conclusao leitura={leitura} compulsoriaEm={simulacao.compulsoriaEm} />
      </div>
      <ul className="mt-6 space-y-4">
        {leitura.regras.map((r) => (
          <Regra key={r.codigo} regra={r} referencia={simulacao.referencia} />
        ))}
      </ul>
    </section>
  );
}

export function ResultadoSimulacao({
  simulacao,
  titulo,
}: {
  simulacao: Simulacao;
  titulo: RefObject<HTMLHeadingElement | null>;
}) {
  const variasLeituras = simulacao.leituras.length > 1;
  return (
    <section
      aria-labelledby="resultado-titulo"
      className="mt-subsection max-w-4xl"
    >
      <Assinatura className="mb-3" />
      <h2
        id="resultado-titulo"
        ref={titulo}
        tabIndex={-1}
        className="text-2xl font-bold tracking-tight focus:outline-none"
      >
        Resultado da simulação
      </h2>
      <p className="mt-2 text-text-muted">
        Simulado em {dataCurta(simulacao.referencia)}. É uma estimativa: quem
        decide é o MTPrev, na análise do pedido.
      </p>

      {simulacao.compulsoriaEm <= simulacao.referencia && (
        <div className="mt-6">
          <Aviso tom="atencao" titulo="Idade da compulsória" id="compulsoria">
            <p>
              Você completou 75 anos em {dataCurta(simulacao.compulsoriaEm)}: a
              aposentadoria é compulsória. Fale com o MTPrev.
            </p>
          </Aviso>
        </div>
      )}

      {simulacao.conflitoDeFontes && (
        <div className="mt-6">
          <Aviso
            tom="atencao"
            titulo="As fontes oficiais divergem no seu caso"
            id="conflito"
          >
            <p>
              {variasLeituras
                ? 'A norma e a cartilha do MTPrev não dizem o mesmo sobre quem fica nas regras de transição, e no seu caso isso muda o resultado. Mostramos cada leitura abaixo.'
                : 'A norma e a cartilha do MTPrev usam valores diferentes numa regra que muda o seu resultado. O detalhe está na regra marcada.'}{' '}
              Só o MTPrev pode dizer qual vale para você.
            </p>
            <p>
              <Link href={SIMULACAO_OFICIAL} className={classeBotao('ghost')}>
                Pedir a simulação oficial
              </Link>
            </p>
          </Aviso>
        </div>
      )}

      {simulacao.leituras.map((l, i) => (
        <LeituraSimulada
          key={l.criterios.map((c) => c.fonte).join()}
          leitura={l}
          simulacao={simulacao}
          numero={variasLeituras ? i + 1 : null}
        />
      ))}
    </section>
  );
}

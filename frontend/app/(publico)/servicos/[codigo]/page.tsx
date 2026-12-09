import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';
import { Suspense } from 'react';

import {
  Aviso,
  CabecalhoSecao,
  type Fato,
  Fatos,
  FichaSecao,
  LinkExterno,
  Lista,
  Trilha,
} from '@/core/publico/blocos';
import { TELEFONE } from '@/core/publico/contato';
import { classeBotao } from '@/core/publico/estilos';
import { obterServico } from '@/features/servicos/api';
import { ACOMPANHAR, viraPedido } from '@/features/servicos/tipos';

import { ErroCarga } from '../../_componentes/servicos';

// Aposentadoria e simulação: o simulador do portal adianta a resposta.
const COM_SIMULADOR = new Set(['MTP01', 'MTP02']);

async function Ficha({
  params,
}: {
  params: PageProps<'/servicos/[codigo]'>['params'];
}) {
  const { codigo } = await params;
  const r = await obterServico(codigo);
  if (!r.ok) {
    if (r.falha.tipo === 'nao_encontrado') notFound();
    return <ErroCarga falha={r.falha} />;
  }
  const s = r.dados;
  const fatos: Fato[] = [
    {
      icone: 'pessoas',
      rotulo: 'Quem pode pedir',
      valor: s.quemPode ?? 'Não informado nas fontes oficiais',
    },
    {
      icone: 'relogio',
      rotulo: 'Prazo',
      valor: s.prazo ?? 'Não informado nas fontes oficiais',
    },
    { icone: 'canal', rotulo: 'Canais', valor: s.canais.join(' · ') },
  ];

  return (
    <>
      <Trilha
        trilha={[{ href: '/servicos', rotulo: 'Serviços' }, { rotulo: s.nome }]}
      />
      <div className="container-page py-section">
        <CabecalhoSecao
          as="h1"
          titulo={s.nome}
          lead={s.perguntaExemplo}
          acao={
            <div className="flex flex-wrap gap-3">
              {COM_SIMULADOR.has(s.codigo) && (
                <Link href="/simulador" className={classeBotao('ghost')}>
                  Simular agora
                </Link>
              )}
              {viraPedido(s.codigo) ? (
                <Link
                  href={`/solicitar?servico=${s.codigo}`}
                  className={classeBotao()}
                >
                  Fazer um pedido
                </Link>
              ) : (
                <Link href={ACOMPANHAR} className={classeBotao()}>
                  Acompanhar pedido
                </Link>
              )}
            </div>
          }
        />
        <div className="mt-subsection">
          <Fatos fatos={fatos} />
        </div>

        {s.documentos.length > 0 && (
          <FichaSecao id="documentos" titulo="Documentos">
            <Lista itens={s.documentos} />
          </FichaSecao>
        )}
        <FichaSecao id="como-pedir" titulo="Como pedir">
          <Lista itens={s.comoPedir} />
        </FichaSecao>

        {s.lacunas.length > 0 && (
          <div className="mt-subsection max-w-3xl">
            <Aviso
              tom="atencao"
              titulo="O que as fontes oficiais não dizem"
              id="lacunas"
            >
              <Lista itens={s.lacunas} />
              <p>Para esses pontos, fale com o atendimento: {TELEFONE}.</p>
            </Aviso>
          </div>
        )}

        <FichaSecao
          id="fontes"
          titulo="Fontes oficiais"
          lead="As orientações acima vêm destas páginas."
        >
          <ul className="space-y-2">
            {s.fontes.map((url) => (
              <li key={url}>
                <LinkExterno href={url}>{legivel(url)}</LinkExterno>
              </li>
            ))}
          </ul>
        </FichaSecao>
      </div>
    </>
  );
}

export async function generateMetadata({
  params,
}: PageProps<'/servicos/[codigo]'>): Promise<Metadata> {
  const r = await obterServico((await params).codigo);
  return r.ok ? { title: r.dados.nome } : {};
}

/** A URL com acentos em vez de `%C3%A9`; com `%` malformado, a crua, em vez de derrubar a página. */
function legivel(url: string): string {
  try {
    return decodeURI(url);
  } catch {
    return url;
  }
}

export default function PaginaServico(props: PageProps<'/servicos/[codigo]'>) {
  return (
    <Suspense
      fallback={
        <div className="container-page min-h-96 py-section" aria-busy="true" />
      }
    >
      <Ficha params={props.params} />
    </Suspense>
  );
}

import type { Metadata } from 'next';
import Link from 'next/link';
import { Suspense } from 'react';

import { NOVO_PEDIDO_NA_AREA } from '@/core/auth/cookie';
import { dataHora } from '@/core/lib/formatos';
import {
  Aviso,
  CabecalhoSecao,
  Card,
  Pill,
  Trilha,
} from '@/core/publico/blocos';
import { classeBotao } from '@/core/publico/estilos';
import { listarMeusPedidos } from '@/features/segurado/api';
import { caminhoDoPedido } from '@/features/segurado/tipos';
import { nomesDosServicos } from '@/features/servicos/api';
import { ROTULO_ETAPA, TOM_ETAPA } from '@/features/solicitacoes/tipos';

import { BarraDaSessao } from './_componentes/sessao';

export const metadata: Metadata = { title: 'Meus pedidos' };

async function MeusPedidos() {
  const [r, nomes] = await Promise.all([
    listarMeusPedidos(),
    nomesDosServicos(),
  ]);
  if (!r.ok)
    return (
      <Aviso tom="atencao" titulo="Não foi possível carregar" id="erro-carga">
        <p>{r.falha.mensagem}</p>
      </Aviso>
    );
  if (r.dados.length === 0)
    return (
      <div className="rounded-card border border-border bg-surface p-6 shadow-card">
        <p className="text-lg font-bold text-text-strong">
          Nenhum pedido ainda
        </p>
        <p className="mt-2 text-pretty text-text">
          Os pedidos que você fizer depois de entrar aparecem nesta lista. Os
          feitos sem entrar seguem com o protocolo e o código.
        </p>
        <Link href={NOVO_PEDIDO_NA_AREA} className={`mt-5 ${classeBotao()}`}>
          Fazer um pedido
        </Link>
      </div>
    );
  return (
    <ul className="space-y-4">
      {r.dados.map((p) => (
        <li key={p.protocolo}>
          <Card href={caminhoDoPedido(p.protocolo)} className="p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="font-bold text-text-strong group-hover:text-link">
                  {nomes[p.servico] ?? p.servico}
                </p>
                <p className="mt-1 text-sm text-text-muted">
                  {p.protocolo} · aberto em {dataHora(p.criadaEm)}
                </p>
              </div>
              <Pill tom={TOM_ETAPA[p.etapa]}>{ROTULO_ETAPA[p.etapa]}</Pill>
            </div>
            <p className="mt-3 text-sm text-text-muted">
              Última atualização em {dataHora(p.atualizadaEm)}
            </p>
          </Card>
        </li>
      ))}
    </ul>
  );
}

export default function PaginaMinhaArea() {
  return (
    <>
      <Trilha trilha={[{ rotulo: 'Área do segurado' }]} />
      <div className="container-page py-section">
        <CabecalhoSecao
          as="h1"
          titulo="Meus pedidos"
          lead="Os pedidos ligados ao seu cadastro, do mais recente ao mais antigo. Toda resposta é conferida por um servidor do MTPrev antes de chegar a você."
          acao={
            <Link href={NOVO_PEDIDO_NA_AREA} className={classeBotao()}>
              Fazer um pedido
            </Link>
          }
        />
        <div className="mt-subsection max-w-3xl space-y-6">
          <Suspense fallback={<div className="min-h-40" aria-busy="true" />}>
            <BarraDaSessao />
            <MeusPedidos />
          </Suspense>
        </div>
      </div>
    </>
  );
}

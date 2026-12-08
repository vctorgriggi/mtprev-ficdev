import type { Metadata } from 'next';
import { Suspense } from 'react';

import { CabecalhoSecao, Trilha } from '@/core/publico/blocos';
import { listarServicos } from '@/features/servicos/api';

import {
  ErroCarga,
  GradeServicos,
  GradeServicosCarregando,
} from '../_componentes/servicos';

export const metadata: Metadata = { title: 'Serviços' };

async function Servicos() {
  const r = await listarServicos();
  return r.ok ? (
    <GradeServicos servicos={r.dados.filter((s) => s.codigo !== 'OUTROS')} />
  ) : (
    <ErroCarga falha={r.falha} />
  );
}

export default function PaginaServicos() {
  return (
    <>
      <Trilha trilha={[{ rotulo: 'Serviços' }]} />
      <div className="container-page py-section">
        <CabecalhoSecao
          as="h1"
          titulo="Serviços"
          lead="Os serviços do MTPrev com as orientações das fontes oficiais."
        />
        <div className="mt-subsection">
          <Suspense fallback={<GradeServicosCarregando />}>
            <Servicos />
          </Suspense>
        </div>
      </div>
    </>
  );
}

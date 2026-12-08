import Form from 'next/form';
import { Suspense } from 'react';

import { CabecalhoSecao } from '@/core/publico/blocos';
import { classeBotao, CONTROLE, ROTULO } from '@/core/publico/estilos';
import { listarServicos } from '@/features/servicos/api';

import {
  ErroCarga,
  GradeServicos,
  GradeServicosCarregando,
} from './_componentes/servicos';

async function Servicos() {
  const r = await listarServicos();
  return r.ok ? (
    <GradeServicos servicos={r.dados.filter((s) => s.codigo !== 'OUTROS')} />
  ) : (
    <ErroCarga falha={r.falha} />
  );
}

export default function Inicio() {
  return (
    <>
      <section className="relative isolate bg-linear-to-br from-band-from to-band-to">
        <div className="container-page flex min-h-72 flex-col justify-end py-10 lg:min-h-80">
          <div className="rise-in max-w-3xl">
            <h1 className="text-display font-bold tracking-tight text-white">
              Atendimento ao Segurado
            </h1>
            <p className="mt-3 text-hero-lead text-white/95">
              Orientação sobre aposentadoria, pensão, certidões e o andamento do
              seu pedido no Mato Grosso Previdência.
            </p>
          </div>
        </div>
        <div
          className="h-1.5 bg-linear-to-r from-primary via-primary to-accent"
          aria-hidden="true"
        />
      </section>

      <section className="container-page py-section">
        <CabecalhoSecao
          titulo="Serviços"
          lead="Escolha um serviço para ver quem pode pedir, os documentos, o prazo e os canais, sempre com a fonte oficial."
        />
        <div className="mt-subsection">
          <Suspense fallback={<GradeServicosCarregando />}>
            <Servicos />
          </Suspense>
        </div>
      </section>

      <section className="bg-primary-tint">
        <div className="container-page py-section">
          <CabecalhoSecao
            titulo="Já fez um pedido?"
            lead="Informe o número do protocolo para ver em que etapa ele está."
          />
          <Form
            action="/acompanhar"
            className="mt-8 flex max-w-xl flex-col gap-3 sm:flex-row sm:items-end"
          >
            <label className="flex-1">
              <span className={ROTULO}>Protocolo</span>
              <input
                name="protocolo"
                required
                placeholder="MTP-2026-000001"
                className={`mt-1.5 ${CONTROLE}`}
              />
            </label>
            <button type="submit" className={classeBotao()}>
              Acompanhar
            </button>
          </Form>
        </div>
      </section>
    </>
  );
}

import type { Metadata } from 'next';

import { CabecalhoSecao, Trilha } from '@/core/publico/blocos';

import { ComoFunciona } from './_componentes/como-funciona';

export const metadata: Metadata = { title: 'Como funciona' };

export default function PaginaComoFunciona() {
  return (
    <>
      <Trilha trilha={[{ rotulo: 'Como funciona' }]} />
      <div className="container-page py-section">
        <CabecalhoSecao
          as="h1"
          titulo="Como o protótipo funciona"
          lead="As peças da plataforma, o caminho de um pedido e os casos usados na feira. Em cada passo, a cor diz quem age: uma pessoa, a inteligência artificial ou o código."
        />
        <div className="mt-subsection">
          <ComoFunciona />
        </div>
      </div>
    </>
  );
}

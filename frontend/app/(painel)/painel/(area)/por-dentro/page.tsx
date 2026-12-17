import type { Metadata } from 'next';

import { PorDentro } from './_componentes/por-dentro';

export const metadata: Metadata = { title: 'Por dentro' };

/** Fora do menu: aberta pelo endereço, para explicar a plataforma na apresentação. */
export default function PaginaPorDentro() {
  return <PorDentro />;
}

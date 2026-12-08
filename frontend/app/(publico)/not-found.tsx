import Link from 'next/link';

import { CabecalhoSecao } from '@/core/publico/blocos';
import { classeBotao } from '@/core/publico/estilos';

export default function NaoEncontrado() {
  return (
    <div className="container-page py-section">
      <CabecalhoSecao
        as="h1"
        titulo="Página não encontrada"
        lead="O endereço pode ter mudado ou o código do serviço está incorreto."
      />
      <div className="mt-subsection flex flex-wrap gap-4">
        <Link href="/servicos" className={classeBotao()}>
          Ver os serviços
        </Link>
        <Link href="/acompanhar" className={classeBotao('ghost')}>
          Acompanhar um pedido
        </Link>
      </div>
    </div>
  );
}

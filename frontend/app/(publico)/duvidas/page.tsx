import type { Metadata } from 'next';

import { Aviso, CabecalhoSecao, Trilha } from '@/core/publico/blocos';
import { SUGESTOES_GERAIS } from '@/features/orientacao/sugestoes';

import { Conversa } from '../_componentes/conversa';

export const metadata: Metadata = { title: 'Tire suas dúvidas' };

export default function PaginaDuvidas() {
  return (
    <>
      <Trilha trilha={[{ rotulo: 'Tire suas dúvidas' }]} />
      <div className="container-page py-section">
        <CabecalhoSecao
          as="h1"
          titulo="Tire suas dúvidas"
          lead="Pergunte sobre aposentadoria, pensão, certidões e os outros serviços do MTPrev."
        />
        <div className="mt-subsection max-w-3xl space-y-8">
          <Aviso
            tom="atencao"
            titulo="Você conversa com um assistente virtual"
            id="aviso-ia"
          >
            <p>
              É um programa de computador com inteligência artificial, não um
              servidor do MTPrev. Ele responde só com o que está nos documentos
              oficiais e mostra de onde tirou cada informação; quando não
              encontra, diz que não sabe.
            </p>
            <p>
              Ele não decide nada sobre benefícios. Para um caso seu, faça um
              pedido: um servidor analisa e responde. Para ver um pedido, ele
              pede o protocolo e o código de acompanhamento.
            </p>
          </Aviso>
          <Conversa sugestoes={SUGESTOES_GERAIS} />
        </div>
      </div>
    </>
  );
}

import type { Metadata } from 'next';
import Link from 'next/link';

import {
  CabecalhoSecao,
  FichaSecao,
  Lista,
  Trilha,
} from '@/core/publico/blocos';

import { FormularioSimulacao } from './formulario';
import { SIMULACAO_OFICIAL } from './resultado';

export const metadata: Metadata = { title: 'Simular aposentadoria' };

const PREMISSAS = [
  'Você continua contribuindo, sem interrupção, e no mesmo cargo até a data indicada.',
  'Quem ingressou no serviço público até 21/08/2020 fica nas regras de transição; quem ingressou depois, na regra geral. Onde a norma e a cartilha do MTPrev divergem, o resultado mostra as duas leituras.',
  'Provento integral, com paridade, supõe que você não aderiu à previdência complementar.',
  'O tempo é contado em dias, em anos de 365,25 dias. A certidão oficial conta dia a dia e pode diferir em alguns dias.',
];

const FORA = [
  'Atividade especial, com exposição a agentes nocivos.',
  'Pessoa com deficiência.',
  'Incapacidade permanente.',
  'Direito adquirido por regras anteriores a 21/08/2020.',
  'Pensão por morte.',
];

export default function PaginaSimulador() {
  return (
    <>
      <Trilha trilha={[{ rotulo: 'Simular aposentadoria' }]} />
      <div className="container-page py-section">
        <CabecalhoSecao
          as="h1"
          titulo="Simular aposentadoria"
          lead="Veja quais regras você já cumpre e quando cumpre as outras. Nada do que você digita fica guardado."
        />
        <div className="mt-subsection">
          <FormularioSimulacao />
        </div>

        <FichaSecao
          id="premissas"
          titulo="O que o simulador considera"
          lead="As regras vêm da Constituição de Mato Grosso (EC 92/2020), da EC federal 103/2019 e da cartilha do MTPrev."
        >
          <Lista itens={PREMISSAS} />
        </FichaSecao>
        <FichaSecao
          id="fora"
          titulo="O que fica de fora"
          lead="Para estes casos, peça a simulação oficial ao MTPrev."
        >
          <Lista itens={FORA} />
          <Link
            href={SIMULACAO_OFICIAL}
            className="mt-6 inline-block link-texto"
          >
            Pedir a simulação oficial
          </Link>
        </FichaSecao>
      </div>
    </>
  );
}

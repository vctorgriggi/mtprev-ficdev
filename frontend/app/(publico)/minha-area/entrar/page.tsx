import type { Metadata } from 'next';
import Link from 'next/link';

import { Aviso, CabecalhoSecao, Trilha } from '@/core/publico/blocos';

import { FormularioEntrada } from './formulario';

export const metadata: Metadata = { title: 'Entrar na área do segurado' };

export default function PaginaEntrarNaArea() {
  return (
    <>
      <Trilha trilha={[{ rotulo: 'Área do segurado' }]} />
      <div className="container-page py-section">
        <CabecalhoSecao
          as="h1"
          titulo="Área do segurado"
          lead="Entre com o seu CPF e a sua senha para ver os seus pedidos, enviar o que falta e ler as respostas."
        />
        <div className="mt-subsection grid max-w-4xl gap-6 md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
          <div className="rounded-card border border-border bg-surface p-6 shadow-card">
            <FormularioEntrada />
          </div>
          <div className="space-y-6">
            <Aviso
              tom="atencao"
              titulo="Ambiente de demonstração"
              id="demonstracao"
            >
              <p>
                Esta área usa apenas contas fictícias, criadas para demonstrar o
                atendimento. Não é o login oficial do Governo de Mato Grosso e
                não aceita a sua senha de nenhum outro serviço.
              </p>
            </Aviso>
            <div className="space-y-2 text-pretty text-text">
              <h2 className="font-semibold text-text-strong">
                Como se consegue acesso
              </h2>
              <p>
                Não há cadastro pelo site: a conta parte do cadastro de
                segurados do MTPrev. Nesta demonstração, as contas fictícias são
                entregues pela equipe do projeto a quem avalia.
              </p>
            </div>
            <p className="text-pretty text-text">
              Sem acesso? Você pode{' '}
              <Link href="/solicitar" className="link-texto">
                fazer um pedido sem entrar
              </Link>{' '}
              e{' '}
              <Link href="/acompanhar" className="link-texto">
                acompanhar com o protocolo e o código
              </Link>
              .
            </p>
          </div>
        </div>
      </div>
    </>
  );
}

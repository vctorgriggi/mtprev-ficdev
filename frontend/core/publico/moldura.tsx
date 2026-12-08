import Link from 'next/link';

import { CHAVE_TEMA } from '@/core/lib/preferencias';

import { Acessibilidade } from './acessibilidade';
import { Icone } from './icone';
import { NavegacaoPrincipal } from './navegacao';

/**
 * Roda no <head>, antes da 1ª pintura: aplica tema e tamanho de texto salvos, sem piscar.
 * Script clássico, sem import: vai como texto para a página.
 */
export const SCRIPT_PREFERENCIAS = `try{var t=localStorage.getItem('${CHAVE_TEMA}');document.documentElement.classList.toggle('dark',t==='dark'||((!t||t==='system')&&matchMedia('(prefers-color-scheme: dark)').matches));var f=localStorage.getItem('fonte');if(f&&['-2','-1','1','2','3'].indexOf(f)>=0)document.documentElement.dataset.fonte=f}catch(e){}`;

export function BarraTopo() {
  return (
    <header className="bg-primary text-primary-fg [&_:is(a,button):focus-visible]:outline-primary-fg">
      <div className="container-page flex flex-wrap items-center justify-between gap-x-6 gap-y-2 py-2.5">
        <Link
          href="/"
          className="font-semibold tracking-tight underline-offset-4 hover:underline"
        >
          MTPrev · Atendimento ao Segurado
        </Link>
        <div className="flex items-center gap-4">
          <NavegacaoPrincipal />
          <Acessibilidade />
        </div>
      </div>
    </header>
  );
}

export function Rodape() {
  return (
    <footer className="bg-footer-bg text-footer-fg">
      <div className="container-page grid gap-10 py-10 md:grid-cols-12 md:gap-8 lg:py-12">
        <div className="md:col-span-6">
          <p className="text-sm font-bold text-text-strong">
            Mato Grosso Previdência (MTPrev)
          </p>
          <address className="mt-1 text-sm leading-relaxed not-italic">
            Av. Dr. Hélio Ribeiro, 487, Edifício Concorde, térreo
            <br />
            Residencial Paiaguás, Cuiabá-MT, CEP 78048-250
          </address>
        </div>
        <div className="text-sm md:col-span-6">
          <h2 className="font-bold text-text-strong">Atendimento</h2>
          <ul className="mt-3 space-y-2">
            <li>Telefone e WhatsApp: (65) 3363-5300</li>
            <li>
              Segunda a sexta: telefone e digital das 8h às 17h; presencial das
              8h às 16h
            </li>
          </ul>
        </div>
      </div>
      <div className="bg-primary text-primary-fg">
        <div className="container-page flex flex-col items-center gap-2 py-3 text-sm sm:flex-row sm:justify-between">
          <p>Mato Grosso Previdência · Governo de Mato Grosso</p>
          <a
            href="/painel"
            className="inline-flex items-center gap-1 text-primary-fg/85 underline-offset-2 hover:text-primary-fg hover:underline focus-visible:outline-primary-fg"
          >
            <Icone nome="cadeado" className="size-3.5" />
            Área restrita
            <span className="sr-only">(painel dos servidores)</span>
          </a>
        </div>
      </div>
    </footer>
  );
}

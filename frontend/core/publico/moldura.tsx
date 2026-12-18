import Image from 'next/image';
import Link from 'next/link';
import Script from 'next/script';
import { type ReactNode, ViewTransition } from 'react';

import { rawline } from '@/core/fontes/rawline';
import { CHAVE_TEMA } from '@/core/lib/preferencias';
import { MARCA_CLARA, MARCA_ESCURA } from '@/core/marca';
import { BarraProgresso } from '@/core/navegacao/barra-progresso';

import { Acessibilidade } from './acessibilidade';
import { TELEFONE } from './contato';
import { classeBotao } from './estilos';
import { Icone } from './icone';
import { LINK_AREA_DO_SEGURADO, LINKS_PRINCIPAIS } from './links';
import { BotaoDoPedido, MenuCompacto, NavegacaoPrincipal } from './navegacao';

/**
 * Roda no <head>, antes da 1ª pintura: aplica tema e tamanho de texto salvos, sem piscar.
 * Script clássico, sem import: vai como texto para a página.
 */
const SCRIPT_PREFERENCIAS = `try{var t=localStorage.getItem('${CHAVE_TEMA}');document.documentElement.classList.toggle('dark',t==='dark'||((!t||t==='system')&&matchMedia('(prefers-color-scheme: dark)').matches));var f=localStorage.getItem('fonte');if(f&&['-2','-1','1','2','3'].indexOf(f)>=0)document.documentElement.dataset.fonte=f}catch(e){}`;

/** As duas versões vão no HTML; a classe `.dark`, aplicada antes da pintura, escolhe qual aparece. */
function Marca({
  altura,
  preload = false,
}: {
  altura: string;
  preload?: boolean;
}) {
  return (
    <>
      <Image
        src={MARCA_CLARA}
        alt="MTPrev"
        preload={preload}
        className={`w-auto dark:hidden ${altura}`}
      />
      <Image
        src={MARCA_ESCURA}
        alt="MTPrev"
        className={`hidden w-auto dark:block ${altura}`}
      />
    </>
  );
}

const SITES_OFICIAIS = [
  {
    href: 'https://www.mt.gov.br/',
    rotulo: 'govmt',
    nome: 'Governo de Mato Grosso',
  },
  {
    href: 'https://www.mtprev.mt.gov.br/',
    rotulo: 'mtprev',
    nome: 'Site oficial do MTPrev',
  },
];

function BarraTopo() {
  return (
    // Impresso, a página leva só o conteúdo: topo, menu e rodapé ficam de fora.
    <header id="topo" className="print:hidden">
      {/* O site imita o atendimento do MTPrev: quem chegar por engano não pode confundi-lo com o oficial. */}
      <p className="bg-warning-bg py-1.5 text-center text-sm font-semibold text-warning">
        Protótipo acadêmico, sem vínculo com o MTPrev. Não informe dados reais.
      </p>
      <div className="bg-primary text-primary-fg [&_:is(a,button):focus-visible]:outline-primary-fg">
        <div className="container-page flex items-center justify-between gap-4 py-0.5 text-sm">
          <nav aria-label="Sites oficiais">
            <ul className="flex items-center gap-4">
              {SITES_OFICIAIS.map((s) => (
                <li key={s.href}>
                  <a
                    href={s.href}
                    target="_blank"
                    rel="noopener noreferrer"
                    // O nome começa pelo texto visível: quem usa comando de voz diz o que vê.
                    aria-label={`${s.rotulo}, ${s.nome} (abre em nova aba)`}
                    className="inline-flex items-center gap-1 font-semibold tracking-tight underline-offset-4 hover:underline"
                  >
                    {s.rotulo}
                    <Icone
                      nome="external-link"
                      className="size-3.5 opacity-80"
                    />
                  </a>
                </li>
              ))}
            </ul>
          </nav>
          <Acessibilidade />
        </div>
      </div>
      <div className="border-b-[3px] border-accent bg-surface">
        {/* Abaixo do desktop, os links ficam atrás do Menu, que abre numa linha própria. */}
        <div className="container-page flex flex-wrap items-center gap-x-3 gap-y-2 py-3 sm:gap-x-4 xl:gap-x-8">
          <Link
            href="/"
            className="mr-auto rounded-btn xl:mr-0"
            aria-label="MTPrev, página inicial"
          >
            <Marca altura="h-12 sm:h-14" preload />
          </Link>
          <div className="hidden xl:ml-auto xl:block">
            <NavegacaoPrincipal />
          </div>
          <span className="hidden sm:block">
            <Link
              href={LINK_AREA_DO_SEGURADO.href}
              className={classeBotao('ghost')}
            >
              {LINK_AREA_DO_SEGURADO.rotulo}
            </Link>
          </span>
          <BotaoDoPedido className={classeBotao()} />
          <div className="contents xl:hidden">
            <MenuCompacto />
          </div>
        </div>
      </div>
    </header>
  );
}

const TITULO_RODAPE =
  'text-sm font-bold tracking-wider text-text-strong uppercase';
const LINK_RODAPE = 'underline-offset-4 hover:text-link hover:underline';
const LINKS_DO_RODAPE = [
  ...LINKS_PRINCIPAIS,
  { href: '/solicitar', rotulo: 'Fazer um pedido' },
  LINK_AREA_DO_SEGURADO,
];
const LINK_BARRA =
  'inline-flex items-center gap-1 text-primary-fg/85 underline-offset-2 hover:text-primary-fg hover:underline focus-visible:outline-primary-fg';

function Rodape() {
  return (
    <footer className="border-t border-border bg-footer-bg text-footer-fg print:hidden">
      <div className="container-page grid gap-10 py-14 md:grid-cols-2 lg:grid-cols-12 lg:gap-8">
        <div className="lg:col-span-4">
          <Marca altura="h-12" />
          <p className="mt-5 max-w-xs text-sm leading-relaxed">
            Mato Grosso Previdência, gestora do regime próprio de previdência
            dos servidores do Estado.
          </p>
        </div>
        <nav aria-label="Rodapé" className="lg:col-span-2">
          <h2 className={TITULO_RODAPE}>Navegue</h2>
          <ul className="mt-4 space-y-2.5 text-sm">
            {LINKS_DO_RODAPE.map((l) => (
              <li key={l.href}>
                <Link href={l.href} className={LINK_RODAPE}>
                  {l.rotulo}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
        <div className="lg:col-span-3">
          <h2 className={TITULO_RODAPE}>Endereço</h2>
          <address className="mt-4 text-sm leading-relaxed not-italic">
            Av. Dr. Hélio Ribeiro, 487
            <br />
            Edifício Concorde, térreo
            <br />
            Residencial Paiaguás, Cuiabá-MT
            <br />
            CEP 78048-250
          </address>
        </div>
        <div className="lg:col-span-3">
          <h2 className={TITULO_RODAPE}>Atendimento</h2>
          <ul className="mt-4 space-y-2.5 text-sm leading-relaxed">
            <li className="flex items-start gap-2">
              <Icone nome="canal" className="mt-0.5 size-4 text-link" />
              <span>
                <strong className="font-semibold text-text-strong">
                  {TELEFONE}
                </strong>
                <br />
                Telefone e WhatsApp
              </span>
            </li>
            <li>Telefone e digital: segunda a sexta, das 8h às 17h</li>
            <li>Presencial: segunda a sexta, das 8h às 16h</li>
          </ul>
        </div>
      </div>
      <div className="bg-primary text-primary-fg">
        <div className="container-page flex flex-col items-center gap-2 py-4 text-sm sm:flex-row sm:justify-between">
          <p>Mato Grosso Previdência · Governo de Mato Grosso</p>
          <div className="flex flex-wrap items-center justify-center gap-x-6 gap-y-1">
            <Link href="/como-funciona" className={LINK_BARRA}>
              <Icone nome="etapas" className="size-3.5" />
              Como funciona
            </Link>
            <a href="/painel" className={LINK_BARRA}>
              <Icone nome="cadeado" className="size-3.5" />
              Área restrita
              <span className="sr-only">(painel dos servidores)</span>
            </a>
            <a href="#topo" className={LINK_BARRA}>
              Voltar ao topo
              <Icone nome="seta-cima" className="size-3.5" />
            </a>
          </div>
        </div>
      </div>
    </footer>
  );
}

/**
 * O documento inteiro do site: serve ao layout público e à 404 global, que não passa por layout.
 * `flutuante` fica fora da transição de página (o chat do site), por cima de todas.
 */
export function DocumentoPublico({
  children,
  flutuante,
}: {
  children: ReactNode;
  flutuante?: ReactNode;
}) {
  return (
    <html lang="pt-BR" className={rawline.variable} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: SCRIPT_PREFERENCIAS }} />
      </head>
      <body className="flex min-h-screen flex-col font-sans antialiased">
        <BarraProgresso />
        <a className="skip-link" href="#conteudo">
          Pular para o conteúdo
        </a>
        <BarraTopo />
        <main id="conteudo" tabIndex={-1} className="flex-1">
          <ViewTransition>{children}</ViewTransition>
        </main>
        <Rodape />
        {flutuante}
        <Script
          src="https://vlibras.gov.br/app/vlibras-plugin.js"
          strategy="lazyOnload"
        />
      </body>
    </html>
  );
}

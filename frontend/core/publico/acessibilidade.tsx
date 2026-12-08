'use client';

import { useEffect, useRef, useState, useSyncExternalStore } from 'react';

import { CHAVE_TEMA } from '@/core/lib/preferencias';

import { Icone } from './icone';

const NIVEIS = ['-2', '-1', '0', '1', '2', '3'] as const;
type Tema = 'light' | 'dark';

const OPCAO =
  'flex min-h-9 flex-1 items-center justify-center gap-1.5 rounded-btn border border-control-border px-2 py-1 text-sm font-semibold text-text-strong hover:bg-surface-muted aria-pressed:border-primary aria-pressed:bg-primary aria-pressed:text-primary-fg';

function lerNivel(): number {
  const nivel = document.documentElement.dataset.fonte ?? '0';
  return Math.max(0, NIVEIS.indexOf(nivel as (typeof NIVEIS)[number]));
}

// O tema mora na classe do <html> (o script do <head> a aplica antes da hidratação).
function observarTema(aviso: () => void) {
  const observador = new MutationObserver(aviso);
  observador.observe(document.documentElement, { attributeFilter: ['class'] });
  return () => observador.disconnect();
}

const lerTema = (): Tema =>
  document.documentElement.classList.contains('dark') ? 'dark' : 'light';

function gravar(chave: string, valor: string | null) {
  try {
    if (valor === null) localStorage.removeItem(chave);
    else localStorage.setItem(chave, valor);
  } catch {
    // Sem localStorage a preferência vale só nesta página.
  }
}

/** Tamanho do texto e tema num botão só (divulgação, não `role="menu"`): fecha no Esc e no clique fora. */
export function Acessibilidade() {
  const [aberto, setAberto] = useState(false);
  const caixa = useRef<HTMLDivElement>(null);
  const botao = useRef<HTMLButtonElement>(null);

  const tema = useSyncExternalStore(observarTema, lerTema, () => null);

  useEffect(() => {
    if (!aberto) return;
    const fora = (e: PointerEvent) => {
      if (!caixa.current?.contains(e.target as Node)) setAberto(false);
    };
    const esc = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setAberto(false);
        botao.current?.focus();
      }
    };
    document.addEventListener('pointerdown', fora);
    document.addEventListener('keydown', esc);
    return () => {
      document.removeEventListener('pointerdown', fora);
      document.removeEventListener('keydown', esc);
    };
  }, [aberto]);

  const mudarFonte = (passo: -1 | 0 | 1) => {
    const indice =
      passo === 0
        ? 2
        : Math.min(NIVEIS.length - 1, Math.max(0, lerNivel() + passo));
    const nivel = NIVEIS[indice];
    if (nivel === '0') delete document.documentElement.dataset.fonte;
    else document.documentElement.dataset.fonte = nivel;
    gravar('fonte', nivel === '0' ? null : nivel);
  };

  const escolherTema = (alvo: Tema) => {
    document.documentElement.classList.toggle('dark', alvo === 'dark');
    gravar(CHAVE_TEMA, alvo);
  };

  return (
    <div ref={caixa} className="relative">
      <button
        ref={botao}
        type="button"
        aria-expanded={aberto}
        aria-controls="acess-painel"
        aria-label="Acessibilidade: tamanho do texto e tema"
        onClick={() => setAberto((a) => !a)}
        className="flex items-center gap-1.5 rounded-btn px-2 py-1.5 font-semibold hover:bg-primary-hover aria-expanded:bg-primary-hover"
      >
        <Icone nome="acessibilidade" className="size-5" />
        <span className="hidden sm:inline">Acessibilidade</span>
      </button>
      <div
        id="acess-painel"
        hidden={!aberto}
        role="group"
        aria-labelledby="acess-titulo"
        className="absolute top-full right-0 z-50 mt-2 w-[min(17rem,calc(100vw-2rem))] rounded-card border border-border bg-surface p-4 text-text-strong shadow-card-hover"
      >
        <p
          id="acess-titulo"
          className="text-xs font-bold tracking-wide text-text-muted uppercase"
        >
          Acessibilidade
        </p>
        <div
          role="group"
          aria-labelledby="acess-fonte"
          className="mt-3 border-t border-border pt-3"
        >
          <p id="acess-fonte" className="text-sm font-semibold">
            Tamanho do texto
          </p>
          <div className="mt-2 flex gap-1.5">
            <button
              type="button"
              className={OPCAO}
              aria-label="Diminuir o tamanho do texto"
              onClick={() => mudarFonte(-1)}
            >
              A−
            </button>
            <button
              type="button"
              className={OPCAO}
              aria-label="Restaurar o tamanho padrão do texto"
              onClick={() => mudarFonte(0)}
            >
              A
            </button>
            <button
              type="button"
              className={OPCAO}
              aria-label="Aumentar o tamanho do texto"
              onClick={() => mudarFonte(1)}
            >
              A+
            </button>
          </div>
        </div>
        <div
          role="group"
          aria-labelledby="acess-tema"
          className="mt-3 border-t border-border pt-3"
        >
          <p id="acess-tema" className="text-sm font-semibold">
            Tema
          </p>
          <div className="mt-2 flex gap-1.5">
            <button
              type="button"
              className={OPCAO}
              aria-pressed={tema === 'light'}
              onClick={() => escolherTema('light')}
            >
              <Icone nome="sol" /> Claro
            </button>
            <button
              type="button"
              className={OPCAO}
              aria-pressed={tema === 'dark'}
              onClick={() => escolherTema('dark')}
            >
              <Icone nome="lua" /> Escuro
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

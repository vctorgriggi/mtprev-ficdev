'use client';

import { MotionConfig } from 'motion/react';
import { useEffect, useState } from 'react';

import { Casos } from './casos';
import { VARIAVEIS_DOS_PAPEIS } from './comum';
import { Percurso } from './percurso';
import { Tecnologias } from './tecnologias';

const VISTAS = {
  tecnologias: {
    rotulo: 'As peças',
    titulo: 'Por onde passa cada pedido',
    texto: 'Escolha um caminho e veja quem age em cada passo.',
  },
  percurso: {
    rotulo: 'O caminho do pedido',
    titulo: 'A inteligência artificial propõe, uma pessoa decide',
    texto: 'As situações de um pedido, do envio à resposta.',
  },
  casos: {
    rotulo: 'Casos da feira',
    titulo: 'Os pedidos usados na demonstração',
    texto: 'O que cada caso traz de documento e o que ele mostra.',
  },
} as const;
type Vista = keyof typeof VISTAS;
const ehVista = (v: string): v is Vista => v in VISTAS;

/** A vista fica no hash do endereço, para abrir direto numa delas. */
export function ComoFunciona() {
  const [vista, setVista] = useState<Vista>('tecnologias');
  useEffect(() => {
    const ler = () => {
      const h = location.hash.slice(1);
      if (ehVista(h)) setVista(h);
    };
    ler();
    addEventListener('hashchange', ler);
    return () => removeEventListener('hashchange', ler);
  }, []);
  const escolher = (v: Vista) => {
    setVista(v);
    history.replaceState(null, '', `#${v}`);
  };
  const v = VISTAS[vista];

  return (
    <MotionConfig reducedMotion="user">
      <div className={VARIAVEIS_DOS_PAPEIS}>
        <div
          role="tablist"
          aria-label="Partes da página"
          className="flex gap-1 overflow-x-auto border-b border-border"
        >
          {(Object.keys(VISTAS) as Vista[]).map((k) => (
            <button
              key={k}
              type="button"
              role="tab"
              aria-selected={k === vista}
              onClick={() => escolher(k)}
              className="-mb-px shrink-0 border-b-2 border-transparent px-4 py-3 font-semibold text-text-muted hover:text-text-strong aria-selected:border-primary aria-selected:text-text-strong"
            >
              {VISTAS[k].rotulo}
            </button>
          ))}
        </div>
        <div key={vista} role="tabpanel" className="rise-in pt-8">
          <h2 className="text-xl font-bold tracking-tight text-balance text-text-strong sm:text-2xl">
            {v.titulo}
          </h2>
          <p className="mt-2 text-text">{v.texto}</p>
          <div className="mt-6">
            {vista === 'tecnologias' && <Tecnologias />}
            {vista === 'percurso' && <Percurso />}
            {vista === 'casos' && <Casos />}
          </div>
        </div>
      </div>
    </MotionConfig>
  );
}

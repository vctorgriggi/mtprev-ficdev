'use client';

import Box from '@mui/material/Box';
import Fade from '@mui/material/Fade';
import MenuItem from '@mui/material/MenuItem';
import TextField from '@mui/material/TextField';
import { useEffect, useState } from 'react';

import { CabecalhoPagina } from '@/core/painel/textos';

import { Casos } from './casos';
import { Percurso } from './percurso';
import { Tecnologias } from './tecnologias';

const VISTAS = {
  tecnologias: {
    rotulo: 'Tecnologias e fluxos',
    descricao: 'Uma requisição atravessa cinco camadas, e a IA fica na ponta.',
  },
  percurso: {
    rotulo: 'Percurso do pedido',
    descricao:
      'O agente propõe, o código transiciona e só um analista libera a resposta.',
  },
  casos: {
    rotulo: 'Casos da feira',
    descricao:
      'O que cada caso do guia traz de documento, contra o checklist do catálogo.',
  },
} as const;
type Vista = keyof typeof VISTAS;
const ehVista = (v: string): v is Vista => v in VISTAS;

/** A vista fica no hash do endereço, para abrir direto numa delas na apresentação. */
export function PorDentro() {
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

  return (
    <>
      <CabecalhoPagina
        titulo="Por dentro"
        descricao={VISTAS[vista].descricao}
        acao={
          <TextField
            select
            size="small"
            label="Ver"
            value={vista}
            onChange={(e) =>
              ehVista(e.target.value) && escolher(e.target.value)
            }
            sx={{ minWidth: 240 }}
          >
            {(Object.keys(VISTAS) as Vista[]).map((v) => (
              <MenuItem key={v} value={v}>
                {VISTAS[v].rotulo}
              </MenuItem>
            ))}
          </TextField>
        }
      />
      <Fade in key={vista} timeout={400}>
        <Box sx={{ mt: 3 }}>
          {vista === 'tecnologias' && <Tecnologias />}
          {vista === 'percurso' && <Percurso />}
          {vista === 'casos' && <Casos />}
        </Box>
      </Fade>
    </>
  );
}

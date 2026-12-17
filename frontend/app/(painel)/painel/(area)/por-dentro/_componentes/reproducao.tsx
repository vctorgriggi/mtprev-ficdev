'use client';

import PauseRoundedIcon from '@mui/icons-material/PauseRounded';
import PlayArrowRoundedIcon from '@mui/icons-material/PlayArrowRounded';
import SkipNextRoundedIcon from '@mui/icons-material/SkipNextRounded';
import SkipPreviousRoundedIcon from '@mui/icons-material/SkipPreviousRounded';
import Box from '@mui/material/Box';
import ButtonBase from '@mui/material/ButtonBase';
import IconButton from '@mui/material/IconButton';
import LinearProgress from '@mui/material/LinearProgress';
import { keyframes } from '@mui/material/styles';
import Tooltip from '@mui/material/Tooltip';
import Typography from '@mui/material/Typography';
import useMediaQuery from '@mui/material/useMediaQuery';
import { type ReactNode, useEffect, useRef, useState } from 'react';

const v = (nome: string) => `var(--mtprev-palette-${nome})`;

/** Cores do tema em CSS, para atributo de SVG. O acento é o verde do site público. */
export const COR = {
  texto: v('text-primary'),
  suave: v('text-secondary'),
  linha: v('divider'),
  papel: v('background-paper'),
  fundo: v('background-default'),
  primaria: v('primary-main'),
  acento: '#38b898',
} as const;

export const pulsar = keyframes`
  0% { opacity: .9; transform: scale(1); }
  100% { opacity: 0; transform: scale(1.12); }
`;

export const desenhar = keyframes`
  from { stroke-dashoffset: 1; }
  to { stroke-dashoffset: 0; }
`;

export const surgir = keyframes`
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: none; }
`;

export function useMovimentoReduzido() {
  return useMediaQuery('(prefers-reduced-motion: reduce)');
}

type Escolha = 'auto' | 'tocando' | 'pausado';

/** Passo a passo que avança sozinho e recomeça no fim. Com movimento reduzido, começa parado. */
export function useReproducao(
  total: number,
  intervaloMs: number,
  chave: string,
) {
  const reduzido = useMovimentoReduzido();
  const [passo, setPasso] = useState(0);
  const [escolha, setEscolha] = useState<Escolha>('auto');
  const [chaveVista, setChaveVista] = useState(chave);
  if (chave !== chaveVista) {
    setChaveVista(chave);
    setPasso(0);
  }
  const tocando = escolha === 'auto' ? !reduzido : escolha === 'tocando';

  useEffect(() => {
    if (!tocando) return;
    const ultimo = passo >= total - 1;
    const id = setTimeout(
      () => setPasso(ultimo ? 0 : passo + 1),
      ultimo ? intervaloMs * 2 : intervaloMs,
    );
    return () => clearTimeout(id);
  }, [tocando, passo, total, intervaloMs]);

  return {
    passo,
    tocando,
    ir: (p: number) => {
      setEscolha('pausado');
      setPasso(Math.max(0, Math.min(total - 1, p)));
    },
    alternar: () => setEscolha(tocando ? 'pausado' : 'tocando'),
    pausar: () => setEscolha('pausado'),
  };
}

/** Um ponto que corre pelo caminho do SVG, do começo, toda vez que monta. */
export function Corredor({
  d,
  repetir,
  duracao = 1.1,
}: {
  d: string;
  repetir?: boolean;
  duracao?: number;
}) {
  const ref = useRef<SVGAnimateMotionElement>(null);
  useEffect(() => {
    ref.current?.beginElement();
  }, []);
  return (
    <circle r={6} style={{ fill: COR.acento }}>
      <animateMotion
        ref={ref}
        path={d}
        dur={`${duracao}s`}
        begin="indefinite"
        fill="freeze"
        repeatCount={repetir ? 'indefinite' : undefined}
      />
    </circle>
  );
}

export function Controles({
  passo,
  total,
  tocando,
  ir,
  alternar,
}: {
  passo: number;
  total: number;
  tocando: boolean;
  ir: (p: number) => void;
  alternar: () => void;
}) {
  return (
    <Box sx={{ mt: 2 }}>
      <LinearProgress
        variant="determinate"
        value={((passo + 1) / total) * 100}
        aria-label="Progresso do passo a passo"
        sx={{ height: 6, borderRadius: 3, mb: 1 }}
      />
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
        <Tooltip title="Anterior">
          <span>
            <IconButton
              aria-label="Passo anterior"
              onClick={() => ir(passo - 1)}
              disabled={passo === 0}
            >
              <SkipPreviousRoundedIcon />
            </IconButton>
          </span>
        </Tooltip>
        <Tooltip title={tocando ? 'Pausar' : 'Reproduzir'}>
          <IconButton
            aria-label={tocando ? 'Pausar' : 'Reproduzir'}
            onClick={alternar}
            color="primary"
          >
            {tocando ? <PauseRoundedIcon /> : <PlayArrowRoundedIcon />}
          </IconButton>
        </Tooltip>
        <Tooltip title="Próximo">
          <span>
            <IconButton
              aria-label="Próximo passo"
              onClick={() => ir(passo + 1)}
              disabled={passo === total - 1}
            >
              <SkipNextRoundedIcon />
            </IconButton>
          </span>
        </Tooltip>
        <Typography variant="body2" color="textSecondary" sx={{ ml: 'auto' }}>
          Passo {passo + 1} de {total}
        </Typography>
      </Box>
    </Box>
  );
}

/** A lista numerada de passos; o atual fica marcado e qualquer um se escolhe com clique. */
export function ListaDePassos({
  passos,
  atual,
  ir,
}: {
  passos: readonly { quem: string; texto: ReactNode }[];
  atual: number;
  ir: (p: number) => void;
}) {
  return (
    <Box
      component="ol"
      sx={{ listStyle: 'none', m: 0, p: 0, display: 'grid', gap: 0.5 }}
    >
      {passos.map((p, i) => {
        const on = i === atual;
        return (
          <li key={i}>
            <ButtonBase
              onClick={() => ir(i)}
              aria-current={on ? 'step' : undefined}
              sx={{
                width: '100%',
                textAlign: 'left',
                justifyContent: 'flex-start',
                alignItems: 'flex-start',
                gap: 1.5,
                p: 1,
                borderRadius: 1,
                bgcolor: on ? 'action.selected' : 'transparent',
                opacity: i > atual ? 0.6 : 1,
                transition: 'background-color .3s, opacity .3s',
              }}
            >
              <Box
                aria-hidden
                sx={{
                  flexShrink: 0,
                  width: 26,
                  height: 26,
                  borderRadius: '50%',
                  display: 'grid',
                  placeItems: 'center',
                  fontSize: 13,
                  fontWeight: 700,
                  bgcolor: on ? COR.acento : 'action.hover',
                  color: on ? '#06231c' : 'text.primary',
                  transition: 'background-color .3s',
                }}
              >
                {i + 1}
              </Box>
              <Box sx={{ minWidth: 0 }}>
                <Typography
                  variant="caption"
                  color="textSecondary"
                  sx={{ fontWeight: 600, display: 'block' }}
                >
                  {p.quem}
                </Typography>
                <Typography variant="body2">{p.texto}</Typography>
              </Box>
            </ButtonBase>
          </li>
        );
      })}
    </Box>
  );
}

/** O passo atual em letra grande sobre o diagrama, para quem assiste de longe. */
export function PassoEmDestaque({
  chave,
  numero,
  quem,
  texto,
}: {
  chave: string;
  numero: number;
  quem: string;
  texto: string;
}) {
  return (
    <Box
      key={chave}
      aria-live="polite"
      sx={{
        display: 'flex',
        gap: 1.5,
        alignItems: 'flex-start',
        mb: 1.5,
        minHeight: 64,
        animation: `${surgir} .4s ease-out both`,
      }}
    >
      <Box
        aria-hidden
        sx={{
          flexShrink: 0,
          width: 34,
          height: 34,
          borderRadius: '50%',
          display: 'grid',
          placeItems: 'center',
          fontWeight: 700,
          bgcolor: COR.acento,
          color: '#06231c',
        }}
      >
        {numero}
      </Box>
      <Box sx={{ minWidth: 0 }}>
        <Typography
          variant="body2"
          color="textSecondary"
          sx={{ fontWeight: 600 }}
        >
          {quem}
        </Typography>
        <Typography sx={{ fontSize: '1.05rem' }}>{texto}</Typography>
      </Box>
    </Box>
  );
}

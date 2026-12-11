import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import type { ReactNode } from 'react';

import { COLUNAS } from './grade';
import { POR_PAGINA } from './paginacao';
import { VISUALMENTE_OCULTO } from './tema';

/*
 * Os esqueletos têm a forma da tela pronta, com as medidas dela: a página não pula quando o
 * dado chega. Desenhar um bloco genérico mentiria para cada tela de um jeito diferente.
 */

/** As medidas da grade do MUI X: cabeçalho e rodapé. A linha vem de `grade.ts`. */
const ALTURA_CABECALHO = 56;
const ALTURA_LINHA = 60;
const ALTURA_RODAPE = 52;

type TipoColuna = Exclude<keyof typeof COLUNAS, 'acoes'> | 'acoes';

export interface ColunaCarregando {
  titulo: string;
  tipo: TipoColuna;
  /** Quando a tela troca a largura do tipo. */
  largura?: number;
}

const largura = ({ tipo, largura: fixa }: ColunaCarregando) => ({
  ...(tipo === 'acoes' ? COLUNAS.acoes(1) : COLUNAS[tipo]),
  ...(fixa && { width: fixa }),
});

function Celula({ tipo, primeira }: { tipo: TipoColuna; primeira: boolean }) {
  if (primeira)
    // A célula empilhada: o dado e a linha de apoio.
    return (
      <Box sx={{ width: '100%' }}>
        <Skeleton variant="text" width="60%" />
        <Skeleton variant="text" width="35%" />
      </Box>
    );
  if (tipo === 'acoes')
    return <Skeleton variant="circular" width={24} height={24} />;
  if (tipo === 'situacao')
    return <Skeleton variant="rounded" width={150} height={24} />;
  return <Skeleton variant="text" width="70%" />;
}

/**
 * A tabela de uma lista enquanto carrega: o cabeçalho de verdade, na cor de marca, e linhas na
 * altura da grade. No celular, a lista em blocos, como a `TabelaLista`.
 */
export function EsqueletoTabela({
  colunas,
  linhas = POR_PAGINA[0],
  situacao = false,
}: {
  colunas: readonly ColunaCarregando[];
  linhas?: number;
  /** No celular, a linha mostra o chip da situação. */
  situacao?: boolean;
}) {
  return (
    <>
      <Paper
        variant="outlined"
        aria-hidden
        sx={{ display: { xs: 'none', md: 'block' }, overflow: 'hidden' }}
      >
        <Stack
          direction="row"
          sx={{ height: ALTURA_CABECALHO, bgcolor: 'marca.main' }}
        >
          {colunas.map((c) => (
            <Box
              key={c.titulo}
              sx={{
                ...largura(c),
                px: 1.25,
                display: 'flex',
                alignItems: 'center',
                justifyContent: c.tipo === 'acoes' ? 'center' : 'flex-start',
              }}
            >
              <Typography
                variant="body2"
                noWrap
                sx={{ color: 'marca.contrastText', fontWeight: 600 }}
              >
                {c.titulo}
              </Typography>
            </Box>
          ))}
        </Stack>
        {Array.from({ length: linhas }, (_, i) => (
          <Stack
            key={i}
            direction="row"
            sx={{
              height: ALTURA_LINHA,
              borderTop: i === 0 ? 0 : 1,
              borderColor: 'divider',
            }}
          >
            {colunas.map((c, j) => (
              <Box
                key={c.titulo}
                sx={{
                  ...largura(c),
                  px: 1.25,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: c.tipo === 'acoes' ? 'center' : 'flex-start',
                }}
              >
                <Celula tipo={c.tipo} primeira={j === 0} />
              </Box>
            ))}
          </Stack>
        ))}
        <Stack
          direction="row"
          sx={{
            height: ALTURA_RODAPE,
            px: 2,
            borderTop: 1,
            borderColor: 'divider',
            alignItems: 'center',
            justifyContent: 'flex-end',
            gap: 3,
          }}
        >
          <Skeleton variant="text" width={180} />
          <Skeleton variant="text" width={90} />
        </Stack>
      </Paper>
      <Paper
        variant="outlined"
        aria-hidden
        sx={{ display: { xs: 'block', md: 'none' }, overflow: 'hidden' }}
      >
        {Array.from({ length: Math.min(linhas, 6) }, (_, i) => (
          <Box
            key={i}
            sx={{
              px: 2,
              py: 1.5,
              borderTop: i === 0 ? 0 : 1,
              borderColor: 'divider',
            }}
          >
            <Skeleton variant="text" width="45%" />
            <Skeleton variant="text" width="75%" />
            {situacao && (
              <Skeleton
                variant="rounded"
                width={150}
                height={24}
                sx={{ mt: 0.75 }}
              />
            )}
          </Box>
        ))}
      </Paper>
    </>
  );
}

/** As abas de uma fila: a linha de baixo e o lugar de cada rótulo. */
export function EsqueletoAbas({ abas }: { abas: number }) {
  return (
    <Stack
      direction="row"
      aria-hidden
      sx={{
        height: 49,
        borderBottom: 1,
        borderColor: 'divider',
        alignItems: 'center',
        gap: 4,
        px: 2,
      }}
    >
      {Array.from({ length: abas }, (_, i) => (
        <Skeleton key={i} variant="text" width={i === 0 ? 96 : 80} />
      ))}
    </Stack>
  );
}

/** Os blocos são só desenho: o leitor de tela ouve "Carregando…" uma vez. */
export function Carregando({
  children,
  espaco = 3,
}: {
  children: ReactNode;
  espaco?: number;
}) {
  return (
    <Stack spacing={espaco}>
      <Box component="span" role="status" sx={VISUALMENTE_OCULTO}>
        Carregando…
      </Box>
      {children}
    </Stack>
  );
}

/** O topo do primeiro cartão da ficha: o nome com o chip ao lado e o lugar das ações. */
export function CabecalhoFichaCarregando({ acoes = 0 }: { acoes?: number }) {
  return (
    <Box sx={{ mb: 3 }}>
      <Skeleton variant="text" width={200} sx={{ mb: 1 }} />
      <Stack
        direction="row"
        sx={{
          flexWrap: 'wrap',
          justifyContent: 'space-between',
          columnGap: 3,
          rowGap: 2,
        }}
      >
        <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
          <Skeleton variant="text" width={260} sx={{ fontSize: '1.375rem' }} />
          <Skeleton variant="rounded" width={150} height={24} />
        </Stack>
        {acoes > 0 && (
          <Stack direction="row" spacing={1.5}>
            {Array.from({ length: acoes }, (_, i) => (
              <Skeleton key={i} variant="rounded" width={120} height={36} />
            ))}
          </Stack>
        )}
      </Stack>
    </Box>
  );
}

/**
 * Uma seção de cartão: o título, os campos rotulados em duas colunas e um texto corrido. O que a
 * seção não tem, fica de fora.
 */
export function SecaoCarregando({
  campos = 0,
  linhas = 0,
  itens = 0,
}: {
  campos?: number;
  linhas?: number;
  /** Itens de lista com duas linhas, como o histórico. */
  itens?: number;
}) {
  return (
    <Box>
      <Skeleton variant="text" width={140} sx={{ fontSize: '1rem', mb: 1.5 }} />
      {campos > 0 && (
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, minmax(0, 1fr))' },
            gap: 2,
            mb: linhas > 0 ? 2 : 0,
          }}
        >
          {Array.from({ length: campos }, (_, i) => (
            <Box key={i}>
              <Skeleton variant="text" width="40%" />
              <Skeleton variant="text" width={i % 2 ? '55%' : '80%'} />
            </Box>
          ))}
        </Box>
      )}
      {Array.from({ length: linhas }, (_, i) => (
        <Skeleton
          key={i}
          variant="text"
          width={i === linhas - 1 ? '60%' : '100%'}
        />
      ))}
      {itens > 0 && (
        <Stack spacing={2}>
          {Array.from({ length: itens }, (_, i) => (
            <Box key={i}>
              <Skeleton variant="text" width="85%" />
              <Skeleton variant="text" width="55%" />
            </Box>
          ))}
        </Stack>
      )}
    </Box>
  );
}

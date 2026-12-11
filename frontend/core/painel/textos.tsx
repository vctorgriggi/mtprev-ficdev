import ErrorOutlineIcon from '@mui/icons-material/ErrorOutlineRounded';
import Box from '@mui/material/Box';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import type { ReactNode } from 'react';

import { ouTraco } from '@/core/lib/formatos';
import type { Falha } from '@/core/lib/resultado';

import { ESCALA_TITULOS } from './tema';
import { TentarDeNovo } from './tentar-de-novo';

/** O título da PÁGINA, o único h1; a barra do topo só leva a marca. */
export function CabecalhoPagina({
  titulo,
  descricao,
  acao,
}: {
  titulo: string;
  descricao?: ReactNode;
  acao?: ReactNode;
}) {
  return (
    <Stack
      direction={{ xs: 'column', sm: 'row' }}
      spacing={2}
      sx={{ alignItems: { sm: 'flex-start' }, justifyContent: 'space-between' }}
    >
      <Box sx={{ minWidth: 0 }}>
        <Typography component="h1" sx={ESCALA_TITULOS.pagina}>
          {titulo}
        </Typography>
        {descricao && (
          <Typography variant="body2" color="textSecondary" sx={{ mt: 0.5 }}>
            {descricao}
          </Typography>
        )}
      </Box>
      {acao && <Box sx={{ flexShrink: 0 }}>{acao}</Box>}
    </Stack>
  );
}

export function TituloSecao({
  children,
  nivel = 'h2',
}: {
  children: string;
  /** h3 quando a seção vive dentro de um cartão que já tem título. */
  nivel?: 'h2' | 'h3';
}) {
  return (
    <Typography component={nivel} sx={{ ...ESCALA_TITULOS.secao, mb: 2 }}>
      {children}
    </Typography>
  );
}

/** Rótulo menor e apagado, valor no texto de leitura; vazio vira traço aqui. */
export function ValorRotulado({
  rotulo,
  valor,
}: {
  rotulo: string;
  valor: ReactNode;
}) {
  const exibido =
    valor == null || typeof valor === 'string' ? ouTraco(valor) : valor;
  return (
    <Stack spacing={0.25} sx={{ minWidth: 0 }}>
      <Typography variant="body2" color="textSecondary">
        {rotulo}
      </Typography>
      <Typography
        component="div"
        color="textPrimary"
        sx={{ overflowWrap: 'anywhere', whiteSpace: 'pre-line' }}
      >
        {exibido}
      </Typography>
    </Stack>
  );
}

export function ValoresRotulados({ children }: { children: ReactNode }) {
  return (
    <Box
      sx={{
        display: 'grid',
        gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, minmax(0, 1fr))' },
        gap: 2,
      }}
    >
      {children}
    </Box>
  );
}

/** Falhas que passam sozinhas: vale oferecer "Tentar novamente". */
const PASSAGEIRAS: ReadonlySet<Falha['tipo']> = new Set([
  'indisponivel',
  'muitas_tentativas',
  'conflito',
]);

export function EstadoErro({
  titulo = 'Não foi possível carregar os dados',
  falha,
  mensagem = falha?.mensagem,
  acao = falha && PASSAGEIRAS.has(falha.tipo) ? <TentarDeNovo /> : null,
}: {
  titulo?: string;
  /** A falha da leitura: dá a frase e diz se vale tentar de novo. */
  falha?: Falha;
  mensagem?: string;
  acao?: ReactNode;
}) {
  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: 1,
        py: 6,
        textAlign: 'center',
      }}
    >
      <ErrorOutlineIcon color="error" sx={{ fontSize: 40 }} />
      <Typography component="h2" variant="h6">
        {titulo}
      </Typography>
      {mensagem && (
        <Typography variant="body2" color="textSecondary">
          {mensagem}
        </Typography>
      )}
      {acao}
    </Box>
  );
}

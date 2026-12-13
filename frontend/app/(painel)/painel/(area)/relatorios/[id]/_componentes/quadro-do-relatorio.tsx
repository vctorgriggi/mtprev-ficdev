import Box from '@mui/material/Box';
import Table from '@mui/material/Table';
import TableBody from '@mui/material/TableBody';
import TableCell from '@mui/material/TableCell';
import TableContainer from '@mui/material/TableContainer';
import TableHead from '@mui/material/TableHead';
import TableRow from '@mui/material/TableRow';
import Typography from '@mui/material/Typography';
import type { ReactNode } from 'react';

import { celula } from '@/features/relatorios/apresentacao';
import type { Quadro } from '@/features/relatorios/tipos';

import { GraficoDoQuadro } from './grafico-do-quadro';

// Tabela até este tamanho fica aberta; maior (24 meses × 3 canais) recolhe sob o gráfico.
const LINHAS_ABERTAS = 12;

function TabelaRecolhivel({
  linhas,
  children,
}: {
  linhas: number;
  children: ReactNode;
}) {
  if (linhas <= LINHAS_ABERTAS) return children;
  return (
    <Box component="details" sx={{ mt: 1, typography: 'body2' }}>
      <Box
        component="summary"
        sx={{ cursor: 'pointer', color: 'text.primary' }}
      >
        {`Ver a tabela (${linhas} linhas)`}
      </Box>
      {children}
    </Box>
  );
}

/** Um quadro como o modelo o recebeu: gráfico, tabela e como cada taxa se calcula (RF09). */
export function QuadroDoRelatorio({ quadro }: { quadro: Quadro }) {
  const numerico = (tipo: string) => tipo === 'inteiro' || tipo === 'taxa';
  return (
    <Box component="section" aria-labelledby={`quadro-${quadro.nome}`}>
      <Typography
        id={`quadro-${quadro.nome}`}
        component="h3"
        variant="subtitle1"
        sx={{ fontWeight: 600 }}
      >
        {quadro.titulo}
      </Typography>
      <Typography variant="body2" color="textSecondary" sx={{ mb: 1.5 }}>
        {quadro.descricao}
      </Typography>
      {quadro.linhas.length === 0 ? (
        <Typography variant="body2" color="textSecondary">
          Sem dados neste recorte.
        </Typography>
      ) : (
        <>
          <GraficoDoQuadro quadro={quadro} />
          <TabelaRecolhivel linhas={quadro.linhas.length}>
            <TableContainer sx={{ mt: 1 }}>
              <Table size="small" aria-label={quadro.titulo}>
                <TableHead>
                  <TableRow>
                    {quadro.colunas.map((c) => (
                      <TableCell
                        key={c.nome}
                        align={numerico(c.tipo) ? 'right' : 'left'}
                        sx={{ whiteSpace: 'nowrap' }}
                      >
                        {c.titulo}
                      </TableCell>
                    ))}
                  </TableRow>
                </TableHead>
                <TableBody>
                  {quadro.linhas.map((linha, i) => (
                    <TableRow key={i}>
                      {quadro.colunas.map((c) => (
                        <TableCell
                          key={c.nome}
                          align={numerico(c.tipo) ? 'right' : 'left'}
                          sx={{ fontVariantNumeric: 'tabular-nums' }}
                        >
                          {celula(linha[c.nome] ?? null, c.tipo)}
                        </TableCell>
                      ))}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </TabelaRecolhivel>
        </>
      )}
      <Box
        component="details"
        sx={{ mt: 1.5, typography: 'body2', color: 'text.secondary' }}
      >
        <Box
          component="summary"
          sx={{ cursor: 'pointer', color: 'text.primary' }}
        >
          Como se calcula
        </Box>
        <Typography variant="body2" sx={{ mt: 1 }}>
          <strong>Denominador.</strong> {quadro.denominador}
        </Typography>
        <Typography variant="body2" sx={{ mt: 0.5 }}>
          <strong>Duplicados e ausentes.</strong> {quadro.tratamento}
        </Typography>
      </Box>
    </Box>
  );
}

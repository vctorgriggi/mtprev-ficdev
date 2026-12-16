'use client';

import CheckRoundedIcon from '@mui/icons-material/CheckRounded';
import HelpOutlineRoundedIcon from '@mui/icons-material/HelpOutlineRounded';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import DialogTitle from '@mui/material/DialogTitle';
import Table from '@mui/material/Table';
import TableBody from '@mui/material/TableBody';
import TableCell from '@mui/material/TableCell';
import TableHead from '@mui/material/TableHead';
import TableRow from '@mui/material/TableRow';
import Typography from '@mui/material/Typography';
import { Fragment, useId, useState } from 'react';

import { VISUALMENTE_OCULTO } from '@/core/painel/tema';
import { DESCRICAO_PERFIL, ROTULO_PERFIL } from '@/features/autenticacao/tipos';

import { CAPACIDADES, PERFIS_COM_TELA, PERFIS_SEM_TELA } from './capacidades';

/** O ✓ ou o traço, com o que o leitor de tela ouve. */
function Marca({ pode }: { pode: boolean }) {
  return pode ? (
    <>
      <CheckRoundedIcon
        fontSize="small"
        color="primary"
        aria-hidden
        sx={{ verticalAlign: 'middle' }}
      />
      <Box component="span" sx={VISUALMENTE_OCULTO}>
        Pode
      </Box>
    </>
  ) : (
    <>
      <Box component="span" aria-hidden sx={{ color: 'text.secondary' }}>
        —
      </Box>
      <Box component="span" sx={VISUALMENTE_OCULTO}>
        Não pode
      </Box>
    </>
  );
}

const ROTULO_DA_TABELA = 'O que cada perfil pode fazer';

function Tabela() {
  return (
    <Box
      sx={{
        display: { xs: 'none', md: 'block' },
        border: 1,
        borderColor: 'divider',
        borderRadius: 1,
        overflow: 'hidden',
      }}
    >
      <Table
        size="small"
        aria-label={ROTULO_DA_TABELA}
        sx={{
          tableLayout: 'fixed',
          '& thead th': {
            bgcolor: 'marca.main',
            color: 'marca.contrastText',
            verticalAlign: 'bottom',
            borderBottom: 0,
          },
          '& th, & td': { px: 1.5, py: 1.25 },
          '& tbody tr:last-of-type > *': { borderBottom: 0 },
        }}
      >
        <TableHead>
          <TableRow>
            <TableCell component="th" scope="col" sx={{ width: '30%' }}>
              <Typography variant="body2" sx={{ fontWeight: 600 }}>
                Ação
              </Typography>
            </TableCell>
            {PERFIS_COM_TELA.map((p) => (
              <TableCell key={p} component="th" scope="col" align="center">
                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                  {ROTULO_PERFIL[p]}
                </Typography>
              </TableCell>
            ))}
          </TableRow>
        </TableHead>
        <TableBody>
          {CAPACIDADES.map((c) => (
            <TableRow key={c.rotulo}>
              <TableCell component="th" scope="row">
                <Typography variant="body2">{c.rotulo}</Typography>
              </TableCell>
              {PERFIS_COM_TELA.map((p) => (
                <TableCell key={p} align="center">
                  <Marca pode={c.pode(p)} />
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </Box>
  );
}

/** No celular, a mesma matriz em blocos: seis colunas não cabem numa tela estreita. */
function Lista() {
  return (
    <Box sx={{ display: { xs: 'block', md: 'none' } }}>
      <Box
        component="dl"
        sx={{
          m: 0,
          mb: 2,
          display: 'grid',
          gridTemplateColumns: 'auto 1fr',
          columnGap: 1.5,
          rowGap: 0.75,
          typography: 'body2',
          '& dt': { fontWeight: 600 },
          '& dd': { m: 0, color: 'text.secondary' },
        }}
      >
        {PERFIS_COM_TELA.map((p) => (
          <Fragment key={p}>
            <dt>{ROTULO_PERFIL[p]}</dt>
            <dd>{DESCRICAO_PERFIL[p]}</dd>
          </Fragment>
        ))}
      </Box>
      <Box
        component="ul"
        aria-label={ROTULO_DA_TABELA}
        sx={{
          listStyle: 'none',
          m: 0,
          p: 0,
          border: 1,
          borderColor: 'divider',
          borderRadius: 1,
        }}
      >
        {CAPACIDADES.map((c, i) => (
          <Box
            component="li"
            key={c.rotulo}
            sx={{
              px: 1.5,
              py: 1.25,
              borderTop: i === 0 ? 0 : 1,
              borderColor: 'divider',
            }}
          >
            <Typography variant="body2" sx={{ fontWeight: 500 }}>
              {c.rotulo}
            </Typography>
            <Box
              component="ul"
              sx={{
                listStyle: 'none',
                m: 0,
                mt: 0.75,
                p: 0,
                display: 'flex',
                flexWrap: 'wrap',
                columnGap: 2,
                rowGap: 0.5,
              }}
            >
              {PERFIS_COM_TELA.map((p) => {
                const pode = c.pode(p);
                return (
                  <Box
                    component="li"
                    key={p}
                    sx={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 0.5,
                      typography: 'body2',
                      color: pode ? 'text.primary' : 'text.secondary',
                    }}
                  >
                    <Box
                      component="span"
                      aria-hidden
                      sx={{ display: 'inline-flex', width: 20 }}
                    >
                      {pode ? (
                        <CheckRoundedIcon fontSize="small" color="primary" />
                      ) : (
                        '—'
                      )}
                    </Box>
                    {ROTULO_PERFIL[p]}
                    <Box component="span" sx={VISUALMENTE_OCULTO}>
                      {pode ? ': pode' : ': não pode'}
                    </Box>
                  </Box>
                );
              })}
            </Box>
          </Box>
        ))}
      </Box>
    </Box>
  );
}

const lista = new Intl.ListFormat('pt-BR', { type: 'conjunction' });

/**
 * O comparativo dos perfis, lado a lado: em Contas, onde se escolhe o perfil de alguém, e em
 * Minha conta. A descrição de um perfil por vez continua no chip e no diálogo de perfil.
 */
export function ComoFuncionamOsPerfis() {
  const [aberto, setAberto] = useState(false);
  const idTitulo = useId();
  return (
    <>
      <Button
        variant="text"
        size="small"
        startIcon={<HelpOutlineRoundedIcon fontSize="small" />}
        aria-haspopup="dialog"
        onClick={() => setAberto(true)}
        sx={{ ml: -0.5, alignSelf: 'flex-start' }}
      >
        Como funcionam os perfis
      </Button>
      <Dialog
        open={aberto}
        onClose={() => setAberto(false)}
        fullWidth
        maxWidth="lg"
        scroll="paper"
        aria-labelledby={idTitulo}
      >
        <DialogTitle id={idTitulo}>Como funcionam os perfis</DialogTitle>
        <DialogContent dividers>
          <Typography variant="body2" color="textSecondary" sx={{ mb: 2 }}>
            Cada conta do painel tem um perfil, definido pela administração.
            Nenhuma resposta vai ao solicitante sem a aprovação de alguém de{' '}
            {ROTULO_PERFIL.analista_beneficios}, e ninguém aprova o texto que
            escreveu. Ninguém altera a própria conta.
          </Typography>
          <Tabela />
          <Lista />
          {PERFIS_SEM_TELA.length > 0 && (
            <Typography variant="body2" color="textSecondary" sx={{ mt: 2 }}>
              {lista.format(PERFIS_SEM_TELA.map((p) => ROTULO_PERFIL[p]))}{' '}
              {PERFIS_SEM_TELA.length > 1 ? 'ainda não têm' : 'ainda não tem'}{' '}
              tela no painel.
            </Typography>
          )}
        </DialogContent>
        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button variant="outlined" onClick={() => setAberto(false)}>
            Fechar
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}

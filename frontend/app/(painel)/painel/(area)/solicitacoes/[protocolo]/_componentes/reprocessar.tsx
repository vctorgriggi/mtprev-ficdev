'use client';

import ReplayIcon from '@mui/icons-material/ReplayRounded';
import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Snackbar from '@mui/material/Snackbar';
import { useState, useTransition } from 'react';

import { reprocessar } from '@/features/solicitacoes/acoes';

/** O pedido parou em erro de processamento: volta para a fila do agente. */
export function Reprocessar({ protocolo }: { protocolo: string }) {
  const [erro, setErro] = useState<string | null>(null);
  const [executando, iniciar] = useTransition();

  return (
    <>
      <Button
        size="small"
        variant="outlined"
        startIcon={<ReplayIcon />}
        loading={executando}
        onClick={() =>
          iniciar(async () => {
            const r = await reprocessar(protocolo);
            if (!r.ok) setErro(r.erro);
          })
        }
      >
        Reprocessar
      </Button>
      <Snackbar
        open={erro !== null}
        onClose={() => setErro(null)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert
          severity="error"
          variant="filled"
          onClose={() => setErro(null)}
          sx={{ width: '100%' }}
        >
          {erro}
        </Alert>
      </Snackbar>
    </>
  );
}

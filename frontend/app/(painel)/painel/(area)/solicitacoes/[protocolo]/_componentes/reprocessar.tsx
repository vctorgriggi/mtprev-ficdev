'use client';

import ReplayIcon from '@mui/icons-material/ReplayRounded';
import Button from '@mui/material/Button';
import { useTransition } from 'react';

import { avisarErro, avisarSucesso } from '@/core/painel/avisos';
import { reprocessar } from '@/features/solicitacoes/acoes';

/** O pedido parou em erro de processamento: volta para a fila do agente. */
export function Reprocessar({ protocolo }: { protocolo: string }) {
  const [executando, iniciar] = useTransition();

  return (
    <Button
      size="small"
      variant="outlined"
      startIcon={<ReplayIcon />}
      loading={executando}
      onClick={() =>
        iniciar(async () => {
          const r = await reprocessar(protocolo);
          if (r.ok) avisarSucesso('O pedido voltou para a fila do agente.');
          else avisarErro(r.erro);
        })
      }
    >
      Reprocessar
    </Button>
  );
}

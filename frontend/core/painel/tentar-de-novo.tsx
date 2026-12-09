'use client';

import RefreshRoundedIcon from '@mui/icons-material/RefreshRounded';
import Button from '@mui/material/Button';
import { useRouter } from 'next/navigation';
import { useTransition } from 'react';

/** Busca de novo o que falhou; sem `aoTentar`, recarrega os dados da página. */
export function TentarDeNovo({ aoTentar }: { aoTentar?: () => void }) {
  const router = useRouter();
  const [tentando, iniciar] = useTransition();
  return (
    <Button
      variant="outlined"
      startIcon={<RefreshRoundedIcon />}
      loading={tentando}
      onClick={() => iniciar(() => (aoTentar ?? router.refresh)())}
      sx={{ mt: 1 }}
    >
      Tentar novamente
    </Button>
  );
}

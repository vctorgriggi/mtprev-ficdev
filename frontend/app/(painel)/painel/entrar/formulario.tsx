'use client';

import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import { useSearchParams } from 'next/navigation';
import { Suspense, useActionState } from 'react';

import { PARAM_VOLTA } from '@/core/auth/cookie';
import {
  entrarNoPainel,
  type EstadoEntrada,
} from '@/features/autenticacao/acoes';

/** O link que a pessoa abriu antes de pedir login; a ação decide se vai para lá. */
function CampoVolta() {
  const volta = useSearchParams().get(PARAM_VOLTA);
  return volta ? (
    <input type="hidden" name={PARAM_VOLTA} value={volta} />
  ) : null;
}

export function FormularioEntrada() {
  const [estado, enviar, enviando] = useActionState<EstadoEntrada, FormData>(
    entrarNoPainel,
    {},
  );

  return (
    <Stack component="form" action={enviar} spacing={2} noValidate>
      <Suspense fallback={null}>
        <CampoVolta />
      </Suspense>
      {estado.erro && (
        <Alert severity="error" role="alert">
          {estado.erro}
        </Alert>
      )}
      <TextField
        name="login"
        label="Usuário"
        defaultValue={estado.login}
        autoComplete="username"
        autoCapitalize="none"
        spellCheck={false}
        required
        autoFocus
        fullWidth
      />
      <TextField
        name="senha"
        label="Senha"
        type="password"
        autoComplete="current-password"
        required
        fullWidth
      />
      <Button
        type="submit"
        variant="contained"
        size="large"
        disabled={enviando}
      >
        {enviando ? 'Entrando…' : 'Entrar'}
      </Button>
    </Stack>
  );
}

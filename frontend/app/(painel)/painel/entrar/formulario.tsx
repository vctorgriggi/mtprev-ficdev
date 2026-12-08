'use client';

import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import { useActionState } from 'react';

import {
  entrarNoPainel,
  type EstadoEntrada,
} from '@/features/autenticacao/acoes';

export function FormularioEntrada() {
  const [estado, enviar, enviando] = useActionState<EstadoEntrada, FormData>(
    entrarNoPainel,
    {},
  );

  return (
    <Stack component="form" action={enviar} spacing={2} noValidate>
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

'use client';

import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import { useActionState } from 'react';

import {
  type EstadoSenha,
  trocarMinhaSenha,
} from '@/features/autenticacao/acoes';
import { SENHA_MINIMA } from '@/features/autenticacao/validacao';

/**
 * Troca da própria senha. `obrigatoria`: é a senha temporária do admin, e depois da troca a
 * pessoa segue para a área do perfil; senão fica na página e vê o aviso.
 */
export function FormularioSenha({
  obrigatoria = false,
}: {
  obrigatoria?: boolean;
}) {
  const [estado, enviar, enviando] = useActionState<EstadoSenha, FormData>(
    trocarMinhaSenha,
    {},
  );
  const erros = estado.erros ?? {};

  return (
    <Stack component="form" action={enviar} spacing={2} noValidate>
      {obrigatoria && <input type="hidden" name="seguir" value="1" />}
      {estado.erro && (
        <Alert severity="error" role="alert">
          {estado.erro}
        </Alert>
      )}
      {estado.trocada && (
        <Alert severity="success" role="status">
          Senha trocada. As outras sessões desta conta foram encerradas.
        </Alert>
      )}
      <TextField
        name="atual"
        label={obrigatoria ? 'Senha temporária' : 'Senha atual'}
        type="password"
        autoComplete="current-password"
        required
        fullWidth
        autoFocus={obrigatoria}
        error={Boolean(erros.atual)}
        helperText={erros.atual}
      />
      <TextField
        name="nova"
        label="Nova senha"
        type="password"
        autoComplete="new-password"
        required
        fullWidth
        error={Boolean(erros.nova)}
        helperText={erros.nova ?? `Pelo menos ${SENHA_MINIMA} caracteres.`}
      />
      <TextField
        name="confirmacao"
        label="Repita a nova senha"
        type="password"
        autoComplete="new-password"
        required
        fullWidth
        error={Boolean(erros.confirmacao)}
        helperText={erros.confirmacao}
      />
      <Button
        type="submit"
        variant="contained"
        disabled={enviando}
        sx={{ alignSelf: obrigatoria ? 'stretch' : 'flex-start' }}
        size={obrigatoria ? 'large' : 'medium'}
      >
        {enviando ? 'Trocando…' : 'Trocar senha'}
      </Button>
    </Stack>
  );
}

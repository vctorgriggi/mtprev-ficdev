'use client';

import CheckRoundedIcon from '@mui/icons-material/CheckRounded';
import ContentCopyRoundedIcon from '@mui/icons-material/ContentCopyRounded';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useState } from 'react';

/** A senha temporária aparece uma vez: o banco só guarda o hash. */
export function SenhaGerada({
  login,
  senha,
}: {
  login: string;
  senha: string;
}) {
  const [copiada, setCopiada] = useState(false);
  return (
    <Stack spacing={2}>
      <Typography variant="body2">
        Passe ao dono da conta <strong>{login}</strong> a senha temporária
        abaixo. No primeiro acesso, ele cria a própria senha.
      </Typography>
      <Box
        sx={{
          p: 2,
          borderRadius: 1,
          bgcolor: 'action.hover',
          fontFamily: 'monospace',
          fontSize: '1.25rem',
          letterSpacing: '0.05em',
          textAlign: 'center',
          userSelect: 'all',
        }}
      >
        {senha}
      </Box>
      <Button
        variant="outlined"
        startIcon={copiada ? <CheckRoundedIcon /> : <ContentCopyRoundedIcon />}
        onClick={() =>
          void navigator.clipboard.writeText(senha).then(() => setCopiada(true))
        }
        sx={{ alignSelf: 'flex-start' }}
      >
        {copiada ? 'Copiada' : 'Copiar senha'}
      </Button>
      <Alert severity="warning">
        Esta senha não aparece de novo. Se ela se perder, redefina a senha da
        conta.
      </Alert>
    </Stack>
  );
}

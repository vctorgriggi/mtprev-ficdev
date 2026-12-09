'use client';

import EditRoundedIcon from '@mui/icons-material/EditRounded';
import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import DialogContentText from '@mui/material/DialogContentText';
import DialogTitle from '@mui/material/DialogTitle';
import TextField from '@mui/material/TextField';
import { useActionState, useId, useState } from 'react';

import { type EstadoNome, mudarMeuNome } from '@/features/autenticacao/acoes';

function Formulario({
  nome,
  aoFechar,
}: {
  nome: string;
  aoFechar: () => void;
}) {
  const idForm = useId();
  const [estado, enviar, enviando] = useActionState<EstadoNome, FormData>(
    async (anterior, form) => {
      const r = await mudarMeuNome(anterior, form);
      if (r.salvo) aoFechar();
      return r;
    },
    {},
  );
  return (
    <>
      <DialogContent>
        <DialogContentText sx={{ mb: 2 }}>
          É o nome que aparece no painel e no histórico do que você faz.
        </DialogContentText>
        {estado.erro && (
          <Alert severity="error" role="alert" sx={{ mb: 2 }}>
            {estado.erro}
          </Alert>
        )}
        <form id={idForm} action={enviar} noValidate>
          <TextField
            name="nome"
            label="Seu nome"
            defaultValue={estado.nome ?? nome}
            required
            fullWidth
            autoFocus
            slotProps={{ htmlInput: { maxLength: 120 } }}
          />
        </form>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={aoFechar}>Cancelar</Button>
        <Button
          type="submit"
          form={idForm}
          variant="contained"
          disabled={enviando}
        >
          {enviando ? 'Salvando…' : 'Salvar'}
        </Button>
      </DialogActions>
    </>
  );
}

export function EditarMeuNome({ nome }: { nome: string }) {
  const [aberto, setAberto] = useState(false);
  // Cada abertura monta o formulário de novo, sem o erro da vez anterior.
  const [chave, setChave] = useState(0);
  return (
    <>
      <Button
        variant="outlined"
        size="small"
        startIcon={<EditRoundedIcon fontSize="small" />}
        onClick={() => {
          setChave((k) => k + 1);
          setAberto(true);
        }}
      >
        Editar nome
      </Button>
      <Dialog
        open={aberto}
        onClose={() => setAberto(false)}
        maxWidth="xs"
        fullWidth
      >
        <DialogTitle>Editar nome</DialogTitle>
        <Formulario key={chave} nome={nome} aoFechar={() => setAberto(false)} />
      </Dialog>
    </>
  );
}

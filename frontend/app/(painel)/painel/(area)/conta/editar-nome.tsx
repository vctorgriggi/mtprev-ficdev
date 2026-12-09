'use client';

import EditRoundedIcon from '@mui/icons-material/EditRounded';
import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import DialogContentText from '@mui/material/DialogContentText';
import TextField from '@mui/material/TextField';
import { useActionState, useId, useState } from 'react';

import { avisarSucesso } from '@/core/painel/avisos';
import { DialogoFormulario } from '@/core/painel/dialogo-formulario';
import { type EstadoNome, mudarMeuNome } from '@/features/autenticacao/acoes';

/** Montado de novo a cada abertura (`key` em quem usa): o estado da ação não sobra da anterior. */
function Dialogo({
  nome,
  aberto,
  aoFechar,
}: {
  nome: string;
  aberto: boolean;
  aoFechar: () => void;
}) {
  const idForm = useId();
  const [valor, setValor] = useState(nome);
  const [estado, enviar, enviando] = useActionState<EstadoNome, FormData>(
    async (anterior, form) => {
      const r = await mudarMeuNome(anterior, form);
      if (r.salvo) {
        aoFechar();
        avisarSucesso('Nome atualizado.');
      }
      return r;
    },
    {},
  );
  return (
    <DialogoFormulario
      aberto={aberto}
      titulo="Editar nome"
      enviando={enviando}
      sujo={valor.trim() !== nome}
      aoFechar={aoFechar}
      maxWidth="xs"
      botao={
        <Button
          type="submit"
          form={idForm}
          variant="contained"
          loading={enviando}
        >
          Salvar
        </Button>
      }
    >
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
          value={valor}
          onChange={(e) => setValor(e.target.value)}
          required
          fullWidth
          autoFocus
          slotProps={{ htmlInput: { maxLength: 120 } }}
        />
      </form>
    </DialogoFormulario>
  );
}

export function EditarMeuNome({ nome }: { nome: string }) {
  const [aberto, setAberto] = useState(false);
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
      <Dialogo
        key={chave}
        nome={nome}
        aberto={aberto}
        aoFechar={() => setAberto(false)}
      />
    </>
  );
}

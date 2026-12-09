'use client';

import Button from '@mui/material/Button';
import Dialog, { type DialogProps } from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import DialogContentText from '@mui/material/DialogContentText';
import DialogTitle from '@mui/material/DialogTitle';
import { type ReactNode, useState } from 'react';

/**
 * Todo diálogo do painel que pede algo e envia: durante o envio não fecha (Esc, clique fora,
 * Cancelar); com algo digitado, fechar pergunta antes de descartar.
 */
export function DialogoFormulario({
  aberto,
  titulo,
  enviando,
  sujo = false,
  focoNoCancelar = false,
  aoFechar,
  botao,
  maxWidth = 'sm',
  children,
}: {
  aberto: boolean;
  titulo: string;
  enviando: boolean;
  /** Há algo digitado que fechar perderia. */
  sujo?: boolean;
  /** Sem campo para focar, o foco começa no Cancelar: um Enter não confirma sem querer. */
  focoNoCancelar?: boolean;
  aoFechar: () => void;
  /** A ação principal, à direita do Cancelar. */
  botao: ReactNode;
  maxWidth?: DialogProps['maxWidth'];
  children: ReactNode;
}) {
  const [confirmando, setConfirmando] = useState(false);
  const pedirFechar = () => {
    if (enviando) return;
    if (sujo) setConfirmando(true);
    else aoFechar();
  };
  return (
    <>
      <Dialog open={aberto} onClose={pedirFechar} maxWidth={maxWidth} fullWidth>
        <DialogTitle>{titulo}</DialogTitle>
        <DialogContent>{children}</DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button
            onClick={pedirFechar}
            disabled={enviando}
            autoFocus={focoNoCancelar}
          >
            Cancelar
          </Button>
          {botao}
        </DialogActions>
      </Dialog>
      <Dialog
        open={confirmando}
        onClose={() => setConfirmando(false)}
        maxWidth="xs"
        fullWidth
      >
        <DialogTitle>Descartar alterações?</DialogTitle>
        <DialogContent>
          <DialogContentText>
            O que foi digitado ainda não foi salvo e será perdido.
          </DialogContentText>
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button autoFocus onClick={() => setConfirmando(false)}>
            Continuar editando
          </Button>
          <Button
            variant="contained"
            color="error"
            onClick={() => {
              setConfirmando(false);
              aoFechar();
            }}
          >
            Descartar
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}

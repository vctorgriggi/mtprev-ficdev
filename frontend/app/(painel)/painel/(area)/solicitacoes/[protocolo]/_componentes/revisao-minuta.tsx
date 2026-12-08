'use client';

import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import DialogContentText from '@mui/material/DialogContentText';
import DialogTitle from '@mui/material/DialogTitle';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import { useState, useTransition } from 'react';

import { revisarMinuta } from '@/features/solicitacoes/acoes';
import { type Decisao, ROTULO_DECISAO } from '@/features/solicitacoes/tipos';
import { erroNaJustificativa } from '@/features/solicitacoes/validacao';

const EXPLICACAO: Record<Decisao, string> = {
  aprovada:
    'A minuta vai para o solicitante como está, com as fontes citadas. A aprovação fica registrada em seu nome.',
  em_correcao:
    'A minuta volta para ser refeita. Diga o que precisa mudar; o motivo fica no histórico.',
  aguardando_complementacao:
    'O solicitante é avisado de que faltam informações ou documentos. Diga o que falta.',
  reprovada:
    'A minuta é recusada e nada vai para o solicitante. Diga por quê; o motivo fica no histórico.',
};

export function RevisaoMinuta({
  protocolo,
  decisoes,
}: {
  protocolo: string;
  decisoes: readonly Decisao[];
}) {
  const [escolhida, setEscolhida] = useState<Decisao | null>(null);
  const [justificativa, setJustificativa] = useState('');
  const [erroCampo, setErroCampo] = useState<string | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [executando, iniciar] = useTransition();

  const abrir = (decisao: Decisao) => {
    setErro(null);
    setErroCampo(null);
    setJustificativa('');
    setEscolhida(decisao);
  };

  const confirmar = () => {
    if (!escolhida) return;
    const invalida = erroNaJustificativa(escolhida, justificativa);
    if (invalida) {
      setErroCampo(invalida);
      return;
    }
    iniciar(async () => {
      const r = await revisarMinuta(protocolo, escolhida, justificativa);
      setEscolhida(null);
      if (!r.ok) setErro(r.erro);
    });
  };

  return (
    <>
      {erro && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {erro}
        </Alert>
      )}
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5}>
        {decisoes.map((decisao) => (
          <Button
            key={decisao}
            variant={decisao === 'aprovada' ? 'contained' : 'outlined'}
            color={decisao === 'reprovada' ? 'error' : 'primary'}
            onClick={() => abrir(decisao)}
          >
            {ROTULO_DECISAO[decisao]}
          </Button>
        ))}
      </Stack>
      <Dialog
        open={escolhida !== null}
        onClose={() => !executando && setEscolhida(null)}
        fullWidth
        maxWidth="sm"
      >
        {escolhida && (
          <>
            <DialogTitle>{ROTULO_DECISAO[escolhida]}?</DialogTitle>
            <DialogContent>
              <DialogContentText>{EXPLICACAO[escolhida]}</DialogContentText>
              {escolhida !== 'aprovada' && (
                <TextField
                  autoFocus
                  required
                  fullWidth
                  multiline
                  minRows={3}
                  label="Motivo"
                  value={justificativa}
                  onChange={(e) => {
                    setJustificativa(e.target.value);
                    setErroCampo(null);
                  }}
                  error={erroCampo !== null}
                  helperText={erroCampo ?? ' '}
                  slotProps={{ htmlInput: { maxLength: 2000 } }}
                  sx={{ mt: 2 }}
                />
              )}
            </DialogContent>
            <DialogActions>
              <Button onClick={() => setEscolhida(null)} disabled={executando}>
                Cancelar
              </Button>
              <Button
                variant="contained"
                color={escolhida === 'reprovada' ? 'error' : 'primary'}
                onClick={confirmar}
                disabled={executando}
              >
                {ROTULO_DECISAO[escolhida]}
              </Button>
            </DialogActions>
          </>
        )}
      </Dialog>
    </>
  );
}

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

import { revisarMinuta, salvarMinuta } from '@/features/solicitacoes/acoes';
import { type Decisao, ROTULO_DECISAO } from '@/features/solicitacoes/tipos';
import {
  erroNaJustificativa,
  erroNaMinuta,
} from '@/features/solicitacoes/validacao';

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
  versao,
  texto,
  podeEditar,
  decisoes,
}: {
  protocolo: string;
  /** A versão do dicionário mostrada na ficha: toda decisão e edição se refere a ela. */
  versao: number;
  texto: string | null;
  podeEditar: boolean;
  decisoes: readonly Decisao[];
}) {
  const [editando, setEditando] = useState(false);
  const [rascunho, setRascunho] = useState('');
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

  const abrirEdicao = () => {
    setErro(null);
    setErroCampo(null);
    setRascunho(texto ?? '');
    setEditando(true);
  };

  const salvar = () => {
    const invalida = erroNaMinuta(rascunho);
    if (invalida) {
      setErroCampo(invalida);
      return;
    }
    iniciar(async () => {
      const r = await salvarMinuta(protocolo, versao, rascunho);
      setEditando(false);
      if (!r.ok) setErro(r.erro);
    });
  };

  const confirmar = () => {
    if (!escolhida) return;
    const invalida = erroNaJustificativa(escolhida, justificativa);
    if (invalida) {
      setErroCampo(invalida);
      return;
    }
    iniciar(async () => {
      const r = await revisarMinuta(
        protocolo,
        versao,
        escolhida,
        justificativa,
      );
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
        {podeEditar && (
          <Button variant="outlined" onClick={abrirEdicao}>
            {texto ? 'Editar minuta' : 'Escrever minuta'}
          </Button>
        )}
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
        open={editando}
        onClose={() => !executando && setEditando(false)}
        fullWidth
        maxWidth="md"
      >
        <DialogTitle>{texto ? 'Editar minuta' : 'Escrever minuta'}</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Salvar cria a versão {versao + 1} da resposta, em seu nome. Ela
            precisa ser aprovada de novo antes de ir para o solicitante.
          </DialogContentText>
          <TextField
            autoFocus
            required
            fullWidth
            multiline
            minRows={8}
            label="Resposta ao solicitante"
            value={rascunho}
            onChange={(e) => {
              setRascunho(e.target.value);
              setErroCampo(null);
            }}
            error={erroCampo !== null}
            helperText={
              erroCampo ?? `${rascunho.trim().length} de 5.000 caracteres`
            }
            slotProps={{ htmlInput: { maxLength: 5000 } }}
            sx={{ mt: 2 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditando(false)} disabled={executando}>
            Cancelar
          </Button>
          <Button variant="contained" onClick={salvar} disabled={executando}>
            Salvar nova versão
          </Button>
        </DialogActions>
      </Dialog>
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

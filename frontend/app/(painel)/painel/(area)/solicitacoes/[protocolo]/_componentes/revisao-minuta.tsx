'use client';

import CheckIcon from '@mui/icons-material/CheckRounded';
import CloseIcon from '@mui/icons-material/CloseRounded';
import EditIcon from '@mui/icons-material/EditRounded';
import ForwardToInboxIcon from '@mui/icons-material/ForwardToInboxRounded';
import UndoIcon from '@mui/icons-material/UndoRounded';
import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import DialogContentText from '@mui/material/DialogContentText';
import DialogTitle from '@mui/material/DialogTitle';
import Snackbar from '@mui/material/Snackbar';
import TextField from '@mui/material/TextField';
import { type ReactNode, useState, useTransition } from 'react';

import { revisarMinuta, salvarMinuta } from '@/features/solicitacoes/acoes';
import { type Decisao, ROTULO_DECISAO } from '@/features/solicitacoes/tipos';
import {
  erroNaJustificativa,
  erroNaMinuta,
  erroNasPendencias,
  pendenciasDoTexto,
} from '@/features/solicitacoes/validacao';

const ICONE: Record<Decisao, ReactNode> = {
  aprovada: <CheckIcon />,
  em_correcao: <UndoIcon />,
  aguardando_complementacao: <ForwardToInboxIcon />,
  reprovada: <CloseIcon />,
};

// O destrutivo sempre por último.
const ORDEM: readonly Decisao[] = [
  'aprovada',
  'em_correcao',
  'aguardando_complementacao',
  'reprovada',
];

const EXPLICACAO: Record<Decisao, string> = {
  aprovada:
    'A minuta vai para o solicitante como está, com as fontes citadas. A aprovação fica registrada em seu nome.',
  em_correcao:
    'A minuta volta ao agente de IA, que a refaz seguindo o seu pedido. Nada vai para o solicitante até nova aprovação.',
  aguardando_complementacao:
    'O solicitante vê, no acompanhamento do pedido, só a lista do que falta. O motivo fica no histórico interno.',
  reprovada:
    'A minuta do agente é descartada e nada vai para o solicitante. O pedido volta para a revisão sem minuta, para um analista escrever a resposta.',
};

const ROTULO_MOTIVO: Record<Exclude<Decisao, 'aprovada'>, string> = {
  em_correcao: 'O que o agente deve corrigir',
  aguardando_complementacao: 'Motivo (interno)',
  reprovada: 'Motivo da reprovação (interno)',
};

export function RevisaoMinuta({
  protocolo,
  versao,
  texto,
  podeEditar,
  decisoes,
  pendenciasPropostas,
}: {
  protocolo: string;
  /** A versão do dicionário mostrada na ficha: toda decisão e edição se refere a ela. */
  versao: number;
  texto: string | null;
  podeEditar: boolean;
  decisoes: readonly Decisao[];
  /** As do agente: o revisor confere, corrige e completa antes de o solicitante ver. */
  pendenciasPropostas: string[];
}) {
  const [editando, setEditando] = useState(false);
  const [rascunho, setRascunho] = useState('');
  const [escolhida, setEscolhida] = useState<Decisao | null>(null);
  const [justificativa, setJustificativa] = useState('');
  const [pendencias, setPendencias] = useState('');
  const [erroCampo, setErroCampo] = useState<string | null>(null);
  const [erroLista, setErroLista] = useState<string | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [executando, iniciar] = useTransition();

  const abrir = (decisao: Decisao) => {
    setErro(null);
    setErroCampo(null);
    setErroLista(null);
    setJustificativa('');
    setPendencias(pendenciasPropostas.join('\n'));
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
      // Recusado, o diálogo fica aberto: o texto escrito não se perde.
      if (r.ok) setEditando(false);
      else setErro(r.erro);
    });
  };

  const confirmar = () => {
    if (!escolhida) return;
    const lista =
      escolhida === 'aguardando_complementacao'
        ? pendenciasDoTexto(pendencias)
        : [];
    const naLista =
      escolhida === 'aguardando_complementacao'
        ? erroNasPendencias(lista)
        : null;
    const noMotivo = erroNaJustificativa(escolhida, justificativa);
    setErroLista(naLista);
    setErroCampo(noMotivo);
    if (naLista || noMotivo) return;
    iniciar(async () => {
      const r = await revisarMinuta(
        protocolo,
        versao,
        escolhida,
        justificativa,
        lista,
      );
      if (r.ok) setEscolhida(null);
      else setErro(r.erro);
    });
  };

  // Fica no cabeçalho da ficha: só os botões, que descem de linha inteiros; a recusa do
  // servidor aparece num aviso fixo, sem empurrar o cabeçalho.
  return (
    <>
      {podeEditar && (
        <Button
          size="small"
          variant="outlined"
          startIcon={<EditIcon />}
          onClick={abrirEdicao}
        >
          {texto ? 'Editar minuta' : 'Escrever minuta'}
        </Button>
      )}
      {ORDEM.filter((d) => decisoes.includes(d)).map((decisao) => (
        <Button
          key={decisao}
          size="small"
          variant="outlined"
          color={decisao === 'reprovada' ? 'error' : 'primary'}
          startIcon={ICONE[decisao]}
          onClick={() => abrir(decisao)}
        >
          {ROTULO_DECISAO[decisao]}
        </Button>
      ))}
      <Snackbar
        open={erro !== null}
        onClose={() => setErro(null)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert
          severity="error"
          variant="filled"
          onClose={() => setErro(null)}
          sx={{ width: '100%' }}
        >
          {erro}
        </Alert>
      </Snackbar>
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
          <Button variant="contained" onClick={salvar} loading={executando}>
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
              {escolhida === 'aguardando_complementacao' && (
                <TextField
                  autoFocus
                  required
                  fullWidth
                  multiline
                  minRows={4}
                  label="O que falta (o solicitante vê)"
                  value={pendencias}
                  onChange={(e) => {
                    setPendencias(e.target.value);
                    setErroLista(null);
                  }}
                  error={erroLista !== null}
                  helperText={
                    erroLista ??
                    (pendenciasPropostas.length > 0
                      ? 'Um item por linha. Veio com o que o agente propôs: confira, corrija e complete.'
                      : 'Um item por linha. O agente não propôs pendências.')
                  }
                  sx={{ mt: 2 }}
                />
              )}
              {escolhida !== 'aprovada' && (
                <TextField
                  autoFocus={escolhida !== 'aguardando_complementacao'}
                  required
                  fullWidth
                  multiline
                  minRows={3}
                  label={ROTULO_MOTIVO[escolhida]}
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
                loading={executando}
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

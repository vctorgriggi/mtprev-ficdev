'use client';

import ArrowDropDownRoundedIcon from '@mui/icons-material/ArrowDropDownRounded';
import BlockRoundedIcon from '@mui/icons-material/BlockRounded';
import CheckCircleOutlineRoundedIcon from '@mui/icons-material/CheckCircleOutlineRounded';
import CloudDownloadRoundedIcon from '@mui/icons-material/CloudDownloadRounded';
import ManageSearchRoundedIcon from '@mui/icons-material/ManageSearchRounded';
import UploadFileRoundedIcon from '@mui/icons-material/UploadFileRounded';
import Button from '@mui/material/Button';
import Divider from '@mui/material/Divider';
import ListItemIcon from '@mui/material/ListItemIcon';
import Menu from '@mui/material/Menu';
import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import { useId, useState, useTransition } from 'react';

import { avisarErro, avisarSucesso } from '@/core/painel/avisos';
import { DialogoFormulario } from '@/core/painel/dialogo-formulario';
import {
  atualizar,
  autorizar,
  enviarArquivo,
  type ResultadoAcao,
  suspender,
} from '@/features/acervo/acoes';
import {
  ARQUIVO_MAXIMO_MB,
  erroNoArquivo,
  erroNoMotivo,
  MOTIVO_MAXIMO,
} from '@/features/acervo/validacao';

const ACEITA: Record<string, string> = {
  pdf: 'application/pdf,.pdf',
  html: 'text/html,.html,.htm',
  json: 'application/json,.json',
};

function DialogoSuspender({
  identificador,
  aberto,
  aoFechar,
}: {
  identificador: string;
  aberto: boolean;
  aoFechar: () => void;
}) {
  const [motivo, setMotivo] = useState('');
  const [erro, setErro] = useState<string>();
  const [enviando, iniciar] = useTransition();
  const fechar = () => {
    setMotivo('');
    setErro(undefined);
    aoFechar();
  };
  const enviar = () => {
    const invalido = erroNoMotivo(motivo);
    if (invalido) return setErro(invalido);
    iniciar(async () => {
      const r = await suspender(identificador, motivo);
      if (!r.ok) return setErro(r.erro);
      avisarSucesso('O documento saiu da busca do agente.');
      fechar();
    });
  };
  return (
    <DialogoFormulario
      aberto={aberto}
      titulo="Suspender da busca"
      enviando={enviando}
      sujo={motivo.trim() !== ''}
      aoFechar={fechar}
      botao={
        <Button
          variant="contained"
          color="error"
          loading={enviando}
          onClick={enviar}
        >
          Suspender
        </Button>
      }
    >
      <Stack spacing={2}>
        <Typography variant="body2" color="text.secondary">
          O agente deixa de usar este documento na hora. O índice fica guardado:
          devolver à busca não precisa reindexar.
        </Typography>
        <TextField
          label="Motivo"
          value={motivo}
          onChange={(e) => {
            setMotivo(e.target.value);
            setErro(undefined);
          }}
          error={Boolean(erro)}
          helperText={erro ?? 'Fica no histórico do documento.'}
          multiline
          minRows={3}
          required
          autoFocus
          slotProps={{ htmlInput: { maxLength: MOTIVO_MAXIMO } }}
        />
      </Stack>
    </DialogoFormulario>
  );
}

function DialogoEnviarArquivo({
  identificador,
  formato,
  aberto,
  aoFechar,
}: {
  identificador: string;
  formato: string;
  aberto: boolean;
  aoFechar: () => void;
}) {
  const id = useId();
  const [arquivo, setArquivo] = useState<File | null>(null);
  const [erro, setErro] = useState<string>();
  const [enviando, iniciar] = useTransition();
  const fechar = () => {
    setArquivo(null);
    setErro(undefined);
    aoFechar();
  };
  const enviar = () => {
    const invalido = arquivo
      ? erroNoArquivo(arquivo)
      : 'Escolha o arquivo do documento.';
    if (invalido || !arquivo) return setErro(invalido);
    const form = new FormData();
    form.append('arquivo', arquivo);
    iniciar(async () => {
      const r = await enviarArquivo(identificador, form);
      if (!r.ok) return setErro(r.erro);
      avisarSucesso('Arquivo recebido. A indexação está na fila.');
      fechar();
    });
  };
  return (
    <DialogoFormulario
      aberto={aberto}
      titulo="Enviar o arquivo do documento"
      enviando={enviando}
      sujo={arquivo !== null}
      aoFechar={fechar}
      botao={
        <Button variant="contained" loading={enviando} onClick={enviar}>
          Enviar e indexar
        </Button>
      }
    >
      <Stack spacing={2}>
        <Typography variant="body2" color="text.secondary">
          Use quando o site de origem bloqueia a coleta automática: baixe o
          documento no navegador e envie aqui. Ele passa pelas mesmas
          conferências da coleta e substitui o arquivo atual. Até{' '}
          {ARQUIVO_MAXIMO_MB} MB.
        </Typography>
        <Stack spacing={0.5}>
          <Typography component="label" htmlFor={id} variant="body2">
            Arquivo ({formato.toUpperCase()})
          </Typography>
          <input
            id={id}
            type="file"
            accept={ACEITA[formato]}
            aria-describedby={erro ? `${id}-erro` : undefined}
            onChange={(e) => {
              setArquivo(e.target.files?.[0] ?? null);
              setErro(undefined);
            }}
          />
          {erro && (
            <Typography id={`${id}-erro`} variant="body2" color="error">
              {erro}
            </Typography>
          )}
        </Stack>
      </Stack>
    </DialogoFormulario>
  );
}

/** As ações do curador na ficha: o que não cabe no estado nem aparece, ou fica desabilitado. */
export function AcoesDocumento({
  identificador,
  formato,
  suspenso,
  naFila,
  bloqueadoNaCuradoria,
  recebeArquivo,
  temArquivo,
}: {
  identificador: string;
  formato: string;
  suspenso: boolean;
  naFila: boolean;
  /** Pendente na curadoria (à espera de OCR, por exemplo): nada se atualiza pelo painel. */
  bloqueadoNaCuradoria: boolean;
  recebeArquivo: boolean;
  temArquivo: boolean;
}) {
  const [autorizando, iniciarAutorizacao] = useTransition();
  const [pedindo, iniciarPedido] = useTransition();
  const [menu, setMenu] = useState<HTMLElement | null>(null);
  const [dialogo, setDialogo] = useState<'suspender' | 'arquivo' | null>(null);
  const executar =
    (iniciar: typeof iniciarPedido) =>
    (acao: () => Promise<ResultadoAcao>, sucesso: string) => {
      setMenu(null);
      iniciar(async () => {
        const r = await acao();
        if (r.ok) avisarSucesso(sucesso);
        else avisarErro(r.erro);
      });
    };
  const pedir = executar(iniciarPedido);
  const atualizavel = !naFila && !bloqueadoNaCuradoria;

  return (
    <>
      {suspenso ? (
        <Button
          size="small"
          variant="outlined"
          startIcon={<CheckCircleOutlineRoundedIcon />}
          loading={autorizando}
          onClick={() =>
            executar(iniciarAutorizacao)(
              () => autorizar(identificador),
              'O documento voltou à busca do agente.',
            )
          }
        >
          Devolver à busca
        </Button>
      ) : (
        <Button
          size="small"
          variant="outlined"
          color="error"
          startIcon={<BlockRoundedIcon />}
          onClick={() => setDialogo('suspender')}
        >
          Suspender
        </Button>
      )}
      <Button
        size="small"
        variant="contained"
        endIcon={<ArrowDropDownRoundedIcon />}
        disabled={!atualizavel}
        loading={pedindo}
        aria-haspopup="menu"
        aria-expanded={menu ? 'true' : undefined}
        aria-controls={menu ? 'menu-atualizar' : undefined}
        onClick={(e) => setMenu(e.currentTarget)}
      >
        Atualizar
      </Button>
      <Menu
        id="menu-atualizar"
        anchorEl={menu}
        open={menu !== null}
        onClose={() => setMenu(null)}
      >
        <MenuItem
          onClick={() =>
            pedir(
              () => atualizar(identificador, true),
              'Coleta na fila. A ficha se atualiza quando terminar.',
            )
          }
        >
          <ListItemIcon>
            <CloudDownloadRoundedIcon fontSize="small" />
          </ListItemIcon>
          Coletar de novo na origem
        </MenuItem>
        <MenuItem
          disabled={!temArquivo}
          onClick={() =>
            pedir(
              () => atualizar(identificador, false),
              'Reindexação na fila. A ficha se atualiza quando terminar.',
            )
          }
        >
          <ListItemIcon>
            <ManageSearchRoundedIcon fontSize="small" />
          </ListItemIcon>
          Reindexar o arquivo atual
        </MenuItem>
        {/* A linha separa o que o sistema faz sozinho do arquivo que a pessoa traz. */}
        {recebeArquivo && <Divider sx={{ my: 0.5 }} />}
        {recebeArquivo && (
          <MenuItem
            onClick={() => {
              setMenu(null);
              setDialogo('arquivo');
            }}
          >
            <ListItemIcon>
              <UploadFileRoundedIcon fontSize="small" />
            </ListItemIcon>
            Enviar arquivo baixado…
          </MenuItem>
        )}
      </Menu>
      <DialogoSuspender
        identificador={identificador}
        aberto={dialogo === 'suspender'}
        aoFechar={() => setDialogo(null)}
      />
      <DialogoEnviarArquivo
        identificador={identificador}
        formato={formato}
        aberto={dialogo === 'arquivo'}
        aoFechar={() => setDialogo(null)}
      />
    </>
  );
}

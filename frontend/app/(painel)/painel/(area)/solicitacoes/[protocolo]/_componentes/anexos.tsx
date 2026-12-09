'use client';

import AudioFileIcon from '@mui/icons-material/AudioFileRounded';
import CloseIcon from '@mui/icons-material/CloseRounded';
import DataObjectIcon from '@mui/icons-material/DataObjectRounded';
import DescriptionIcon from '@mui/icons-material/DescriptionRounded';
import DownloadIcon from '@mui/icons-material/DownloadRounded';
import PictureAsPdfIcon from '@mui/icons-material/PictureAsPdfRounded';
import TableChartIcon from '@mui/icons-material/TableChartRounded';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import CircularProgress from '@mui/material/CircularProgress';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import DialogTitle from '@mui/material/DialogTitle';
import IconButton from '@mui/material/IconButton';
import List from '@mui/material/List';
import ListItem from '@mui/material/ListItem';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemIcon from '@mui/material/ListItemIcon';
import ListItemText from '@mui/material/ListItemText';
import Snackbar from '@mui/material/Snackbar';
import Table from '@mui/material/Table';
import TableBody from '@mui/material/TableBody';
import TableCell from '@mui/material/TableCell';
import TableContainer from '@mui/material/TableContainer';
import TableRow from '@mui/material/TableRow';
import Tooltip from '@mui/material/Tooltip';
import Typography from '@mui/material/Typography';
import { useEffect, useState } from 'react';

import { plural } from '@/core/lib/formatos';
import { tamanhoLegivel } from '@/features/solicitacoes/anexos';
import {
  decodificar,
  formatoLegivel,
  jsonLegivel,
  type Previa,
  previaDe,
  tabelaCsv,
} from '@/features/solicitacoes/previa';
import type { Anexo } from '@/features/solicitacoes/tipos';

const LINHAS_NA_PREVIA = 100;
// JSON maior que isto mostra o começo: o resto está no download.
const CARACTERES_NA_PREVIA = 50_000;

function Icone({ previa }: { previa: Previa }) {
  if (previa === 'pdf') return <PictureAsPdfIcon color="error" />;
  if (previa === 'audio') return <AudioFileIcon color="primary" />;
  if (previa === 'tabela') return <TableChartIcon color="success" />;
  if (previa === 'json') return <DataObjectIcon color="action" />;
  return <DescriptionIcon color="action" />;
}

type Texto =
  | { estado: 'carregando' }
  | { estado: 'erro' }
  | { estado: 'pronto'; texto: string };

function PreviaDeTexto({
  endereco,
  previa,
}: {
  endereco: string;
  previa: 'tabela' | 'json';
}) {
  const [texto, setTexto] = useState<Texto>({ estado: 'carregando' });

  useEffect(() => {
    const cancelar = new AbortController();
    fetch(endereco, { signal: cancelar.signal })
      .then((r) => {
        if (!r.ok) throw new Error(String(r.status));
        return r.arrayBuffer();
      })
      .then((b) => setTexto({ estado: 'pronto', texto: decodificar(b) }))
      .catch(() => {
        if (!cancelar.signal.aborted) setTexto({ estado: 'erro' });
      });
    return () => cancelar.abort();
  }, [endereco]);

  if (texto.estado === 'carregando')
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', py: 6 }}>
        <CircularProgress aria-label="Carregando o arquivo" />
      </Box>
    );
  if (texto.estado === 'erro')
    return (
      <Alert severity="error">
        Não foi possível abrir o arquivo. Baixe para ver o original.
      </Alert>
    );

  if (previa === 'json') {
    const legivel = jsonLegivel(texto.texto);
    return (
      <>
        <Box
          component="pre"
          sx={{
            m: 0,
            p: 2,
            borderRadius: 1,
            bgcolor: 'action.hover',
            fontSize: '0.8125rem',
            overflow: 'auto',
            maxHeight: '65vh',
          }}
        >
          {legivel.slice(0, CARACTERES_NA_PREVIA)}
        </Box>
        {legivel.length > CARACTERES_NA_PREVIA && (
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            Mostrando o começo do arquivo. Baixe para ver tudo.
          </Typography>
        )}
      </>
    );
  }

  const { linhas, total } = tabelaCsv(texto.texto, LINHAS_NA_PREVIA);
  return (
    <>
      <TableContainer
        sx={{
          maxHeight: '65vh',
          border: 1,
          borderColor: 'divider',
          borderRadius: 1,
        }}
      >
        <Table size="small" stickyHeader>
          <TableBody>
            {linhas.map((linha, i) => (
              <TableRow key={i}>
                {linha.map((celula, j) => (
                  <TableCell
                    key={j}
                    component={i === 0 ? 'th' : 'td'}
                    sx={{
                      fontWeight: i === 0 ? 600 : undefined,
                      whiteSpace: 'nowrap',
                    }}
                  >
                    {celula}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
      <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
        {total > LINHAS_NA_PREVIA
          ? `Mostrando ${LINHAS_NA_PREVIA} de ${plural(total, 'linha', 'linhas')}. Baixe para ver tudo.`
          : plural(total, 'linha', 'linhas')}
      </Typography>
    </>
  );
}

function Conteudo({ anexo, endereco }: { anexo: Anexo; endereco: string }) {
  const previa = previaDe(anexo.tipo);
  if (previa === 'pdf')
    return (
      <Box
        component="iframe"
        src={`${endereco}?ver=1`}
        title={`Prévia de ${anexo.nome}`}
        sx={{
          display: 'block',
          width: '100%',
          height: '72vh',
          border: 1,
          borderColor: 'divider',
          borderRadius: 1,
        }}
      />
    );
  if (previa === 'audio')
    return (
      <Box
        component="audio"
        controls
        preload="metadata"
        src={`${endereco}?ver=1`}
        sx={{ width: '100%' }}
      />
    );
  if (previa === 'tabela' || previa === 'json')
    return <PreviaDeTexto endereco={endereco} previa={previa} />;
  return (
    <Typography color="text.secondary">
      Arquivos {formatoLegivel(anexo.tipo)} não abrem no painel. Baixe para ver
      o original.
    </Typography>
  );
}

/**
 * Os anexos do pedido, na ordem em que chegaram. Clicar abre a prévia (PDF, áudio, CSV e JSON);
 * o botão ao lado baixa o original como chegou.
 */
export function Anexos({
  protocolo,
  anexos,
  origem,
}: {
  protocolo: string;
  anexos: Anexo[];
  /** De onde veio cada anexo, já em texto ("Na abertura", "Na complementação de …"). */
  origem: Record<number, string>;
}) {
  const [aberto, setAberto] = useState<Anexo | null>(null);
  const [falha, setFalha] = useState<string | null>(null);
  const endereco = (a: Anexo) =>
    `/painel/solicitacoes/${protocolo}/anexos/${a.id}`;

  // Com `<a download>` direto, uma recusa da API vira um arquivo com o nome do anexo e a frase
  // de erro dentro (ou um download falho sem motivo): o original passa por fetch e só é salvo
  // se chegou inteiro. O `href` fica para quem abre em outra aba.
  const baixar = async (evento: React.MouseEvent, a: Anexo) => {
    evento.preventDefault();
    setFalha(null);
    try {
      const r = await fetch(endereco(a));
      if (!r.ok) {
        setFalha(
          r.status === 404
            ? `O anexo ${a.nome} não foi encontrado.`
            : `Não foi possível baixar ${a.nome}. Tente de novo em instantes.`,
        );
        return;
      }
      const url = URL.createObjectURL(await r.blob());
      const link = document.createElement('a');
      link.href = url;
      link.download = a.nome;
      link.click();
      URL.revokeObjectURL(url);
    } catch {
      setFalha(
        `Não foi possível baixar ${a.nome}. Confira a conexão e tente de novo.`,
      );
    }
  };

  return (
    <>
      <List disablePadding>
        {anexos.map((a) => (
          <ListItem
            key={a.id}
            disablePadding
            secondaryAction={
              <Tooltip title="Baixar">
                <IconButton
                  edge="end"
                  component="a"
                  href={endereco(a)}
                  download={a.nome}
                  onClick={(e: React.MouseEvent) => baixar(e, a)}
                  aria-label={`Baixar ${a.nome}`}
                >
                  <DownloadIcon />
                </IconButton>
              </Tooltip>
            }
          >
            <ListItemButton
              onClick={() => setAberto(a)}
              sx={{ borderRadius: 1, pl: 1, pr: 6 }}
            >
              <ListItemIcon sx={{ minWidth: 40 }}>
                <Icone previa={previaDe(a.tipo)} />
              </ListItemIcon>
              <ListItemText
                primary={a.nome}
                secondary={`${formatoLegivel(a.tipo)} · ${tamanhoLegivel(a.tamanho)} · ${origem[a.id]}`}
                slotProps={{
                  primary: { sx: { overflowWrap: 'anywhere' } },
                }}
              />
            </ListItemButton>
          </ListItem>
        ))}
      </List>

      <Dialog
        open={aberto !== null}
        onClose={() => setAberto(null)}
        fullWidth
        maxWidth="lg"
      >
        {aberto && (
          <>
            <DialogTitle
              sx={{
                display: 'flex',
                alignItems: 'center',
                gap: 1,
                pr: 7,
                overflowWrap: 'anywhere',
              }}
            >
              {aberto.nome}
              <IconButton
                onClick={() => setAberto(null)}
                aria-label="Fechar"
                sx={{ position: 'absolute', right: 12, top: 12 }}
              >
                <CloseIcon />
              </IconButton>
            </DialogTitle>
            <DialogContent dividers>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                {formatoLegivel(aberto.tipo)} · {tamanhoLegivel(aberto.tamanho)}{' '}
                · {origem[aberto.id]}
              </Typography>
              <Conteudo anexo={aberto} endereco={endereco(aberto)} />
            </DialogContent>
            <DialogActions>
              <Button
                variant="outlined"
                startIcon={<DownloadIcon />}
                href={endereco(aberto)}
                download={aberto.nome}
                onClick={(e) => baixar(e, aberto)}
              >
                Baixar o original
              </Button>
              <Button variant="contained" onClick={() => setAberto(null)}>
                Fechar
              </Button>
            </DialogActions>
          </>
        )}
      </Dialog>
      <Snackbar
        open={falha !== null}
        onClose={() => setFalha(null)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert
          severity="error"
          variant="filled"
          onClose={() => setFalha(null)}
          sx={{ width: '100%' }}
        >
          {falha}
        </Alert>
      </Snackbar>
    </>
  );
}

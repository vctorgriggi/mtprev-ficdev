'use client';

import CloseRoundedIcon from '@mui/icons-material/CloseRounded';
import QuestionAnswerRoundedIcon from '@mui/icons-material/QuestionAnswerRounded';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Chip from '@mui/material/Chip';
import CircularProgress from '@mui/material/CircularProgress';
import IconButton from '@mui/material/IconButton';
import Link from '@mui/material/Link';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import { useEffect, useId, useRef, useState, useTransition } from 'react';

import { VISUALMENTE_OCULTO } from '@/core/painel/tema';
import { perguntarNoPainel } from '@/features/orientacao/acoes';
import { SUGESTOES_DO_PAINEL } from '@/features/orientacao/sugestoes';
import {
  MAXIMO_DE_TURNOS,
  type Orientacao,
  PERGUNTA_MAXIMO,
  type Turno,
} from '@/features/orientacao/tipos';
import { erroNaPergunta } from '@/features/orientacao/validacao';

type Mensagem =
  | { id: number; papel: 'cidadao'; texto: string }
  | { id: number; papel: 'assistente'; orientacao: Orientacao };

// O contrato da API chama de "cidadao" quem pergunta; aqui é o servidor.
const turno = (m: Mensagem): Turno =>
  m.papel === 'cidadao'
    ? { papel: 'cidadao', texto: m.texto }
    : { papel: 'assistente', texto: m.orientacao.texto };

function Resposta({ orientacao }: { orientacao: Orientacao }) {
  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Typography sx={{ whiteSpace: 'pre-line', overflowWrap: 'anywhere' }}>
        {orientacao.texto}
      </Typography>
      {orientacao.fontes.length > 0 && (
        <Box sx={{ mt: 1.5, pt: 1.5, borderTop: 1, borderColor: 'divider' }}>
          <Typography
            variant="body2"
            color="text.secondary"
            sx={{ fontWeight: 600 }}
          >
            Com base em
          </Typography>
          <Stack component="ul" spacing={0.5} sx={{ m: 0, mt: 0.5, pl: 2.5 }}>
            {orientacao.fontes.map((f) => (
              <Typography component="li" variant="body2" key={f.documento}>
                <Link href={f.url} target="_blank" rel="noopener noreferrer">
                  {f.titulo}
                </Link>
                {f.lugares.length > 0 && ` · ${f.lugares.join(', ')}`}
              </Typography>
            ))}
          </Stack>
        </Box>
      )}
    </Paper>
  );
}

/**
 * O assistente de consulta do painel, num botão no canto de toda tela logada: dúvidas de regra e
 * procedimento, respondidas com os documentos do acervo. Não vê pedidos e não decide nada. Mora
 * no layout: a conversa continua de uma tela para outra.
 */
export function Assistente() {
  const id = useId();
  const [aberto, setAberto] = useState(false);
  const [mensagens, setMensagens] = useState<Mensagem[]>([]);
  const [pergunta, setPergunta] = useState('');
  const [erro, setErro] = useState<string | null>(null);
  const [pensando, iniciar] = useTransition();
  const proximoId = useRef(0);
  const botao = useRef<HTMLButtonElement>(null);
  const campo = useRef<HTMLTextAreaElement>(null);
  const fim = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (aberto) campo.current?.focus();
  }, [aberto]);

  useEffect(() => {
    fim.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }, [mensagens, pensando]);

  function fechar() {
    setAberto(false);
    botao.current?.focus();
  }

  function enviar(texto: string) {
    const limpo = texto.trim();
    const invalida = erroNaPergunta(limpo);
    if (invalida) return setErro(invalida);
    if (pensando) return;
    const historico = mensagens.slice(-MAXIMO_DE_TURNOS).map(turno);
    setErro(null);
    setPergunta('');
    setMensagens((atual) => [
      ...atual,
      { id: proximoId.current++, papel: 'cidadao', texto: limpo },
    ]);
    iniciar(async () => {
      const r = await perguntarNoPainel(limpo, historico);
      if (!r.ok) {
        setErro(r.erro);
        setPergunta(limpo);
        // A pergunta volta para a caixa; some da conversa para não ir no histórico sem resposta.
        setMensagens((atual) => atual.slice(0, -1));
        return;
      }
      setMensagens((atual) => [
        ...atual,
        {
          id: proximoId.current++,
          papel: 'assistente',
          orientacao: r.orientacao,
        },
      ]);
    });
  }

  return (
    <>
      <Paper
        id={`${id}-painel`}
        role="dialog"
        aria-labelledby={`${id}-titulo`}
        // Fechado, fica invisível e inerte em vez de sair da página: a transição roda e a
        // conversa não se perde.
        inert={!aberto}
        elevation={8}
        onKeyDown={(e) => {
          if (e.key === 'Escape') fechar();
        }}
        sx={{
          position: 'fixed',
          display: 'flex',
          flexDirection: 'column',
          // Abre logo abaixo da barra, do lado do botão.
          inset: { xs: 0, sm: 'auto' },
          top: { sm: 72 },
          right: { sm: 16 },
          width: { sm: 420 },
          height: { sm: 'min(640px, calc(100dvh - 88px))' },
          borderRadius: { xs: 0, sm: 2 },
          transformOrigin: 'top right',
          visibility: aberto ? 'visible' : 'hidden',
          opacity: aberto ? 1 : 0,
          transform: aberto ? 'none' : 'translateY(-8px) scale(0.98)',
          transition: (t) =>
            t.transitions.create(
              // A visibilidade só transiciona ao fechar: ao abrir, um painel ainda invisível
              // recusaria o foco.
              aberto
                ? ['opacity', 'transform']
                : ['opacity', 'transform', 'visibility'],
              {
                duration: 200,
                easing: t.transitions.easing.easeOut,
              },
            ),
          '@media (prefers-reduced-motion: reduce)': { transition: 'none' },
          '@media print': { display: 'none' },
        }}
      >
        <Stack
          direction="row"
          spacing={1}
          sx={{
            px: 2,
            py: 1.5,
            borderBottom: 1,
            borderColor: 'divider',
            alignItems: 'flex-start',
          }}
        >
          <Box sx={{ flex: 1, minWidth: 0 }}>
            <Typography
              id={`${id}-titulo`}
              component="h2"
              sx={{ fontWeight: 600 }}
            >
              Assistente de consulta
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Um programa de computador. Responde dúvidas de regra e
              procedimento com os documentos do acervo; não vê pedidos e não
              decide.
            </Typography>
          </Box>
          <IconButton onClick={fechar} aria-label="Fechar o assistente">
            <CloseRoundedIcon />
          </IconButton>
        </Stack>

        <Box
          role="log"
          aria-live="polite"
          aria-label="Conversa com o assistente"
          sx={{
            flex: 1,
            overflowY: 'auto',
            overscrollBehavior: 'contain',
            px: 2,
            py: 2,
          }}
        >
          <Stack spacing={1.5}>
            {mensagens.length === 0 && (
              <Box>
                <Typography
                  variant="body2"
                  color="text.secondary"
                  sx={{ mb: 1 }}
                >
                  Experimente perguntar
                </Typography>
                <Stack spacing={1} sx={{ alignItems: 'flex-start' }}>
                  {SUGESTOES_DO_PAINEL.map((s) => (
                    <Chip
                      key={s}
                      label={s}
                      variant="outlined"
                      onClick={() => enviar(s)}
                      sx={{
                        height: 'auto',
                        py: 0.75,
                        '& .MuiChip-label': { whiteSpace: 'normal' },
                      }}
                    />
                  ))}
                </Stack>
              </Box>
            )}
            {mensagens.map((m) =>
              m.papel === 'cidadao' ? (
                <Box
                  key={m.id}
                  sx={{ display: 'flex', justifyContent: 'flex-end' }}
                >
                  <Typography
                    sx={{
                      px: 1.5,
                      py: 1,
                      borderRadius: 2,
                      bgcolor: 'action.selected',
                      whiteSpace: 'pre-line',
                      overflowWrap: 'anywhere',
                      maxWidth: '85%',
                    }}
                  >
                    <Box component="span" sx={VISUALMENTE_OCULTO}>
                      Você:{' '}
                    </Box>
                    {m.texto}
                  </Typography>
                </Box>
              ) : (
                <Resposta key={m.id} orientacao={m.orientacao} />
              ),
            )}
            {pensando && (
              <Stack
                direction="row"
                spacing={1.5}
                sx={{ alignItems: 'center' }}
                aria-busy="true"
              >
                <CircularProgress size={18} />
                <Typography variant="body2">
                  Consultando os documentos…
                </Typography>
              </Stack>
            )}
            <div ref={fim} />
          </Stack>
        </Box>

        <Box
          component="form"
          onSubmit={(e) => {
            e.preventDefault();
            enviar(pergunta);
          }}
          sx={{ px: 2, py: 1.5, borderTop: 1, borderColor: 'divider' }}
        >
          {erro && (
            <Alert severity="error" sx={{ mb: 1 }} role="alert">
              {erro}
            </Alert>
          )}
          <TextField
            inputRef={campo}
            label="Sua pergunta"
            helperText="Não informe dados pessoais: para tirar dúvidas, eles não são necessários."
            multiline
            minRows={2}
            maxRows={5}
            fullWidth
            size="small"
            value={pergunta}
            onChange={(e) => setPergunta(e.target.value)}
            onKeyDown={(e) => {
              if (
                e.key === 'Enter' &&
                !e.shiftKey &&
                !e.nativeEvent.isComposing
              ) {
                e.preventDefault();
                enviar(pergunta);
              }
            }}
            slotProps={{ htmlInput: { maxLength: PERGUNTA_MAXIMO } }}
          />
          <Button
            type="submit"
            variant="contained"
            disabled={pensando}
            sx={{ mt: 1 }}
          >
            {pensando ? 'Aguarde…' : 'Perguntar'}
          </Button>
        </Box>
      </Paper>

      <Button
        ref={botao}
        color="inherit"
        size="small"
        aria-label="Dúvidas: assistente de consulta"
        aria-expanded={aberto}
        aria-controls={`${id}-painel`}
        onClick={() => (aberto ? fechar() : setAberto(true))}
        startIcon={<QuestionAnswerRoundedIcon fontSize="small" />}
        sx={{
          textTransform: 'none',
          fontWeight: 500,
          minWidth: 0,
          // No celular, só o ícone: o nome vai pelo aria-label.
          '& .MuiButton-startIcon': {
            mr: { xs: 0, sm: 1 },
            ml: { xs: 0, sm: -0.5 },
          },
        }}
      >
        <Box component="span" sx={{ display: { xs: 'none', sm: 'inline' } }}>
          Dúvidas
        </Box>
      </Button>
    </>
  );
}

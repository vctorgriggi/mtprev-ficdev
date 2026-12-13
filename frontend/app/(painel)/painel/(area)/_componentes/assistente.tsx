'use client';

import CloseRoundedIcon from '@mui/icons-material/CloseRounded';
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

import { useAjuda } from '@/core/painel/ajuda';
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
            color="textSecondary"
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
 * O painel do assistente de consulta, aberto pelo campo da barra ou pela tela do pedido: dúvidas
 * de regra e procedimento, respondidas com os documentos do acervo. Não vê pedidos e não decide
 * nada. Mora no layout: a conversa continua de uma tela para outra.
 */
export function Assistente() {
  const id = useId();
  const ajuda = useAjuda();
  const aberto = ajuda?.aberto ?? false;
  const [mensagens, setMensagens] = useState<Mensagem[]>([]);
  const [pergunta, setPergunta] = useState('');
  const [erro, setErro] = useState<string | null>(null);
  const [pensando, iniciar] = useTransition();
  const proximoId = useRef(0);
  const campo = useRef<HTMLTextAreaElement>(null);
  const fim = useRef<HTMLDivElement>(null);

  // O cursor vai para o fim: o rascunho vindo da tela do pedido é para completar.
  const focarNoFim = () => {
    const c = campo.current;
    c?.focus();
    c?.setSelectionRange(c.value.length, c.value.length);
  };

  useEffect(() => {
    if (aberto) focarNoFim();
  }, [aberto]);

  useEffect(() => {
    fim.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }, [mensagens, pensando]);

  const fechar = () => ajuda?.fechar();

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

  const registrar = ajuda?.registrar;
  useEffect(() => {
    registrar?.({
      perguntar: enviar,
      rascunhar: (texto) => {
        setPergunta((atual) => (atual.trim() ? atual : texto));
        requestAnimationFrame(focarNoFim);
      },
    });
    return () => registrar?.(null);
  });

  return (
    <>
      <Paper
        id={ajuda?.idPainel}
        role="dialog"
        aria-labelledby={`${id}-titulo`}
        // Fechado, some sem sair da página: a conversa não se perde de uma tela para outra.
        inert={!aberto}
        elevation={8}
        onKeyDown={(e) => {
          if (e.key === 'Escape') fechar();
        }}
        sx={{
          display: aberto ? 'flex' : 'none',
          flexDirection: 'column',
          zIndex: (t) => t.zIndex.modal,
          borderRadius: 0,
          // No celular cobre a tela; no computador é uma coluna ao lado do conteúdo, que se
          // estreita, presa abaixo da barra enquanto a página rola.
          position: { xs: 'fixed', md: 'sticky' },
          inset: { xs: 0, md: 'auto' },
          // 65: os 64 da barra mais a borda de baixo dela; com 64, a borda translúcida cobre o
          // topo da coluna e desenha um degrau.
          top: { md: 65 },
          alignSelf: { md: 'flex-start' },
          flexShrink: 0,
          width: { md: 400 },
          height: { md: 'calc(100dvh - 65px)' },
          mt: { md: '65px' },
          borderLeft: { md: 1 },
          borderColor: { md: 'divider' },
          boxShadow: { md: 'none' },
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
            <Typography variant="body2" color="textSecondary">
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
                  color="textSecondary"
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
    </>
  );
}

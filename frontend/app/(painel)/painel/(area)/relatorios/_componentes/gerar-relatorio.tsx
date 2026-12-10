'use client';

import AddRoundedIcon from '@mui/icons-material/AddRounded';
import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import DialogContentText from '@mui/material/DialogContentText';
import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import { useState, useTransition } from 'react';

import { DialogoFormulario } from '@/core/painel/dialogo-formulario';
import { gerar } from '@/features/relatorios/acoes';
import { legivel } from '@/features/relatorios/apresentacao';
import {
  ROTULO_ATENDIMENTO,
  SITUACOES_DO_ATENDIMENTO,
} from '@/features/relatorios/tipos';

const VAZIO = { de: '', ate: '', categoria: '', situacao: '' };

/** "Gerar relatório": o recorte dos indicadores e a espera pelo modelo. */
export function GerarRelatorio({ assuntos }: { assuntos: string[] }) {
  const [aberto, setAberto] = useState(false);
  const [campos, setCampos] = useState(VAZIO);
  const [erro, setErro] = useState<string | null>(null);
  const [gerando, iniciar] = useTransition();

  const mudar =
    (campo: keyof typeof VAZIO) => (e: { target: { value: string } }) => {
      setCampos((c) => ({ ...c, [campo]: e.target.value }));
      setErro(null);
    };

  const confirmar = () =>
    iniciar(async () => {
      // Certo, a ação leva ao relatório novo; só a falha volta para cá.
      const r = await gerar(campos);
      if (!r.ok) setErro(r.erro);
    });

  return (
    <>
      <Button
        variant="contained"
        startIcon={<AddRoundedIcon />}
        onClick={() => {
          setCampos(VAZIO);
          setErro(null);
          setAberto(true);
        }}
      >
        Gerar relatório
      </Button>
      <DialogoFormulario
        aberto={aberto}
        titulo="Gerar relatório"
        enviando={gerando}
        sujo={JSON.stringify(campos) !== JSON.stringify(VAZIO)}
        aoFechar={() => setAberto(false)}
        botao={
          <Button variant="contained" onClick={confirmar} loading={gerando}>
            Gerar minuta
          </Button>
        }
      >
        <DialogContentText>
          O modelo redige a minuta só com os indicadores deste recorte, e um
          programa confere cada número antes de ela chegar a você. A geração
          pode levar até dois minutos.
        </DialogContentText>
        {erro && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {erro}
          </Alert>
        )}
        {gerando && (
          <Alert severity="info" sx={{ mt: 2 }}>
            Gerando a minuta. Não feche esta janela.
          </Alert>
        )}
        <Stack spacing={2.5} sx={{ mt: 2.5 }}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
            <TextField
              type="month"
              label="De (mês)"
              value={campos.de}
              onChange={mudar('de')}
              fullWidth
              slotProps={{ inputLabel: { shrink: true } }}
              helperText="Vazio: desde o início dos dados."
            />
            <TextField
              type="month"
              label="Até (mês)"
              value={campos.ate}
              onChange={mudar('ate')}
              fullWidth
              slotProps={{ inputLabel: { shrink: true } }}
              helperText="Vazio: até o último mês."
            />
          </Stack>
          <TextField
            select
            label="Assunto"
            value={campos.categoria}
            onChange={mudar('categoria')}
            fullWidth
          >
            <MenuItem value="">Todos os assuntos</MenuItem>
            {assuntos.map((a) => (
              <MenuItem key={a} value={a}>
                {legivel(a)}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            select
            label="Situação do atendimento"
            value={campos.situacao}
            onChange={mudar('situacao')}
            fullWidth
            helperText="O quadro de qualidade dos dados não usa filtros."
          >
            <MenuItem value="">Todas as situações</MenuItem>
            {SITUACOES_DO_ATENDIMENTO.map((s) => (
              <MenuItem key={s} value={s}>
                {ROTULO_ATENDIMENTO[s]}
              </MenuItem>
            ))}
          </TextField>
        </Stack>
      </DialogoFormulario>
    </>
  );
}

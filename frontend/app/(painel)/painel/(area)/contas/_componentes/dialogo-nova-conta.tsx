'use client';

import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import DialogTitle from '@mui/material/DialogTitle';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import { useActionState, useId } from 'react';

import type { Perfil } from '@/features/autenticacao/tipos';
import { cadastrarConta, type EstadoNovaConta } from '@/features/contas/acoes';

import { OpcoesPerfil } from './opcoes-perfil';
import { SenhaGerada } from './senha-gerada';

/** Montado de novo a cada abertura (`key` em quem usa): o estado da ação não sobra da anterior. */
export function DialogoNovaConta({
  aberto,
  aoFechar,
}: {
  aberto: boolean;
  aoFechar: () => void;
}) {
  const [estado, enviar, enviando] = useActionState<EstadoNovaConta, FormData>(
    cadastrarConta,
    {},
  );
  const idForm = useId();
  const erros = estado.erros ?? {};
  const campos = estado.campos;

  return (
    <Dialog open={aberto} onClose={aoFechar} maxWidth="sm" fullWidth>
      <DialogTitle>{estado.criada ? 'Conta criada' : 'Nova conta'}</DialogTitle>
      <DialogContent>
        {estado.criada ? (
          <SenhaGerada
            login={estado.criada.login}
            senha={estado.criada.senha}
          />
        ) : (
          <Stack
            component="form"
            id={idForm}
            action={enviar}
            noValidate
            spacing={2.5}
            sx={{ pt: 1 }}
          >
            {estado.erro && (
              <Alert severity="error" role="alert">
                {estado.erro}
              </Alert>
            )}
            <TextField
              name="nome"
              label="Nome"
              defaultValue={campos?.nome}
              required
              fullWidth
              autoFocus
              error={Boolean(erros.nome)}
              helperText={erros.nome}
            />
            <TextField
              name="login"
              label="Usuário"
              defaultValue={campos?.login}
              required
              fullWidth
              autoCapitalize="none"
              autoComplete="off"
              spellCheck={false}
              error={Boolean(erros.login)}
              helperText={
                erros.login ?? 'É com ele que a pessoa entra. Ex.: maria.silva'
              }
            />
            <OpcoesPerfil
              nome="perfil"
              valor={(campos?.perfil as Perfil | undefined) ?? 'atendente'}
              erro={erros.perfil}
            />
          </Stack>
        )}
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        {estado.criada ? (
          <Button variant="contained" onClick={aoFechar}>
            Concluir
          </Button>
        ) : (
          <>
            <Button onClick={aoFechar}>Cancelar</Button>
            <Button
              type="submit"
              form={idForm}
              variant="contained"
              disabled={enviando}
            >
              {enviando ? 'Criando…' : 'Criar conta'}
            </Button>
          </>
        )}
      </DialogActions>
    </Dialog>
  );
}

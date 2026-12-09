'use client';

import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import { useActionState, useId, useState } from 'react';

import { DialogoFormulario } from '@/core/painel/dialogo-formulario';
import type { Perfil } from '@/features/autenticacao/tipos';
import {
  cadastrarConta,
  type ContaCriada,
  type EstadoNovaConta,
} from '@/features/contas/acoes';

import { OpcoesPerfil } from './opcoes-perfil';

/** Montado de novo a cada abertura (`key` em quem usa): o estado da ação não sobra da anterior. */
export function DialogoNovaConta({
  aberto,
  aoFechar,
  aoCriar,
}: {
  aberto: boolean;
  aoFechar: () => void;
  /** A conta foi criada: quem abriu mostra a senha temporária. */
  aoCriar: (criada: ContaCriada) => void;
}) {
  const [sujo, setSujo] = useState(false);
  const [estado, enviar, enviando] = useActionState<EstadoNovaConta, FormData>(
    async (anterior, form) => {
      const r = await cadastrarConta(anterior, form);
      if (r.criada) aoCriar(r.criada);
      return r;
    },
    {},
  );
  const idForm = useId();
  const erros = estado.erros ?? {};
  const campos = estado.campos;

  return (
    <DialogoFormulario
      aberto={aberto}
      titulo="Nova conta"
      enviando={enviando}
      sujo={sujo}
      aoFechar={aoFechar}
      botao={
        <Button
          type="submit"
          form={idForm}
          variant="contained"
          loading={enviando}
        >
          Criar conta
        </Button>
      }
    >
      <Stack
        component="form"
        id={idForm}
        action={enviar}
        onChange={() => setSujo(true)}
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
    </DialogoFormulario>
  );
}

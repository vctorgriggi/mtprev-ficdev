import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import type { Metadata } from 'next';
import { Suspense } from 'react';

import { Carregando, SecaoCarregando } from '@/core/painel/esqueletos';
import {
  CabecalhoPagina,
  EstadoErro,
  TituloSecao,
  ValoresRotulados,
  ValorRotulado,
} from '@/core/painel/textos';
import { usuarioAtual } from '@/features/autenticacao/api';
import { DESCRICAO_PERFIL, ROTULO_PERFIL } from '@/features/autenticacao/tipos';

import { FormularioSenha } from '../../_componentes/formulario-senha';
import { ComoFuncionamOsPerfis } from '../_componentes/como-funcionam-os-perfis';

import { EditarMeuNome } from './editar-nome';

export const metadata: Metadata = { title: 'Minha conta' };

async function Dados() {
  const r = await usuarioAtual();
  if (!r.ok) return <EstadoErro falha={r.falha} />;
  const { nome, login, perfil } = r.dados;
  return (
    <Paper variant="outlined" sx={{ p: 3 }}>
      <Stack
        direction="row"
        spacing={2}
        sx={{ justifyContent: 'space-between', alignItems: 'flex-start' }}
      >
        <TituloSecao>Acesso ao painel</TituloSecao>
        <EditarMeuNome nome={nome} />
      </Stack>
      <ValoresRotulados>
        <ValorRotulado rotulo="Nome" valor={nome} />
        <ValorRotulado rotulo="Usuário" valor={login} />
        <ValorRotulado
          rotulo="Perfil"
          valor={`${ROTULO_PERFIL[perfil]}. ${DESCRICAO_PERFIL[perfil]}`}
        />
      </ValoresRotulados>
      <Box sx={{ mt: 2 }}>
        <ComoFuncionamOsPerfis />
      </Box>
    </Paper>
  );
}

export default function PaginaMinhaConta() {
  return (
    <>
      <CabecalhoPagina
        titulo="Minha conta"
        descricao="Usuário e perfil são definidos pela administração do painel."
      />
      <Stack spacing={3} sx={{ maxWidth: 720 }}>
        <Suspense
          fallback={
            <Paper variant="outlined" sx={{ p: 3 }}>
              <Carregando espaco={0}>
                <SecaoCarregando campos={3} />
              </Carregando>
            </Paper>
          }
        >
          <Dados />
        </Suspense>
        <Paper variant="outlined" sx={{ p: 3 }}>
          <TituloSecao>Trocar senha</TituloSecao>
          <Stack sx={{ maxWidth: 400 }}>
            <FormularioSenha />
          </Stack>
        </Paper>
      </Stack>
    </>
  );
}

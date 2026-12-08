import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Skeleton from '@mui/material/Skeleton';
import { redirect } from 'next/navigation';
import { Suspense } from 'react';

import { TROCAR_SENHA } from '@/core/auth/cookie';
import { CabecalhoPagina, EstadoErro } from '@/core/painel/textos';
import { usuarioAtual } from '@/features/autenticacao/api';
import { inicioDoPerfil, ROTULO_PERFIL } from '@/features/autenticacao/tipos';

/** `/painel` leva cada perfil à sua área; perfil ainda sem área fica aqui, com o aviso. */
async function Inicio() {
  const r = await usuarioAtual();
  if (!r.ok) return <EstadoErro mensagem={r.falha.mensagem} />;
  const { nome, perfil, trocaSenhaPendente } = r.dados;
  if (trocaSenhaPendente) redirect(TROCAR_SENHA);
  const inicio = inicioDoPerfil(perfil);
  if (inicio !== '/painel') redirect(inicio);

  return (
    <>
      <CabecalhoPagina titulo={`Olá, ${nome}`} />
      <Alert severity="info">
        O perfil {ROTULO_PERFIL[perfil]} ainda não tem área neste painel. Por
        enquanto, você pode ver os dados da sua conta e trocar a senha.
      </Alert>
      <Button
        href="/painel/conta"
        variant="contained"
        sx={{ alignSelf: 'flex-start' }}
      >
        Minha conta
      </Button>
    </>
  );
}

export default function PaginaInicio() {
  return (
    <Suspense fallback={<Skeleton variant="rounded" height={120} />}>
      <Inicio />
    </Suspense>
  );
}

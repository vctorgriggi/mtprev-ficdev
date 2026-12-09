import Alert from '@mui/material/Alert';
import Skeleton from '@mui/material/Skeleton';
import { redirect } from 'next/navigation';
import { Suspense } from 'react';

import { TROCAR_SENHA } from '@/core/auth/cookie';
import { Carregando } from '@/core/painel/esqueletos';
import { BotaoLink } from '@/core/painel/links';
import { CabecalhoPagina, EstadoErro } from '@/core/painel/textos';
import { usuarioAtual } from '@/features/autenticacao/api';
import { inicioDoPerfil, ROTULO_PERFIL } from '@/features/autenticacao/tipos';

/** `/painel` leva cada perfil à sua área; perfil ainda sem área fica aqui, com o aviso. */
async function Inicio() {
  const r = await usuarioAtual();
  if (!r.ok) return <EstadoErro falha={r.falha} />;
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
      <BotaoLink
        href="/painel/conta"
        variant="contained"
        sx={{ alignSelf: 'flex-start' }}
      >
        Minha conta
      </BotaoLink>
    </>
  );
}

export default function PaginaInicio() {
  return (
    <Suspense
      fallback={
        // Quase sempre redireciona; enquanto isso, só o lugar do título.
        <Carregando>
          <Skeleton variant="text" width={240} sx={{ fontSize: '1.375rem' }} />
        </Carregando>
      }
    >
      <Inicio />
    </Suspense>
  );
}

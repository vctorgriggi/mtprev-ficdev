import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import { redirect } from 'next/navigation';
import { Suspense } from 'react';

import { TROCAR_SENHA } from '@/core/auth/cookie';
import { enderecoDoDashboard } from '@/core/painel/dashboard';
import { Carregando } from '@/core/painel/esqueletos';
import { BotaoLink } from '@/core/painel/links';
import { CabecalhoPagina, EstadoErro } from '@/core/painel/textos';
import { usuarioAtual } from '@/features/autenticacao/api';
import {
  inicioDoPerfil,
  ROTULO_PERFIL,
  VEEM_O_DASHBOARD,
} from '@/features/autenticacao/tipos';

/**
 * `/painel` leva cada perfil à sua área. A gestão fica aqui, com o caminho do dashboard (fora do
 * Next, não dá para redirecionar até ele); perfil sem nada fica com o aviso.
 */
async function Inicio() {
  const r = await usuarioAtual();
  if (!r.ok) return <EstadoErro falha={r.falha} />;
  const { nome, perfil, trocaSenhaPendente } = r.dados;
  if (trocaSenhaPendente) redirect(TROCAR_SENHA);
  const inicio = inicioDoPerfil(perfil);
  if (inicio !== '/painel') redirect(inicio);

  if (VEEM_O_DASHBOARD.includes(perfil))
    return (
      <>
        <CabecalhoPagina
          titulo={`Olá, ${nome}`}
          descricao="Os indicadores de atendimento (volume por canal e por assunto, satisfação, canal digital e qualidade dos dados) ficam no dashboard, que abre em página própria."
        />
        <Stack direction="row" spacing={1.5} sx={{ alignSelf: 'flex-start' }}>
          {/* `<a>`, não o next/link: o dashboard é outro servidor. */}
          <Button
            component="a"
            href={enderecoDoDashboard()}
            variant="contained"
          >
            Abrir o dashboard
          </Button>
          <BotaoLink href="/painel/conta" variant="outlined">
            Minha conta
          </BotaoLink>
        </Stack>
      </>
    );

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

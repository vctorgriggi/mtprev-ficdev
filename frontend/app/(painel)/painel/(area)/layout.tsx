import Skeleton from '@mui/material/Skeleton';
import { Suspense } from 'react';

import { MolduraPainel } from '@/core/painel/moldura';
import { areasDaSessao, dashboardDaSessao } from '@/features/autenticacao/api';

import { Assistente } from './_componentes/assistente';
import { ContaUsuario } from './_componentes/conta-usuario';
import { FONTE_DOS_SELOS, selosDaSessao } from './_componentes/selos';

/** Área logada: a moldura com menu; a tela de entrada fica fora dela. */
export default function LayoutArea({ children }: LayoutProps<'/painel'>) {
  return (
    <MolduraPainel
      areas={areasDaSessao()}
      dashboard={dashboardDaSessao()}
      selos={selosDaSessao()}
      fonteDosSelos={FONTE_DOS_SELOS}
      ajuda={<Assistente />}
      usuario={
        // O lugar do avatar, para a barra não mudar de largura quando a conta chega.
        <Suspense
          fallback={
            <Skeleton
              variant="circular"
              width={32}
              height={32}
              // Sobre a barra petróleo, o cinza padrão do esqueleto some.
              sx={{ m: '5px', bgcolor: 'rgba(255, 255, 255, 0.24)' }}
            />
          }
        >
          <ContaUsuario />
        </Suspense>
      }
    >
      {children}
    </MolduraPainel>
  );
}

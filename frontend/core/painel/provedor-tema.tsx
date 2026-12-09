'use client';

import CssBaseline from '@mui/material/CssBaseline';
import { ThemeProvider } from '@mui/material/styles';
import type { ReactNode } from 'react';

import { CHAVE_TEMA } from '@/core/lib/preferencias';

import { HostDeAvisos } from './avisos';
import { tema } from './tema';

export function ProvedorTema({ children }: { children: ReactNode }) {
  return (
    <ThemeProvider
      theme={tema}
      defaultMode="system"
      modeStorageKey={CHAVE_TEMA}
      disableTransitionOnChange
    >
      <CssBaseline />
      {children}
      <HostDeAvisos />
    </ThemeProvider>
  );
}

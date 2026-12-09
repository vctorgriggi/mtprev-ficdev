'use client';

import { useColorScheme } from '@mui/material/styles';
import { toast, Toaster } from 'sonner';

/** Confirma o que deu certo; some sozinho. Erro de formulário fica no formulário, não aqui. */
export const avisarSucesso = (mensagem: string) => toast.success(mensagem);

/** Falha de uma ação sem formulário onde mostrá-la (baixar, reprocessar, confirmar). */
export const avisarErro = (mensagem: string) => toast.error(mensagem);

/**
 * Onde os avisos aparecem: no alto, à direita, logo abaixo da barra do painel (64px; 56px no
 * celular). Embaixo ficam a barra de decisão da ficha e a paginação das listas.
 */
export function HostDeAvisos() {
  const { mode, systemMode } = useColorScheme();
  const esquema = (mode === 'system' ? systemMode : mode) ?? 'light';
  return (
    <Toaster
      theme={esquema}
      position="top-right"
      offset={{ top: 72 }}
      mobileOffset={{ top: 64 }}
      richColors
      closeButton
      toastOptions={{ style: { fontFamily: 'inherit' } }}
    />
  );
}

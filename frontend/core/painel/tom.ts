import type { Tom } from '@/core/lib/tipos';

type CorChip = 'info' | 'warning' | 'success' | 'error' | 'default';

/** O tom do domínio na paleta do MUI. */
export const COR_DO_TOM: Record<Tom, CorChip> = {
  info: 'info',
  warning: 'warning',
  success: 'success',
  danger: 'error',
  neutral: 'default',
};

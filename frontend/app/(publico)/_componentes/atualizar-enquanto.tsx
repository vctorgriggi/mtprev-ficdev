'use client';

import { useRouter } from 'next/navigation';
import { useEffect } from 'react';

/**
 * Relê a página no servidor de tempos em tempos enquanto `ativo`. A consulta vai pelo servidor,
 * com o código guardado no cookie: o navegador não refaz a chamada nem vê o código de novo.
 */
export function AtualizarEnquanto({
  ativo,
  intervaloMs,
}: {
  ativo: boolean;
  intervaloMs: number;
}) {
  const router = useRouter();
  useEffect(() => {
    if (!ativo) return;
    const id = setInterval(() => router.refresh(), intervaloMs);
    return () => clearInterval(id);
  }, [ativo, intervaloMs, router]);
  return null;
}

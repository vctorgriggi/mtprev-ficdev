'use client';

import { useRouter } from 'next/navigation';
import { useEffect } from 'react';

const INTERVALO_MS = 5000;

/** Enquanto o worker trabalha no documento, a ficha se relê sozinha; some quando ele conclui. */
export function AtualizarEnquantoNaFila() {
  const router = useRouter();
  useEffect(() => {
    const id = setInterval(() => router.refresh(), INTERVALO_MS);
    return () => clearInterval(id);
  }, [router]);
  return null;
}

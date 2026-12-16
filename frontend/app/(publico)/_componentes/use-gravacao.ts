import { useEffect, useRef, useState, useSyncExternalStore } from 'react';

import { formatoDaGravacao } from '@/features/solicitacoes/gravacao';

type Estado =
  | { tipo: 'parado' }
  | { tipo: 'pedindo' }
  | { tipo: 'gravando'; segundos: number };

const formato = () =>
  formatoDaGravacao((m) => MediaRecorder.isTypeSupported(m));

const podeGravar = () =>
  typeof MediaRecorder !== 'undefined' &&
  Boolean(navigator.mediaDevices?.getUserMedia) &&
  formato() !== null;

// O suporte do navegador não muda com a página aberta: não há o que assinar.
const semAssinatura = () => () => {};

/**
 * O microfone: pede a permissão, grava até `maximoS` e entrega o arquivo. Quem usa decide o que
 * fazer com ele: anexar ao pedido ou transformar em pergunta.
 */
export function useGravacao({
  maximoS,
  aoTerminar,
  aoFalhar,
}: {
  maximoS: number;
  aoTerminar: (arquivo: File) => void;
  aoFalhar: (mensagem: string) => void;
}) {
  // `MediaRecorder` só existe no navegador: no servidor o componente nasce escondido.
  const suportado = useSyncExternalStore(
    semAssinatura,
    podeGravar,
    () => false,
  );
  const [estado, setEstado] = useState<Estado>({ tipo: 'parado' });
  const gravador = useRef<MediaRecorder | null>(null);
  const descartar = useRef(false);
  const montado = useRef(true);

  useEffect(() => {
    montado.current = true;
    return () => {
      montado.current = false;
      descartar.current = true;
      gravador.current?.stream.getTracks().forEach((t) => t.stop());
    };
  }, []);

  const gravando = estado.tipo === 'gravando';
  useEffect(() => {
    if (!gravando) return;
    const inicio = Date.now();
    const relogio = setInterval(() => {
      const segundos = (Date.now() - inicio) / 1000;
      if (segundos >= maximoS) parar();
      // O `onstop` pode chegar entre dois tiques: o relógio não desfaz a gravação pronta.
      else
        setEstado((e) =>
          e.tipo === 'gravando' ? { tipo: 'gravando', segundos } : e,
        );
    }, 250);
    return () => clearInterval(relogio);
  }, [gravando, maximoS]);

  function parar() {
    if (gravador.current?.state === 'recording') gravador.current.stop();
  }

  function cancelar() {
    descartar.current = true;
    parar();
  }

  async function gravar() {
    const escolhido = formato();
    if (!escolhido) return;
    // Na primeira vez o navegador pergunta pelo microfone, e nada muda na página: sem este
    // estado, um segundo clique abriria um segundo microfone que ninguém mais fecharia.
    setEstado({ tipo: 'pedindo' });
    let fluxo: MediaStream;
    try {
      fluxo = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      if (!montado.current) return;
      setEstado({ tipo: 'parado' });
      aoFalhar(
        'Não foi possível usar o microfone. Confira se o navegador tem permissão para usá-lo.',
      );
      return;
    }
    if (!montado.current) {
      fluxo.getTracks().forEach((t) => t.stop());
      return;
    }
    const partes: Blob[] = [];
    descartar.current = false;
    const g = new MediaRecorder(fluxo, { mimeType: escolhido.mime });
    g.ondataavailable = (e) => partes.push(e.data);
    g.onstop = () => {
      fluxo.getTracks().forEach((t) => t.stop());
      if (montado.current) setEstado({ tipo: 'parado' });
      if (descartar.current) return;
      aoTerminar(
        new File(
          partes,
          `gravacao-${new Date().toISOString().slice(0, 19).replace(/\D/g, '')}${escolhido.extensao}`,
          { type: escolhido.mime.split(';')[0] },
        ),
      );
    };
    gravador.current = g;
    g.start();
    setEstado({ tipo: 'gravando', segundos: 0 });
  }

  return { suportado, estado, gravar, parar, cancelar };
}

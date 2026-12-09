'use client';

import { useEffect, useRef, useState, useSyncExternalStore } from 'react';

import { classeBotao, DICA, ROTULO } from '@/core/publico/estilos';
import {
  duracao,
  formatoDaGravacao,
  GRAVACAO_MAXIMA_S,
} from '@/features/solicitacoes/gravacao';

type Estado =
  | { tipo: 'parado' }
  | { tipo: 'gravando'; segundos: number }
  | { tipo: 'gravado'; arquivo: File; url: string }
  | { tipo: 'erro'; mensagem: string };

const podeGravar = () =>
  typeof MediaRecorder !== 'undefined' &&
  Boolean(navigator.mediaDevices?.getUserMedia) &&
  formatoDaGravacao((m) => MediaRecorder.isTypeSupported(m)) !== null;

// O suporte do navegador não muda com a página aberta: não há o que assinar.
const semAssinatura = () => () => {};

/**
 * Grava um áudio pelo microfone e o envia como mais um item do campo `arquivos`: a ação do
 * formulário recebe a gravação como qualquer anexo. Sem suporte no navegador, não aparece.
 */
export function GravadorDeAudio() {
  // `MediaRecorder` só existe no navegador: no servidor o componente nasce escondido.
  const suportado = useSyncExternalStore(
    semAssinatura,
    podeGravar,
    () => false,
  );
  const [estado, setEstado] = useState<Estado>({ tipo: 'parado' });
  const gravador = useRef<MediaRecorder | null>(null);
  const campo = useRef<HTMLInputElement>(null);

  // O formulário se limpa depois de cada envio; a gravação continua valendo até ser descartada.
  useEffect(() => {
    if (!campo.current) return;
    const dados = new DataTransfer();
    if (estado.tipo === 'gravado') dados.items.add(estado.arquivo);
    campo.current.files = dados.files;
  });

  useEffect(
    () => () => {
      gravador.current?.stream.getTracks().forEach((t) => t.stop());
    },
    [],
  );

  useEffect(() => {
    if (estado.tipo !== 'gravado') return;
    const { url } = estado;
    return () => URL.revokeObjectURL(url);
  }, [estado]);

  const emGravacao = estado.tipo === 'gravando';
  useEffect(() => {
    if (!emGravacao) return;
    const inicio = Date.now();
    const relogio = setInterval(() => {
      const segundos = (Date.now() - inicio) / 1000;
      if (segundos >= GRAVACAO_MAXIMA_S) gravador.current?.stop();
      // O `onstop` pode chegar entre dois tiques: o relógio não desfaz a gravação pronta.
      else
        setEstado((e) =>
          e.tipo === 'gravando' ? { tipo: 'gravando', segundos } : e,
        );
    }, 250);
    return () => clearInterval(relogio);
  }, [emGravacao]);

  async function gravar() {
    const formato = formatoDaGravacao((m) => MediaRecorder.isTypeSupported(m));
    if (!formato) return;
    let fluxo: MediaStream;
    try {
      fluxo = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setEstado({
        tipo: 'erro',
        mensagem:
          'Não foi possível usar o microfone. Confira se o navegador tem permissão para usá-lo.',
      });
      return;
    }
    const partes: Blob[] = [];
    const g = new MediaRecorder(fluxo, { mimeType: formato.mime });
    g.ondataavailable = (e) => partes.push(e.data);
    g.onstop = () => {
      fluxo.getTracks().forEach((t) => t.stop());
      const arquivo = new File(
        partes,
        `gravacao-${new Date().toISOString().slice(0, 19).replace(/\D/g, '')}${formato.extensao}`,
        { type: formato.mime.split(';')[0] },
      );
      setEstado({
        tipo: 'gravado',
        arquivo,
        url: URL.createObjectURL(arquivo),
      });
    };
    gravador.current = g;
    g.start();
    setEstado({ tipo: 'gravando', segundos: 0 });
  }

  if (!suportado) return null;
  return (
    <div>
      <p id="gravacao-rotulo" className={ROTULO}>
        Áudio <span className="font-normal text-text-muted">(opcional)</span>
      </p>
      <p id="gravacao-dica" className={DICA}>
        Se preferir, explique por voz, em até {GRAVACAO_MAXIMA_S / 60} minutos.
        O áudio vai junto com os documentos.
      </p>
      <input
        ref={campo}
        type="file"
        name="arquivos"
        hidden
        tabIndex={-1}
        aria-hidden="true"
      />
      <div
        className="mt-2 flex flex-wrap items-center gap-3"
        aria-live="polite"
      >
        {estado.tipo === 'gravando' ? (
          <>
            <button
              type="button"
              onClick={() => gravador.current?.stop()}
              className={classeBotao()}
            >
              Parar gravação
            </button>
            <span className="inline-flex items-center gap-2 text-sm font-semibold text-danger">
              <span
                className="size-2.5 animate-pulse rounded-full bg-danger"
                aria-hidden="true"
              />
              Gravando {duracao(estado.segundos)}
            </span>
          </>
        ) : estado.tipo === 'gravado' ? (
          <>
            <audio
              controls
              src={estado.url}
              aria-label="Sua gravação"
              className="w-full max-w-sm"
            />
            <button
              type="button"
              onClick={() => setEstado({ tipo: 'parado' })}
              className={classeBotao('ghost')}
            >
              Descartar
            </button>
          </>
        ) : (
          <button
            type="button"
            onClick={gravar}
            aria-describedby="gravacao-dica"
            className={classeBotao('ghost')}
          >
            Gravar áudio
          </button>
        )}
      </div>
      {estado.tipo === 'erro' && (
        <p className="mt-1.5 text-sm font-semibold text-danger">
          {estado.mensagem}
        </p>
      )}
    </div>
  );
}

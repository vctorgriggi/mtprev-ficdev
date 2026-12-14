'use client';

import {
  useEffect,
  useId,
  useRef,
  useState,
  useSyncExternalStore,
} from 'react';

import { classeBotao, DICA, ROTULO } from '@/core/publico/estilos';
import {
  ANEXO_MAX_BYTES,
  enumerar,
  EXTENSOES_AUDIO,
  LIMITE_POR_ANEXO,
} from '@/features/solicitacoes/anexos';
import {
  duracao,
  formatoDaGravacao,
  GRAVACAO_MAXIMA_S,
} from '@/features/solicitacoes/gravacao';

type Estado =
  | { tipo: 'parado' }
  | { tipo: 'pedindo' }
  | { tipo: 'gravando'; segundos: number }
  | { tipo: 'gravado'; arquivo: File; url: string }
  | { tipo: 'erro'; mensagem: string };

/** O que o formulário precisa saber: gravando bloqueia o envio; gravado ocupa um anexo. */
export type SituacaoDoGravador = 'vazio' | 'gravando' | 'gravado';

const situacao = (e: Estado): SituacaoDoGravador =>
  e.tipo === 'pedindo' || e.tipo === 'gravando'
    ? 'gravando'
    : e.tipo === 'gravado'
      ? 'gravado'
      : 'vazio';

const ANUNCIO: Record<Estado['tipo'], string> = {
  parado: '',
  pedindo: '',
  gravando: 'Gravação iniciada.',
  gravado: 'Gravação pronta. Ouça antes de enviar, ou descarte.',
  erro: '',
};

const podeGravar = () =>
  typeof MediaRecorder !== 'undefined' &&
  Boolean(navigator.mediaDevices?.getUserMedia) &&
  formatoDaGravacao((m) => MediaRecorder.isTypeSupported(m)) !== null;

// O suporte do navegador não muda com a página aberta: não há o que assinar.
const semAssinatura = () => () => {};

/**
 * Grava um áudio pelo microfone ou aceita um arquivo de áudio já gravado, enviando-o no campo
 * `arquivos`. Fica antes do campo de documentos, para o áudio ser o primeiro anexo: a conferência
 * do limite recusa os últimos, que são os documentos que a pessoa pode trocar.
 */
export function GravadorDeAudio({
  aoMudar,
  dica,
  opcional = true,
}: {
  aoMudar: (s: SituacaoDoGravador) => void;
  dica?: string;
  opcional?: boolean;
}) {
  // O formulário da página e o da conversa podem estar na tela juntos: os ids não se repetem.
  const idDoGravador = useId();
  // `MediaRecorder` só existe no navegador: no servidor o componente nasce escondido.
  const suportado = useSyncExternalStore(
    semAssinatura,
    podeGravar,
    () => false,
  );
  const [estado, setEstado] = useState<Estado>({ tipo: 'parado' });
  const gravador = useRef<MediaRecorder | null>(null);
  const campo = useRef<HTMLInputElement>(null);
  const seletor = useRef<HTMLInputElement>(null);
  const montado = useRef(true);
  // Quem usou um botão daqui continua no gravador: o botão some e o foco vai para o seguinte.
  const focoAqui = useRef(false);
  const parar = useRef<HTMLButtonElement>(null);
  const ouvir = useRef<HTMLAudioElement>(null);
  const iniciar = useRef<HTMLButtonElement>(null);

  // O formulário se limpa depois de cada envio; a gravação continua valendo até ser descartada.
  useEffect(() => {
    if (!campo.current) return;
    const dados = new DataTransfer();
    if (estado.tipo === 'gravado') dados.items.add(estado.arquivo);
    campo.current.files = dados.files;
  });

  const atual = situacao(estado);
  useEffect(() => aoMudar(atual), [atual, aoMudar]);

  useEffect(() => {
    if (!focoAqui.current) return;
    if (estado.tipo === 'gravando') parar.current?.focus();
    else if (estado.tipo === 'gravado') ouvir.current?.focus();
    else if (estado.tipo !== 'pedindo') iniciar.current?.focus();
  }, [estado.tipo]);

  useEffect(() => {
    montado.current = true;
    return () => {
      montado.current = false;
      gravador.current?.stream.getTracks().forEach((t) => t.stop());
    };
  }, []);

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
    focoAqui.current = true;
    // Na primeira vez o navegador pergunta pelo microfone, e nada muda na página: sem este
    // estado, um segundo clique abriria um segundo microfone que ninguém mais fecharia.
    setEstado({ tipo: 'pedindo' });
    let fluxo: MediaStream;
    try {
      fluxo = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      if (montado.current)
        setEstado({
          tipo: 'erro',
          mensagem:
            'Não foi possível usar o microfone. Confira se o navegador tem permissão para usá-lo.',
        });
      return;
    }
    if (!montado.current) {
      fluxo.getTracks().forEach((t) => t.stop());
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

  function escolherArquivo(arquivo: File | undefined) {
    if (!arquivo) return;
    const ponto = arquivo.name.lastIndexOf('.');
    const ext = ponto < 0 ? '' : arquivo.name.slice(ponto).toLowerCase();
    if (!(EXTENSOES_AUDIO as readonly string[]).includes(ext)) {
      setEstado({
        tipo: 'erro',
        mensagem: `Envie um áudio em ${enumerar(EXTENSOES_AUDIO)}.`,
      });
      return;
    }
    if (arquivo.size === 0) {
      setEstado({ tipo: 'erro', mensagem: 'O arquivo de áudio está vazio.' });
      return;
    }
    if (arquivo.size > ANEXO_MAX_BYTES) {
      setEstado({
        tipo: 'erro',
        mensagem: `O áudio passa de ${LIMITE_POR_ANEXO}.`,
      });
      return;
    }
    setEstado({
      tipo: 'gravado',
      arquivo,
      url: URL.createObjectURL(arquivo),
    });
  }

  return (
    <div role="group" aria-labelledby={`${idDoGravador}-rotulo`}>
      <p id={`${idDoGravador}-rotulo`} className={ROTULO}>
        Áudio{' '}
        {opcional && (
          <span className="font-normal text-text-muted">(opcional)</span>
        )}
      </p>
      <p id={`${idDoGravador}-dica`} className={DICA}>
        {dica ??
          `Se preferir, explique por voz (gravando em até ${GRAVACAO_MAXIMA_S / 60} minutos ou enviando um arquivo de áudio).`}
      </p>
      <input
        ref={campo}
        type="file"
        name="arquivos"
        hidden
        tabIndex={-1}
        aria-hidden="true"
      />
      <input
        ref={seletor}
        type="file"
        accept={EXTENSOES_AUDIO.join(',')}
        hidden
        onChange={(e) => {
          escolherArquivo(e.target.files?.[0]);
          e.target.value = '';
        }}
      />
      {/* Só o início e o fim são anunciados; o relógio ficaria falando a cada segundo. */}
      <p className="sr-only" aria-live="polite">
        {ANUNCIO[estado.tipo]}
      </p>
      <div className="mt-2 flex flex-wrap items-center gap-3">
        {estado.tipo === 'gravando' ? (
          <>
            <button
              ref={parar}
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
              ref={ouvir}
              controls
              src={estado.url}
              aria-label="Seu áudio"
              className="w-full max-w-sm"
            />
            <span className="text-xs text-text-muted">
              {estado.arquivo.name}
            </span>
            <button
              type="button"
              onClick={() => {
                focoAqui.current = true;
                setEstado({ tipo: 'parado' });
              }}
              className={classeBotao('ghost')}
            >
              Descartar
            </button>
          </>
        ) : (
          <>
            {suportado && (
              <button
                ref={iniciar}
                type="button"
                onClick={gravar}
                disabled={estado.tipo === 'pedindo'}
                aria-describedby={`${idDoGravador}-dica`}
                className={classeBotao('ghost')}
              >
                {estado.tipo === 'pedindo'
                  ? 'Aguardando o microfone…'
                  : 'Gravar áudio'}
              </button>
            )}
            <button
              type="button"
              onClick={() => seletor.current?.click()}
              disabled={estado.tipo === 'pedindo'}
              aria-describedby={`${idDoGravador}-dica`}
              className={classeBotao('ghost')}
            >
              Enviar arquivo de áudio
            </button>
          </>
        )}
      </div>
      {estado.tipo === 'erro' && (
        <p role="alert" className="mt-1.5 text-sm font-semibold text-danger">
          {estado.mensagem}
        </p>
      )}
    </div>
  );
}

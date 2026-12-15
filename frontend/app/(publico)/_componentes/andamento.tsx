import type { ReactNode } from 'react';

import { dataHora } from '@/core/lib/formatos';
import type { Resultado } from '@/core/lib/resultado';
import { Aviso, FichaSecao, Pill } from '@/core/publico/blocos';
import { DICA, ROTULO } from '@/core/publico/estilos';
import type { Servico } from '@/features/servicos/tipos';
import {
  type Andamento,
  type Etapa,
  ROTULO_ETAPA,
  TOM_ETAPA,
} from '@/features/solicitacoes/tipos';

import { AssistenteNoPedido } from './assistente-no-pedido';
import {
  type AcaoComplementacao,
  FormularioComplementacao,
} from './complementacao';

/** O que acontece a seguir, em cada etapa; na complementação, o formulário diz. */
const PROXIMO_PASSO: Partial<Record<Etapa, string>> = {
  protocolado:
    'O pedido chegou ao MTPrev. O assistente do MTPrev lê o pedido e os arquivos e prepara o material; um servidor confere tudo antes de responder.',
  em_analise:
    'Um servidor do MTPrev analisa o pedido com o material que o assistente preparou. Se faltar algum documento, o pedido aparece aqui como "Aguardando complementação". A resposta também aparece aqui.',
};

export function ComplementacaoEnviada() {
  return (
    <Aviso
      tom="sucesso"
      titulo="Complementação enviada"
      id="complementacao-enviada"
    >
      <p>
        Recebemos o que você enviou. O pedido voltou para análise; acompanhe por
        aqui.
      </p>
    </Aviso>
  );
}

/** Serviço, etapa, quando abriu e o que vem a seguir. */
export function ResumoDoPedido({
  andamento: a,
  servico,
}: {
  andamento: Andamento;
  servico: Resultado<Servico>;
}) {
  const nome = servico.ok ? servico.dados.nome : a.servico;
  const prazo = servico.ok ? servico.dados.prazo : null;
  return (
    <>
      <p className="text-xl font-bold text-text-strong">{nome}</p>
      <div className="mt-3 flex flex-wrap items-center gap-3">
        <Pill tom={TOM_ETAPA[a.etapa]}>{ROTULO_ETAPA[a.etapa]}</Pill>
        <span className="text-sm text-text-muted">
          Aberto em {dataHora(a.criadaEm)}
        </span>
      </div>
      {PROXIMO_PASSO[a.etapa] && (
        <p className="mt-4 text-pretty text-text-strong">
          {PROXIMO_PASSO[a.etapa]}
        </p>
      )}
      {prazo && a.etapa !== 'respondido' && (
        <p className="mt-2 text-sm text-pretty text-text-muted">
          Prazo informado pelo MTPrev para este serviço: {prazo}.
        </p>
      )}
    </>
  );
}

/** Resposta aprovada, o que falta, o formulário para enviar o que falta e as etapas. */
export function DetalhesDoPedido({
  andamento: a,
  complementar,
  audioDaResposta,
  aposResposta,
}: {
  andamento: Andamento;
  complementar: AcaoComplementacao;
  /** Onde ouvir a resposta; só a área do segurado oferece. */
  audioDaResposta?: string;
  /** O que vem logo depois da resposta, como a avaliação na área do segurado. */
  aposResposta?: ReactNode;
}) {
  return (
    <>
      {a.resposta && (
        <FichaSecao id="resposta" titulo="Resposta do MTPrev">
          {audioDaResposta && (
            <div className="mb-5 max-w-md">
              <p id="ouvir-resposta" className={ROTULO}>
                Ouvir a resposta
              </p>
              {/* `none`: o áudio só é gerado quando a pessoa aperta o play. */}
              <audio
                controls
                preload="none"
                src={audioDaResposta}
                aria-labelledby="ouvir-resposta"
                className="mt-1.5 w-full"
              />
              <p className={`mt-1 ${DICA}`}>
                Leitura feita por voz sintética, a partir do texto abaixo.
              </p>
            </div>
          )}
          <p className="whitespace-pre-line text-text-strong">{a.resposta}</p>
          {a.fontes.length > 0 && (
            <div className="mt-5">
              <p className="text-sm font-semibold text-text-muted">
                Com base em
              </p>
              <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-text-muted">
                {a.fontes.map((f, i) => (
                  <li key={`${f}-${i}`}>{f}</li>
                ))}
              </ul>
            </div>
          )}
        </FichaSecao>
      )}
      {aposResposta}
      {a.pendencias.length > 0 && (
        <Aviso tom="atencao" titulo="O que falta" id="pendencias">
          <ul className="list-disc space-y-1 pl-5">
            {a.pendencias.map((p, i) => (
              <li key={`${p}-${i}`}>{p}</li>
            ))}
          </ul>
        </Aviso>
      )}
      {a.etapa === 'aguardando_complementacao' && (
        <FichaSecao
          id="complementar"
          titulo="Enviar o que falta"
          lead="Quando você enviar, o pedido volta para análise. Um servidor do MTPrev confere tudo antes de responder."
        >
          <FormularioComplementacao acao={complementar} />
        </FichaSecao>
      )}
      <div className="mt-subsection">
        <AssistenteNoPedido assistente={a.assistente} />
      </div>
      <FichaSecao id="etapas" titulo="Etapas">
        <ol className="space-y-4 border-l-2 border-border pl-5">
          {a.etapas.map((e, i) => (
            <li key={`${e.etapa}-${i}`} className="relative">
              <span
                className="absolute top-1.5 -left-[1.6rem] size-3 rounded-full bg-primary"
                aria-hidden="true"
              />
              <p className="font-semibold text-text-strong">
                {ROTULO_ETAPA[e.etapa]}
              </p>
              <p className="text-sm text-text-muted">{dataHora(e.em)}</p>
            </li>
          ))}
        </ol>
      </FichaSecao>
    </>
  );
}

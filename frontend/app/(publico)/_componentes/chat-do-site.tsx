import { Suspense } from 'react';

import { listarServicos } from '@/features/servicos/api';

import { ChatFlutuante } from './chat-flutuante';

async function ComCatalogo() {
  const r = await listarServicos();
  // Só a pergunta de exemplo de cada serviço desce ao navegador; sem catálogo, ficam as gerais.
  const perguntas = r.ok
    ? Object.fromEntries(r.dados.map((s) => [s.codigo, s.perguntaExemplo]))
    : {};
  return <ChatFlutuante perguntaDoServico={perguntas} />;
}

/** O botão aparece quando o catálogo chega: o caminho da página só se lê dentro do Suspense. */
export function ChatDoSite() {
  return (
    <Suspense fallback={null}>
      <ComCatalogo />
    </Suspense>
  );
}

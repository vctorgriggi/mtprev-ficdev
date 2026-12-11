import { Suspense } from 'react';

import { listarServicos } from '@/features/servicos/api';
import { servicosDoPedido } from '@/features/servicos/tipos';

import { ChatFlutuante } from './chat-flutuante';

async function ComCatalogo() {
  const r = await listarServicos();
  // Descem ao navegador a pergunta de exemplo de cada serviço e, para o pedido na conversa, o
  // nome e os documentos. Sem catálogo, ficam as perguntas gerais e o formulário do site.
  const perguntas = r.ok
    ? Object.fromEntries(r.dados.map((s) => [s.codigo, s.perguntaExemplo]))
    : {};
  return (
    <ChatFlutuante
      perguntaDoServico={perguntas}
      servicos={r.ok ? servicosDoPedido(r.dados) : []}
    />
  );
}

/** O botão aparece quando o catálogo chega: o caminho da página só se lê dentro do Suspense. */
export function ChatDoSite() {
  return (
    <Suspense fallback={null}>
      <ComCatalogo />
    </Suspense>
  );
}

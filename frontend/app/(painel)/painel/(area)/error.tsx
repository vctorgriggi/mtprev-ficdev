'use client';

import { TentarDeNovo } from '@/core/painel/tentar-de-novo';
import { EstadoErro } from '@/core/painel/textos';

/** Falha inesperada numa tela do painel: a moldura e o menu ficam, e dá para tentar de novo. */
export default function ErroNaArea({ retry }: { retry: () => void }) {
  return (
    <EstadoErro
      mensagem="Algo deu errado ao montar esta tela. Se continuar, avise a equipe do painel."
      acao={<TentarDeNovo aoTentar={retry} />}
    />
  );
}

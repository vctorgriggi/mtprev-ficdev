import type { Metadata } from 'next';

import { CartaoAcesso } from '../_componentes/cartao-acesso';

import { FormularioEntrada } from './formulario';

export const metadata: Metadata = { title: 'Entrar' };

export default function PaginaEntrar() {
  return (
    <CartaoAcesso
      titulo="Entrar no painel"
      descricao="Painel de atendimento do MTPrev, para servidores."
    >
      <FormularioEntrada />
    </CartaoAcesso>
  );
}

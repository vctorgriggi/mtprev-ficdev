import type { Metadata } from 'next';

import { CartaoAcesso } from '../_componentes/cartao-acesso';
import { FormularioSenha } from '../_componentes/formulario-senha';

export const metadata: Metadata = { title: 'Criar senha' };

export default function PaginaTrocarSenha() {
  return (
    <CartaoAcesso
      titulo="Crie a sua senha"
      descricao="Você entrou com a senha temporária que recebeu. Crie uma senha sua para continuar."
    >
      <FormularioSenha obrigatoria />
    </CartaoAcesso>
  );
}

import { usuarioAtual } from '@/features/autenticacao/api';
import { PERFIS, ROTULO_PERFIL } from '@/features/autenticacao/tipos';

import { MenuConta } from './menu-conta';

/** Lê a sessão no servidor; sem sessão válida, `usuarioAtual` já manda para o login. */
export async function ContaUsuario() {
  const r = await usuarioAtual();
  if (!r.ok) return null;
  return (
    <MenuConta
      nome={r.dados.nome}
      perfil={ROTULO_PERFIL[r.dados.perfil]}
      trocaPara={
        r.dados.demonstracao ? PERFIS.filter((p) => p !== r.dados.perfil) : []
      }
    />
  );
}

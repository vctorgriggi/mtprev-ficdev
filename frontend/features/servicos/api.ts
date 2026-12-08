import 'server-only';

import { chamarApi, falhaPorStatus } from '@/core/api/cliente';
import { falha, type Resultado, sucesso } from '@/core/lib/resultado';

import { paraServico, type ServicoCru } from './mapper';
import { ehCodigoServico, type NomesServico, type Servico } from './tipos';

export async function listarServicos(): Promise<Resultado<Servico[]>> {
  const r = await chamarApi<ServicoCru[]>('/servicos');
  return r.ok ? sucesso(r.dados.map(paraServico)) : r;
}

export async function obterServico(
  codigo: string,
): Promise<Resultado<Servico>> {
  // Só código conhecido entra no caminho da API.
  if (!ehCodigoServico(codigo)) return falha(falhaPorStatus(404));
  const r = await chamarApi<ServicoCru>(`/servicos/${codigo}`);
  return r.ok ? sucesso(paraServico(r.dados)) : r;
}

/** Nome por código. Se o catálogo falhar, volta vazio e a tela mostra o código. */
export async function nomesDosServicos(): Promise<NomesServico> {
  const r = await listarServicos();
  return r.ok ? Object.fromEntries(r.dados.map((s) => [s.codigo, s.nome])) : {};
}

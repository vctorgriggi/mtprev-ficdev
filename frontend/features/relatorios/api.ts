import 'server-only';

import { chamarApiDoPainel, falhaPorStatus } from '@/core/api/cliente';
import { falha, type Resultado, sucesso } from '@/core/lib/resultado';

import {
  type DecisaoCru,
  type EdicaoCru,
  paraCru,
  paraQuadro,
  paraRelatorio,
  paraResumo,
  type RelatorioCru,
  type ResumoRelatorioCru,
} from './mapper';
import {
  type Decisao,
  type Filtros,
  GERACAO,
  ID_RELATORIO,
  type Relatorio,
  type ResumoRelatorio,
} from './tipos';

// A tela só oferece o que cabe na situação; o 409 é a situação que mudou entre a leitura e o clique.
const MUDOU =
  'O relatório mudou enquanto você o via. Atualize a página e confira.';
// 502, 503 e 504 na geração: o modelo falhou, citou número fora dos quadros duas vezes ou demorou.
const NAO_GEROU =
  'Não foi possível produzir a minuta agora. Nada foi gravado; tente de novo em instantes.';

function naGeracao(r: Resultado<RelatorioCru>): Resultado<Relatorio> {
  if (r.ok) return sucesso(paraRelatorio(r.dados));
  if (r.falha.tipo === 'conflito')
    return falha({ tipo: 'conflito', mensagem: MUDOU });
  if (r.falha.tipo === 'indisponivel')
    return falha({ tipo: 'indisponivel', mensagem: NAO_GEROU });
  return r;
}

function noRelatorio(r: Resultado<RelatorioCru>): Resultado<Relatorio> {
  if (r.ok) return sucesso(paraRelatorio(r.dados));
  return r.falha.tipo === 'conflito'
    ? falha({ tipo: 'conflito', mensagem: MUDOU })
    : r;
}

const fora = () => falha(falhaPorStatus(404));
// O id chega de uma server action: o tipo `number` não vale em tempo de execução, e um texto
// no lugar mudaria o caminho na API.
const idValido = (id: unknown) => ID_RELATORIO.test(String(id));
// A chave também chega de uma server action; fora do formato, a geração segue sem ela.
const naConsulta = (geracao: unknown) =>
  typeof geracao === 'string' && GERACAO.test(geracao)
    ? `?${new URLSearchParams({ geracao })}`
    : '';

export async function listarRelatorios(): Promise<
  Resultado<ResumoRelatorio[]>
> {
  const r = await chamarApiDoPainel<ResumoRelatorioCru[]>('/relatorios');
  return r.ok ? sucesso(r.dados.map(paraResumo)) : r;
}

export async function obterRelatorio(
  id: string,
): Promise<Resultado<Relatorio>> {
  if (!ID_RELATORIO.test(id)) return fora();
  return noRelatorio(
    await chamarApiDoPainel<RelatorioCru>(`/relatorios/${id}`),
  );
}

/** Os assuntos que existem nos dados: as opções do filtro, como no dashboard. */
export async function assuntosDosDados(): Promise<Resultado<string[]>> {
  const r = await chamarApiDoPainel<Parameters<typeof paraQuadro>[0]>(
    '/indicadores/atendimentos_por_assunto',
  );
  if (!r.ok) return r;
  return sucesso(
    paraQuadro(r.dados)
      .linhas.map((l) => l.assunto)
      .filter((a): a is string => typeof a === 'string'),
  );
}

export async function gerarRelatorio(
  filtros: Filtros,
  geracao?: string,
): Promise<Resultado<Relatorio>> {
  return naGeracao(
    await chamarApiDoPainel<RelatorioCru>(`/relatorios${naConsulta(geracao)}`, {
      method: 'POST',
      body: JSON.stringify(paraCru(filtros)),
    }),
  );
}

export async function regerarRelatorio(
  id: number,
  geracao?: string,
): Promise<Resultado<Relatorio>> {
  if (!idValido(id)) return fora();
  return naGeracao(
    await chamarApiDoPainel<RelatorioCru>(
      `/relatorios/${id}/regerar${naConsulta(geracao)}`,
      {
        method: 'POST',
      },
    ),
  );
}

export async function editarTexto(
  id: number,
  texto: string,
): Promise<Resultado<Relatorio>> {
  if (!idValido(id)) return fora();
  const corpo: EdicaoCru = { texto };
  return noRelatorio(
    await chamarApiDoPainel<RelatorioCru>(`/relatorios/${id}/texto`, {
      method: 'PUT',
      body: JSON.stringify(corpo),
    }),
  );
}

export async function decidirRelatorio(
  id: number,
  decisao: Decisao,
  justificativa: string | null,
): Promise<Resultado<Relatorio>> {
  if (!idValido(id)) return fora();
  const corpo: DecisaoCru = { decisao, justificativa };
  return noRelatorio(
    await chamarApiDoPainel<RelatorioCru>(`/relatorios/${id}/decisao`, {
      method: 'POST',
      body: JSON.stringify(corpo),
    }),
  );
}

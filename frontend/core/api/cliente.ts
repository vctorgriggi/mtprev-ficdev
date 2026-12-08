import 'server-only';

import {
  type Falha,
  falha,
  type Resultado,
  sucesso,
} from '@/core/lib/resultado';

/** Só o servidor do Next fala com a API; o navegador nunca vê o endereço dela. */
const API_URL = process.env.API_URL ?? 'http://localhost:8000';

const FRASES: Record<Falha['tipo'], string> = {
  nao_encontrado: 'Não encontramos o que você procurou.',
  invalido: 'Algum dado enviado não foi aceito. Confira e tente de novo.',
  indisponivel:
    'O serviço está fora do ar no momento. Tente de novo em alguns minutos.',
};

export function falhaPorStatus(status: number | null): Falha {
  const tipo: Falha['tipo'] =
    status === 404
      ? 'nao_encontrado'
      : status === 422
        ? 'invalido'
        : 'indisponivel';
  return { tipo, mensagem: FRASES[tipo] };
}

/**
 * Chama a API e devolve `Resultado`. O tipo `T` é o formato CRU (do esquema gerado):
 * quem chama é o api.ts da feature, que o passa ao mapper.
 */
export async function chamarApi<T>(
  caminho: `/${string}`,
  init?: RequestInit,
): Promise<Resultado<T>> {
  let resposta: Response;
  try {
    resposta = await fetch(`${API_URL}${caminho}`, {
      ...init,
      headers: { 'content-type': 'application/json', ...init?.headers },
      cache: 'no-store',
    });
  } catch {
    return falha(falhaPorStatus(null));
  }
  if (!resposta.ok) return falha(falhaPorStatus(resposta.status));
  return sucesso((await resposta.json()) as T);
}

import 'server-only';

import { redirect } from 'next/navigation';

import { ENTRAR_NO_PAINEL } from '@/core/auth/cookie';
import { lerToken } from '@/core/auth/sessao';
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
  nao_autenticado: 'Sua sessão terminou. Entre de novo.',
  sem_permissao: 'O seu perfil não tem acesso a esta área.',
  muitas_tentativas:
    'Muitas tentativas seguidas. Espere alguns minutos e tente de novo.',
  indisponivel:
    'O serviço está fora do ar no momento. Tente de novo em alguns minutos.',
};

export function falhaPorStatus(status: number | null): Falha {
  const tipo: Falha['tipo'] =
    status === 404
      ? 'nao_encontrado'
      : status === 422
        ? 'invalido'
        : status === 401
          ? 'nao_autenticado'
          : status === 403
            ? 'sem_permissao'
            : status === 429
              ? 'muitas_tentativas'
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
  if (resposta.status === 204) return sucesso(undefined as T);
  return sucesso((await resposta.json()) as T);
}

/**
 * Chamada do painel: leva o token da sessão. Sem sessão, ou com sessão que a API recusou,
 * manda para o login; quem chama nunca precisa lembrar de checar.
 */
export async function chamarApiDoPainel<T>(
  caminho: `/${string}`,
  init?: RequestInit,
): Promise<Resultado<T>> {
  const token = await lerToken();
  if (!token) redirect(ENTRAR_NO_PAINEL);
  const r = await chamarApi<T>(caminho, {
    ...init,
    headers: { ...init?.headers, authorization: `Bearer ${token}` },
  });
  if (!r.ok && r.falha.tipo === 'nao_autenticado') redirect(ENTRAR_NO_PAINEL);
  return r;
}

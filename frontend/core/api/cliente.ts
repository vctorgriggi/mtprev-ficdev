import 'server-only';

import { redirect } from 'next/navigation';

import {
  ENTRAR_NA_AREA,
  ENTRAR_NO_PAINEL,
  TROCAR_SENHA,
} from '@/core/auth/cookie';
import { lerToken } from '@/core/auth/sessao';
import { lerTokenDoSegurado } from '@/core/auth/sessao-segurado';
import {
  type Falha,
  falha,
  type Resultado,
  sucesso,
} from '@/core/lib/resultado';

/** Só o servidor do Next fala com a API; o navegador nunca vê o endereço dela. */
const API_URL = process.env.API_URL ?? 'http://localhost:8000';

// O chatbot pode chamar o modelo duas vezes, cada uma com até 60 s (`tempo_limite_modelo_s` da
// API): passou disso, a API travou, e a tela diz que está fora do ar em vez de ficar pendurada.
export const ESPERA_MAXIMA_MS = 150_000;

const FRASES: Record<Falha['tipo'], string> = {
  nao_encontrado: 'Não encontramos o que você procurou.',
  invalido: 'Algum dado enviado não foi aceito. Confira e tente de novo.',
  nao_autenticado: 'Sua sessão terminou. Entre de novo.',
  sem_permissao: 'O seu perfil não tem acesso a esta área.',
  conflito:
    'Não foi possível fazer isso agora. Atualize a página e tente de novo.',
  senha_pendente: 'Troque a senha temporária para continuar.',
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
              : status === 409
                ? 'conflito'
                : status === 428
                  ? 'senha_pendente'
                  : 'indisponivel';
  return { tipo, mensagem: FRASES[tipo] };
}

async function buscar(
  caminho: `/${string}`,
  init?: RequestInit,
): Promise<Response | null> {
  // Com FormData, quem escreve o content-type é o fetch: ele leva o separador das partes.
  const json: Record<string, string> =
    init?.body instanceof FormData
      ? {}
      : { 'content-type': 'application/json' };
  try {
    const limite = AbortSignal.timeout(ESPERA_MAXIMA_MS);
    return await fetch(`${API_URL}${caminho}`, {
      ...init,
      headers: { ...json, ...init?.headers },
      cache: 'no-store',
      signal: init?.signal ? AbortSignal.any([init.signal, limite]) : limite,
    });
  } catch {
    return null;
  }
}

async function corpoDoErro(resposta: Response): Promise<unknown> {
  try {
    return ((await resposta.json()) as { detail?: unknown }).detail;
  } catch {
    return undefined;
  }
}

/**
 * Chama a API e devolve `Resultado`. O tipo `T` é o formato CRU (do esquema gerado):
 * quem chama é o api.ts da feature, que o passa ao mapper.
 */
export async function chamarApi<T>(
  caminho: `/${string}`,
  init?: RequestInit,
): Promise<Resultado<T>> {
  const resposta = await buscar(caminho, init);
  if (!resposta) return falha(falhaPorStatus(null));
  if (resposta.status === 422)
    return falha({
      ...falhaPorStatus(422),
      detalhe: await corpoDoErro(resposta),
    });
  if (!resposta.ok) return falha(falhaPorStatus(resposta.status));
  if (resposta.status === 204) return sucesso(undefined as T);
  try {
    return sucesso((await resposta.json()) as T);
  } catch {
    // Corpo cortado ou que não é JSON (um proxy no meio, a API caindo): nada é lançado.
    return falha(falhaPorStatus(null));
  }
}

async function token(): Promise<{ authorization: string }> {
  const t = await lerToken();
  if (!t) redirect(ENTRAR_NO_PAINEL);
  return { authorization: `Bearer ${t}` };
}

function seSessaoRecusada(f: Falha): void {
  if (f.tipo === 'nao_autenticado') redirect(ENTRAR_NO_PAINEL);
  if (f.tipo === 'senha_pendente') redirect(TROCAR_SENHA);
}

/**
 * Chamada do painel: leva o token da sessão. Sem sessão, ou com sessão que a API recusou,
 * manda para o login; com senha temporária, para a troca. Quem chama nunca precisa checar.
 */
export async function chamarApiDoPainel<T>(
  caminho: `/${string}`,
  init?: RequestInit,
): Promise<Resultado<T>> {
  const r = await chamarApi<T>(caminho, {
    ...init,
    headers: { ...init?.headers, ...(await token()) },
  });
  if (!r.ok) seSessaoRecusada(r.falha);
  return r;
}

async function tokenDoSegurado(): Promise<{ authorization: string }> {
  const t = await lerTokenDoSegurado();
  if (!t) redirect(ENTRAR_NA_AREA);
  return { authorization: `Bearer ${t}` };
}

/**
 * Chamada da área do segurado: leva o token do cookie da área, nunca o do painel. Sem sessão, ou
 * com sessão que a API recusou, manda para a entrada da área.
 */
export async function chamarApiDoSegurado<T>(
  caminho: `/${string}`,
  init?: RequestInit,
): Promise<Resultado<T>> {
  const r = await chamarApi<T>(caminho, {
    ...init,
    headers: { ...init?.headers, ...(await tokenDoSegurado()) },
  });
  if (!r.ok && r.falha.tipo === 'nao_autenticado') redirect(ENTRAR_NA_AREA);
  return r;
}

export const SESSAO_DA_AREA_TERMINOU =
  'Sua sessão terminou. Entre de novo na Área do segurado em outra aba e volte aqui para enviar: o que você escreveu continua no formulário; se escolheu arquivos, escolha-os de novo.';

/**
 * Envio de formulário da área do segurado. Sem sessão, devolve a falha em vez de redirecionar:
 * a action devolve à tela o que a pessoa escreveu, que um redirecionamento apagaria.
 */
export async function enviarComoSegurado<T>(
  caminho: `/${string}`,
  init: RequestInit,
): Promise<Resultado<T>> {
  const t = await lerTokenDoSegurado();
  const r = t
    ? await chamarApi<T>(caminho, {
        ...init,
        headers: { ...init.headers, authorization: `Bearer ${t}` },
      })
    : falha(falhaPorStatus(401));
  return !r.ok && r.falha.tipo === 'nao_autenticado'
    ? falha({ tipo: 'nao_autenticado', mensagem: SESSAO_DA_AREA_TERMINOU })
    : r;
}

/** Arquivo da área do segurado, sem ler o corpo: quem chama o repassa ao navegador. */
export async function baixarDoSegurado(
  caminho: `/${string}`,
): Promise<Resultado<Response>> {
  const resposta = await buscar(caminho, { headers: await tokenDoSegurado() });
  if (!resposta) return falha(falhaPorStatus(null));
  if (!resposta.ok) {
    const f = falhaPorStatus(resposta.status);
    if (f.tipo === 'nao_autenticado') redirect(ENTRAR_NA_AREA);
    return falha(f);
  }
  return sucesso(resposta);
}

/** Arquivo do painel, sem ler o corpo: quem chama o repassa ao navegador como veio. */
export async function baixarDoPainel(
  caminho: `/${string}`,
): Promise<Resultado<Response>> {
  const resposta = await buscar(caminho, { headers: await token() });
  if (!resposta) return falha(falhaPorStatus(null));
  if (!resposta.ok) {
    const f = falhaPorStatus(resposta.status);
    seSessaoRecusada(f);
    return falha(f);
  }
  return sucesso(resposta);
}

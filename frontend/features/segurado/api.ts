import 'server-only';

import { cache } from 'react';

import {
  baixarDoSegurado,
  chamarApi,
  chamarApiDoSegurado,
  enviarComoSegurado,
  falhaPorStatus,
} from '@/core/api/cliente';
import { lerTokenDoSegurado } from '@/core/auth/sessao-segurado';
import { falha, type Resultado, sucesso } from '@/core/lib/resultado';
import {
  avisoDoEnvio,
  COMPLEMENTACAO_FORA_DE_HORA,
  type Envio,
  formularioDoEnvio,
  paraEnvio,
} from '@/features/solicitacoes/api';
import { type RegistradaCru } from '@/features/solicitacoes/mapper';
import {
  type MeuPedidoRegistrado,
  type NovaComplementacao,
  type NovaSolicitacao,
  PROTOCOLO,
} from '@/features/solicitacoes/tipos';

import {
  type AvaliacaoCru,
  type ComplementacaoCru,
  type CredenciaisCru,
  type MeuAndamentoCru,
  type MeuPedidoCru,
  type NovaAvaliacaoCru,
  type NovoPedidoCru,
  paraAvaliacao,
  paraMeuAndamento,
  paraMeuPedido,
  paraSegurado,
  paraSessao,
  type SeguradoCru,
  type SessaoCru,
} from './mapper';
import type {
  AvaliacaoDoAtendimento,
  MeuAndamento,
  MeuPedido,
  Nota,
  SeguradoLogado,
  SessaoDoSegurado,
} from './tipos';

export async function abrirSessaoDoSegurado(
  cpf: string,
  senha: string,
): Promise<Resultado<SessaoDoSegurado>> {
  const corpo: CredenciaisCru = { cpf, senha };
  const r = await chamarApi<SessaoCru>('/segurado/entrar', {
    method: 'POST',
    body: JSON.stringify(corpo),
  });
  if (r.ok) return sucesso(paraSessao(r.dados));
  // A API não diz qual dos dois errou; a tela também não.
  return r.falha.tipo === 'nao_autenticado'
    ? falha({ tipo: 'invalido', mensagem: 'CPF ou senha incorretos.' })
    : r;
}

/** Quem está na área, uma ida à API por requisição. Sem sessão válida, vai para a entrada. */
export const seguradoAtual = cache(
  async (): Promise<Resultado<SeguradoLogado>> => {
    const r = await chamarApiDoSegurado<SeguradoCru>('/segurado/eu');
    return r.ok ? sucesso(paraSegurado(r.dados)) : r;
  },
);

/** Sem o redirecionamento do 401: quem sai com a sessão já vencida ainda precisa apagar o cookie. */
export async function encerrarSessaoDoSegurado(): Promise<void> {
  const token = await lerTokenDoSegurado();
  if (!token) return;
  await chamarApi<void>('/segurado/sair', {
    method: 'POST',
    headers: { authorization: `Bearer ${token}` },
  });
}

export async function listarMeusPedidos(): Promise<Resultado<MeuPedido[]>> {
  const r = await chamarApiDoSegurado<MeuPedidoCru[]>('/segurado/solicitacoes');
  return r.ok ? sucesso(r.dados.map(paraMeuPedido)) : r;
}

export async function obterMeuPedido(
  protocolo: string,
): Promise<Resultado<MeuAndamento>> {
  if (!PROTOCOLO.test(protocolo)) return falha(falhaPorStatus(404));
  const r = await chamarApiDoSegurado<MeuAndamentoCru>(
    `/segurado/solicitacoes/${protocolo}`,
  );
  return r.ok ? sucesso(paraMeuAndamento(r.dados)) : r;
}

export async function avaliarAtendimento(
  protocolo: string,
  nota: Nota,
  comentario: string | null,
): Promise<Resultado<AvaliacaoDoAtendimento>> {
  if (!PROTOCOLO.test(protocolo)) return falha(falhaPorStatus(404));
  const corpo: NovaAvaliacaoCru = { nota, comentario };
  const r = await enviarComoSegurado<AvaliacaoCru>(
    `/segurado/solicitacoes/${protocolo}/avaliacao`,
    { method: 'POST', body: JSON.stringify(corpo) },
  );
  if (r.ok) return sucesso(paraAvaliacao(r.dados));
  // 409: já avaliado (outra aba) ou a resposta ainda não foi entregue.
  return r.falha.tipo === 'conflito'
    ? falha({
        tipo: 'conflito',
        mensagem:
          'Este atendimento já foi avaliado ou ainda não tem resposta. Atualize a página.',
      })
    : r;
}

/** O vínculo com o segurado vem da sessão; não há CPF nem código de acompanhamento. */
export async function enviarMeuPedido(
  novo: NovaSolicitacao,
  chaveIdempotencia: string,
): Promise<Envio<MeuPedidoRegistrado>> {
  const campos: Omit<NovoPedidoCru, 'arquivos'> = {
    servico: novo.servico,
    texto: novo.texto,
    whatsapp: novo.whatsapp,
  };
  const r = await enviarComoSegurado<RegistradaCru>('/segurado/solicitacoes', {
    method: 'POST',
    body: formularioDoEnvio(campos, novo.anexos),
    headers: { 'chave-idempotencia': chaveIdempotencia },
  });
  return paraEnvio(r, (cru) => ({
    protocolo: cru.protocolo,
    avisoNoWhatsapp: avisoDoEnvio(novo.whatsapp, cru),
  }));
}

export async function enviarMinhaComplementacao(
  protocolo: string,
  nova: NovaComplementacao,
): Promise<Envio<void>> {
  if (!PROTOCOLO.test(protocolo))
    return {
      ok: false,
      falha: { tipo: 'outra', mensagem: falhaPorStatus(404).mensagem },
    };
  const campos: Omit<ComplementacaoCru, 'arquivos'> = { texto: nova.texto };
  const r = await enviarComoSegurado<void>(
    `/segurado/solicitacoes/${protocolo}/complementacao`,
    { method: 'POST', body: formularioDoEnvio(campos, nova.anexos) },
  );
  return paraEnvio(r, () => undefined, COMPLEMENTACAO_FORA_DE_HORA);
}

/** A resposta entregue lida em voz; a API gera na primeira escuta e guarda. */
export async function baixarAudioDaResposta(
  protocolo: string,
): Promise<Resultado<Response>> {
  if (!PROTOCOLO.test(protocolo)) return falha(falhaPorStatus(404));
  return baixarDoSegurado(`/segurado/solicitacoes/${protocolo}/resposta/audio`);
}

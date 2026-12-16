import type { Anexo, Decisao, Minuta, OrigemDoDado, Situacao } from './tipos';

/** "Uma verificação ficou inconclusiva": o que pede atenção antes de decidir. */
export function resumoDasVerificacoes(verificacoes: Minuta['verificacoes']) {
  const falhas = verificacoes.filter((v) => v.resultado === 'falhou').length;
  const duvidas = verificacoes.filter(
    (v) => v.resultado === 'inconclusivo',
  ).length;
  const total = falhas + duvidas;
  if (total === 0) return null;
  const gravidade = falhas > 0 ? ('error' as const) : ('warning' as const);
  if (total === 1)
    return {
      gravidade,
      texto: `Uma verificação ${falhas ? 'falhou' : 'ficou inconclusiva'}. Veja abaixo antes de decidir.`,
    };
  const partes = [
    falhas > 0 && `${falhas} ${falhas === 1 ? 'falhou' : 'falharam'}`,
    duvidas > 0 &&
      `${duvidas} ${duvidas === 1 ? 'ficou inconclusiva' : 'ficaram inconclusivas'}`,
  ].filter(Boolean);
  return {
    gravidade,
    texto: `${total} verificações pedem atenção: ${partes.join(' e ')}. Veja abaixo antes de decidir.`,
  };
}

/** As decisões que a ficha oferece: quem escreveu a minuta toma todas, menos aprová-la. */
export const semAprovarOProprioTexto = (
  decisoes: readonly Decisao[],
  escreveu: boolean,
): readonly Decisao[] =>
  escreveu ? decisoes.filter((d) => d !== 'aprovada') : decisoes;

/** O que fazer agora, pela situação e por quem lê; o chip diz só onde o pedido está. */
export function orientacao(
  situacao: Situacao,
  decisoes: readonly Decisao[],
  reprocessa: boolean,
  temMinuta: boolean,
  escreveu = false,
): string {
  switch (situacao) {
    case 'recebida':
    case 'em_processamento':
      return 'O agente está preparando a resposta proposta. Ela aparece aqui quando ficar pronta.';
    case 'em_correcao':
      return 'O agente está refazendo a resposta com a correção pedida.';
    case 'aguardando_complementacao':
      return 'Aguardando o solicitante enviar o que foi pedido. Quando ele enviar, o agente prepara a resposta de novo.';
    case 'aguardando_revisao':
      if (escreveu)
        return 'Você escreveu esta resposta. Outro analista de benefícios precisa conferir e aprovar antes de ela ir para o solicitante.';
      if (decisoes.includes('aprovada'))
        return temMinuta
          ? 'Leia a pergunta, confira a resposta proposta contra as fontes e decida no rodapé da página.'
          : 'Escreva a resposta em “Escrever minuta” e decida no rodapé da página.';
      if (decisoes.length > 0)
        return 'A resposta espera a revisão de um analista de benefícios. Se falta documento, peça complementação no rodapé da página.';
      return 'A resposta espera a revisão de um analista de benefícios.';
    case 'reprovada':
      return 'A resposta do agente foi reprovada. O pedido volta para revisão, e um analista escreve a resposta.';
    case 'aprovada':
      return 'Resposta aprovada; o envio ao solicitante está em andamento.';
    case 'respondida':
      return 'A resposta aprovada foi enviada ao solicitante.';
    case 'erro_processamento':
      return reprocessa
        ? 'O processamento falhou. Ponha o pedido de volta na fila para o agente tentar de novo.'
        : 'O processamento falhou; a triagem pode pôr o pedido de volta na fila.';
  }
}

const PESO_DO_RESULTADO = { falhou: 0, inconclusivo: 1, ok: 2 } as const;

/** O que pede atenção primeiro (falhas, depois inconclusivas); dentro de cada grupo, a ordem do agente. */
export function emOrdemDeAtencao(verificacoes: Minuta['verificacoes']) {
  return verificacoes
    .map((v, i) => ({ v, i }))
    .sort(
      (a, b) =>
        PESO_DO_RESULTADO[a.v.resultado] - PESO_DO_RESULTADO[b.v.resultado] ||
        a.i - b.i,
    )
    .map(({ v }) => v);
}

const ORIGEM_FORA_DE_ANEXO = {
  texto_solicitacao: 'Texto do pedido',
  base_segurado: 'Cadastro do segurado',
  base_solicitacao: 'Base de solicitações',
} as const;

/** "certidao.pdf, p. 2, linha 4": onde o revisor confere o dado no original. */
export function descreverOrigem(origem: OrigemDoDado, anexos: Anexo[]) {
  if (origem.tipo !== 'anexo') return ORIGEM_FORA_DE_ANEXO[origem.tipo];
  const nome =
    anexos.find((a) => a.sha256 === origem.arquivoSha256)?.nome ?? 'Anexo';
  return [
    nome,
    origem.pagina && `p. ${origem.pagina}`,
    origem.linha && `linha ${origem.linha}`,
  ]
    .filter(Boolean)
    .join(', ');
}

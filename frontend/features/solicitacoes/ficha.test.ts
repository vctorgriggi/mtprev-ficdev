import { describe, expect, it } from 'vitest';

import {
  descreverOrigem,
  emOrdemDeAtencao,
  orientacao,
  resumoDasVerificacoes,
  semAprovarOProprioTexto,
} from './ficha';
import type { Anexo, Minuta } from './tipos';

const verificacao = (
  resultado: Minuta['verificacoes'][number]['resultado'],
): Minuta['verificacoes'][number] => ({
  regra: 'Regra',
  resultado,
  detalhe: '',
});

describe('resumoDasVerificacoes', () => {
  it('tudo ok não pede atenção', () => {
    expect(resumoDasVerificacoes([verificacao('ok')])).toBeNull();
  });

  it('uma inconclusiva é aviso, numa frase só', () => {
    expect(
      resumoDasVerificacoes([verificacao('ok'), verificacao('inconclusivo')]),
    ).toEqual({
      gravidade: 'warning',
      texto:
        'Uma verificação ficou inconclusiva. Veja abaixo antes de decidir.',
    });
  });

  it('uma falha pesa mais que as inconclusivas e entra na contagem', () => {
    expect(
      resumoDasVerificacoes([
        verificacao('falhou'),
        verificacao('inconclusivo'),
        verificacao('inconclusivo'),
      ]),
    ).toEqual({
      gravidade: 'error',
      texto:
        '3 verificações pedem atenção: 1 falhou e 2 ficaram inconclusivas. Veja abaixo antes de decidir.',
    });
  });
});

describe('orientacao', () => {
  it('quem aprova lê a pergunta, confere e decide', () => {
    expect(
      orientacao('aguardando_revisao', ['aprovada', 'reprovada'], false, true),
    ).toMatch(/decida no rodapé/);
  });

  it('quem aprova e não tem minuta escreve a resposta', () => {
    expect(
      orientacao('aguardando_revisao', ['aprovada'], false, false),
    ).toMatch(/Escrever minuta/);
  });

  it('o atendente só pode pedir complementação', () => {
    expect(
      orientacao(
        'aguardando_revisao',
        ['aguardando_complementacao'],
        false,
        true,
      ),
    ).toMatch(/peça complementação/);
  });

  it('quem escreveu a minuta não é mandado aprová-la', () => {
    const decisoes = semAprovarOProprioTexto(['aprovada', 'em_correcao'], true);
    expect(decisoes).toEqual(['em_correcao']);
    expect(
      orientacao('aguardando_revisao', decisoes, false, true, true),
    ).toMatch(/Outro analista de benefícios precisa conferir e aprovar/);
    expect(semAprovarOProprioTexto(['aprovada'], false)).toEqual(['aprovada']);
  });

  it('quem só lê não recebe ação', () => {
    expect(orientacao('aguardando_revisao', [], false, true)).toBe(
      'A resposta espera a revisão de um analista de benefícios.',
    );
  });

  it('o erro de processamento só manda pôr na fila quem pode', () => {
    expect(orientacao('erro_processamento', [], true, false)).toMatch(
      /Ponha o pedido de volta na fila/,
    );
    expect(orientacao('erro_processamento', [], false, false)).toMatch(
      /a triagem pode/,
    );
  });
});

describe('emOrdemDeAtencao', () => {
  it('falhas, depois inconclusivas, depois ok, sem embaralhar cada grupo', () => {
    const lista = [
      { ...verificacao('ok'), regra: 'a' },
      { ...verificacao('inconclusivo'), regra: 'b' },
      { ...verificacao('ok'), regra: 'c' },
      { ...verificacao('falhou'), regra: 'd' },
      { ...verificacao('inconclusivo'), regra: 'e' },
    ];
    expect(emOrdemDeAtencao(lista).map((v) => v.regra)).toEqual([
      'd',
      'b',
      'e',
      'a',
      'c',
    ]);
  });
});

describe('descreverOrigem', () => {
  const anexos: Anexo[] = [
    {
      id: 1,
      sha256: 'a'.repeat(64),
      nome: 'certidao.pdf',
      tipo: 'application/pdf',
      tamanho: 10,
      complementacaoId: null,
    },
  ];
  const origem = {
    arquivoSha256: null,
    pagina: null,
    linha: null,
    trecho: null,
  };

  it('aponta o anexo pelo nome, com página e linha', () => {
    expect(
      descreverOrigem(
        {
          ...origem,
          tipo: 'anexo',
          arquivoSha256: 'a'.repeat(64),
          pagina: 2,
          linha: 4,
        },
        anexos,
      ),
    ).toBe('certidao.pdf, p. 2, linha 4');
  });

  it('anexo que não está na lista ainda diz que veio de anexo', () => {
    expect(
      descreverOrigem(
        { ...origem, tipo: 'anexo', arquivoSha256: 'c'.repeat(64) },
        anexos,
      ),
    ).toBe('Anexo');
  });

  it('o texto do pedido tem rótulo próprio', () => {
    expect(
      descreverOrigem({ ...origem, tipo: 'texto_solicitacao' }, anexos),
    ).toBe('Texto do pedido');
  });
});

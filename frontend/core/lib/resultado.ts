/** Erro de carga já traduzido para a tela: o tipo decide a frase, nunca o texto do servidor. */
export type Falha = {
  tipo:
    | 'nao_encontrado'
    | 'invalido'
    | 'nao_autenticado'
    | 'sem_permissao'
    | 'muitas_tentativas'
    | 'conflito'
    | 'senha_pendente'
    | 'indisponivel';
  mensagem: string;
  /** O corpo de um 422, para o mapper da feature ler códigos; nunca vai para a tela. */
  detalhe?: unknown;
};

/** O que toda leitura da API devolve: a página decide o que mostrar, nada é lançado. */
export type Resultado<T> = { ok: true; dados: T } | { ok: false; falha: Falha };

export const sucesso = <T>(dados: T): Resultado<T> => ({ ok: true, dados });
export const falha = (f: Falha): Resultado<never> => ({ ok: false, falha: f });

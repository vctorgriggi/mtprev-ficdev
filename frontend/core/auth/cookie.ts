/** Nome do cookie da sessão do painel. Módulo à parte porque o proxy também o lê. */
export const COOKIE_SESSAO = 'mtprev_sessao';

/** Para onde vai quem chega ao painel sem sessão válida. */
export const ENTRAR_NO_PAINEL = '/painel/entrar';

/** Na entrada, o link que a pessoa abriu antes de pedir login; quem valida é `destinoAposEntrar`. */
export const PARAM_VOLTA = 'volta';

/** A entrada, guardando para onde voltar depois. */
export const entradaVoltandoPara = (caminho: string): string =>
  `${ENTRAR_NO_PAINEL}?${new URLSearchParams({ [PARAM_VOLTA]: caminho })}`;

/** Para onde vai quem ainda está com a senha temporária que o admin deu. */
export const TROCAR_SENHA = '/painel/trocar-senha';

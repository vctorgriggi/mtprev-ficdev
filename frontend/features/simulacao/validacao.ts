import {
  type Duracao,
  ehCategoria,
  ehSexo,
  type PedidoSimulacao,
  TEMPO_ESPECIFICO,
} from './tipos';

export interface CamposSimulacao {
  nascimento: string;
  sexo: string;
  categoria: string;
  ingressoServicoPublico: string;
  ingressoEstado: string;
  ingressoCargo: string;
  contribuicaoAnos: string;
  contribuicaoMeses: string;
  especificoAnos: string;
  especificoMeses: string;
}
export type ErrosSimulacao = Partial<
  Record<
    | 'nascimento'
    | 'sexo'
    | 'categoria'
    | 'ingressoServicoPublico'
    | 'ingressoEstado'
    | 'ingressoCargo'
    | 'contribuicao'
    | 'especifico',
    string
  >
>;

export const CAMPOS_VAZIOS: CamposSimulacao = {
  nascimento: '',
  sexo: '',
  categoria: '',
  ingressoServicoPublico: '',
  ingressoEstado: '',
  ingressoCargo: '',
  contribuicaoAnos: '',
  contribuicaoMeses: '',
  especificoAnos: '',
  especificoMeses: '',
};

const DIA_MS = 86_400_000;

/** "AAAA-MM-DD" que existe no calendário (31/02 não passa). */
function ehData(v: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(v)) return false;
  const d = new Date(`${v}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().startsWith(v);
}

const diasEntre = (de: string, ate: string) =>
  Math.max(0, (Date.parse(ate) - Date.parse(de)) / DIA_MS);

/** Vazio é zero; fora de inteiro entre 0 e `maximo`, null. */
function inteiro(v: string, maximo: number): number | null {
  const t = v.trim();
  if (t === '') return 0;
  if (!/^\d+$/.test(t)) return null;
  const n = Number(t);
  return n <= maximo ? n : null;
}

function duracao(anos: string, meses: string): Duracao | null {
  const a = inteiro(anos, 60);
  const m = inteiro(meses, 11);
  return a === null || m === null ? null : { anos: a, meses: m };
}

// A mesma conta da API (`_dias_informados`): meses de 1/12 do ano de 365,25 dias.
const diasDe = (d: Duracao) =>
  Math.floor(((d.anos * 12 + d.meses) * 1461) / 48);

/** As regras de `PedidoSimulacao` na API, com a frase de cada campo; `hoje` é o dia em Cuiabá. */
export function validarSimulacao(
  c: CamposSimulacao,
  hoje: string,
): { ok: true; dados: PedidoSimulacao } | { ok: false; erros: ErrosSimulacao } {
  const erros: ErrosSimulacao = {};
  const data = (
    campo: keyof ErrosSimulacao,
    v: string,
    vazio: string,
  ): string | null => {
    if (!v) erros[campo] = vazio;
    else if (!ehData(v)) erros[campo] = 'Use uma data válida.';
    else if (v > hoje) erros[campo] = 'A data não pode ser depois de hoje.';
    else return v;
    return null;
  };

  const nascimento = data(
    'nascimento',
    c.nascimento,
    'Informe a data de nascimento.',
  );
  if (!ehSexo(c.sexo)) erros.sexo = 'Escolha uma opção.';
  if (!ehCategoria(c.categoria)) erros.categoria = 'Escolha o seu cargo.';

  const servico = data(
    'ingressoServicoPublico',
    c.ingressoServicoPublico,
    'Informe quando entrou no serviço público.',
  );
  if (servico && nascimento && servico <= nascimento)
    erros.ingressoServicoPublico = 'O ingresso vem depois do nascimento.';

  const estado = c.ingressoEstado
    ? data('ingressoEstado', c.ingressoEstado, '')
    : null;
  if (estado && servico && estado < servico)
    erros.ingressoEstado =
      'A posse no Estado não vem antes do ingresso no serviço público.';

  const cargo = data(
    'ingressoCargo',
    c.ingressoCargo,
    'Informe quando começou no cargo atual.',
  );
  const posse = estado ?? servico;
  if (cargo && posse && cargo < posse)
    erros.ingressoCargo = estado
      ? 'O cargo atual não começa antes da posse no Estado.'
      : 'O cargo atual não começa antes do ingresso no serviço público.';

  const contribuicao = duracao(c.contribuicaoAnos, c.contribuicaoMeses);
  if (!contribuicao)
    erros.contribuicao = 'Use anos de 0 a 60 e meses de 0 a 11.';

  const comEspecifico =
    ehCategoria(c.categoria) && TEMPO_ESPECIFICO[c.categoria] !== null;
  const especifico = comEspecifico
    ? duracao(c.especificoAnos, c.especificoMeses)
    : { anos: 0, meses: 0 };
  if (!especifico) erros.especifico = 'Use anos de 0 a 60 e meses de 0 a 11.';
  else if (
    contribuicao &&
    servico &&
    cargo &&
    diasDe(especifico) > diasDe(contribuicao) + diasEntre(servico, cargo)
  )
    erros.especifico =
      'É mais tempo do que você contribuiu antes do cargo atual.';

  if (
    Object.keys(erros).length > 0 ||
    !nascimento ||
    !servico ||
    !cargo ||
    !contribuicao ||
    !especifico ||
    !ehSexo(c.sexo) ||
    !ehCategoria(c.categoria)
  )
    return { ok: false, erros };
  return {
    ok: true,
    dados: {
      nascimento,
      sexo: c.sexo,
      categoria: c.categoria,
      ingressoServicoPublico: servico,
      ingressoEstado: estado,
      ingressoCargo: cargo,
      contribuicaoAnterior: contribuicao,
      tempoEspecificoAnterior: especifico,
    },
  };
}

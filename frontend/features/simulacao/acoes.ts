'use server';

import { diaIso } from '@/core/lib/formatos';

import { simularAposentadoria } from './api';
import type { Simulacao } from './tipos';
import {
  type CamposSimulacao,
  type ErrosSimulacao,
  validarSimulacao,
} from './validacao';

export interface EstadoSimulacao {
  campos?: CamposSimulacao;
  erros?: ErrosSimulacao;
  erro?: string;
  simulacao?: Simulacao;
}

const texto = (form: FormData, nome: keyof CamposSimulacao) =>
  String(form.get(nome) ?? '').trim();

export async function simular(
  _anterior: EstadoSimulacao,
  form: FormData,
): Promise<EstadoSimulacao> {
  const campos: CamposSimulacao = {
    nascimento: texto(form, 'nascimento'),
    sexo: texto(form, 'sexo'),
    categoria: texto(form, 'categoria'),
    ingressoServicoPublico: texto(form, 'ingressoServicoPublico'),
    ingressoEstado: texto(form, 'ingressoEstado'),
    ingressoCargo: texto(form, 'ingressoCargo'),
    contribuicaoAnos: texto(form, 'contribuicaoAnos'),
    contribuicaoMeses: texto(form, 'contribuicaoMeses'),
    especificoAnos: texto(form, 'especificoAnos'),
    especificoMeses: texto(form, 'especificoMeses'),
  };
  const validado = validarSimulacao(campos, diaIso(new Date()));
  if (!validado.ok) return { campos, erros: validado.erros };

  const r = await simularAposentadoria(validado.dados);
  return r.ok
    ? { campos, simulacao: r.dados }
    : { campos, erro: r.falha.mensagem };
}

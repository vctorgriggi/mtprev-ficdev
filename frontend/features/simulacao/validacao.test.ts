import { describe, expect, it } from 'vitest';

import {
  CAMPOS_VAZIOS,
  type CamposSimulacao,
  validarSimulacao,
} from './validacao';

const HOJE = '2026-12-08';
const BASE: CamposSimulacao = {
  ...CAMPOS_VAZIOS,
  nascimento: '1971-06-10',
  sexo: 'mulher',
  categoria: 'professor',
  ingressoServicoPublico: '1998-03-01',
  ingressoCargo: '1998-03-01',
};

describe('validarSimulacao', () => {
  it('aceita o mínimo e zera o que ficou em branco', () => {
    const r = validarSimulacao(BASE, HOJE);
    expect(r.ok && r.dados).toMatchObject({
      ingressoEstado: null,
      contribuicaoAnterior: { anos: 0, meses: 0 },
      tempoEspecificoAnterior: { anos: 0, meses: 0 },
    });
  });

  it('recusa data inexistente e data depois de hoje', () => {
    const r = validarSimulacao(
      { ...BASE, nascimento: '1971-02-30', ingressoCargo: '2027-01-01' },
      HOJE,
    );
    expect(!r.ok && r.erros).toEqual({
      nascimento: 'Use uma data válida.',
      ingressoCargo: 'A data não pode ser depois de hoje.',
    });
  });

  it('cobra a ordem nascimento, serviço público, Estado, cargo', () => {
    const r = validarSimulacao(
      {
        ...BASE,
        ingressoEstado: '1997-01-01',
        ingressoCargo: '1990-01-01',
      },
      HOJE,
    );
    expect(!r.ok && Object.keys(r.erros)).toEqual([
      'ingressoEstado',
      'ingressoCargo',
    ]);
  });

  it('tempo específico não passa do que contribuiu antes do cargo', () => {
    const campos = {
      ...BASE,
      ingressoCargo: '2000-03-01',
      contribuicaoAnos: '1',
      especificoAnos: '3',
    };
    expect(validarSimulacao(campos, HOJE).ok).toBe(true);
    expect(validarSimulacao({ ...campos, especificoAnos: '4' }, HOJE).ok).toBe(
      false,
    );
  });

  it('servidor em geral não leva tempo específico', () => {
    const r = validarSimulacao(
      { ...BASE, categoria: 'geral', especificoAnos: '99' },
      HOJE,
    );
    expect(r.ok && r.dados.tempoEspecificoAnterior).toEqual({
      anos: 0,
      meses: 0,
    });
  });

  it('meses vão de 0 a 11', () => {
    const r = validarSimulacao({ ...BASE, contribuicaoMeses: '12' }, HOJE);
    expect(!r.ok && r.erros.contribuicao).toBeDefined();
  });
});

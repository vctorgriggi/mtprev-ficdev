import { describe, expect, it } from 'vitest';

import type { Perfil } from '@/features/autenticacao/tipos';

import { CAPACIDADES, PERFIS_COM_TELA, PERFIS_SEM_TELA } from './capacidades';

const quemPode = (rotulo: string): Perfil[] => {
  const c = CAPACIDADES.find((x) => x.rotulo.startsWith(rotulo));
  if (!c) throw new Error(`sem a capacidade "${rotulo}"`);
  return PERFIS_COM_TELA.filter((p) => c.pode(p));
};

describe('o que cada perfil faz', () => {
  it('só análise de benefícios aprova e reescreve a minuta', () => {
    expect(quemPode('Aprovar')).toEqual(['analista_beneficios']);
    expect(quemPode('Reescrever')).toEqual(['analista_beneficios']);
  });

  it('o atendimento tria, mas não decide a resposta', () => {
    expect(quemPode('Pedir complementação')).toEqual([
      'atendente',
      'analista_beneficios',
    ]);
    expect(quemPode('Pôr de volta')).toEqual([
      'atendente',
      'analista_beneficios',
    ]);
  });

  it('o controle interno só lê', () => {
    const doAuditor = CAPACIDADES.filter((c) => c.pode('auditor'));
    expect(doAuditor.map((c) => c.rotulo)).toEqual([
      'Ver a fila e a ficha das solicitações',
      'Ler a trilha de auditoria: execuções do agente, tempos e custos',
    ]);
  });

  it('só o controle interno lê a trilha de auditoria', () => {
    expect(quemPode('Ler a trilha')).toEqual(['auditor']);
  });

  it('o dashboard é da gestão, e só dela', () => {
    expect(quemPode('Ver o dashboard')).toEqual(['analista_gestao', 'gestor']);
  });

  it('o relatório gerencial: a gestão estratégica decide, o gestor só lê', () => {
    expect(quemPode('Gerar, editar')).toEqual(['analista_gestao']);
    expect(quemPode('Ler os relatórios')).toEqual([
      'analista_gestao',
      'gestor',
    ]);
  });

  it('o coringa da apresentação faz tudo, fora da tabela', () => {
    expect(CAPACIDADES.every((c) => c.pode('coringa'))).toBe(true);
    expect(PERFIS_COM_TELA).not.toContain('coringa');
  });

  it('todo perfil com área no painel faz algo na tabela', () => {
    for (const p of PERFIS_COM_TELA)
      expect(CAPACIDADES.some((c) => c.pode(p))).toBe(true);
    for (const p of PERFIS_SEM_TELA)
      expect(CAPACIDADES.some((c) => c.pode(p))).toBe(false);
  });
});

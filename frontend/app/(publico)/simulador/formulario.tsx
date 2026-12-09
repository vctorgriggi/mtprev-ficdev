'use client';

import { useActionState, useEffect, useRef, useState } from 'react';

import { Aviso } from '@/core/publico/blocos';
import {
  classeBotao,
  CONTROLE,
  CONTROLE_ERRO,
  DICA,
  ROTULO,
} from '@/core/publico/estilos';
import { type EstadoSimulacao, simular } from '@/features/simulacao/acoes';
import {
  CATEGORIAS,
  ehCategoria,
  TEMPO_ESPECIFICO,
} from '@/features/simulacao/tipos';
import {
  CAMPOS_VAZIOS,
  type ErrosSimulacao,
} from '@/features/simulacao/validacao';

import { ResultadoSimulacao } from './resultado';

function Erro({ id, texto }: { id: string; texto?: string }) {
  return texto ? (
    <p id={id} className="mt-1.5 text-sm font-semibold text-danger">
      {texto}
    </p>
  ) : null;
}

const LEGENDA = 'text-lg font-bold tracking-tight text-text-strong';
const GRUPO =
  'space-y-5 rounded-card border border-border bg-surface p-5 sm:p-6';

function CampoData({
  nome,
  rotulo,
  dica,
  valor,
  erro,
  opcional = false,
}: {
  nome: string;
  rotulo: string;
  dica?: string;
  valor: string;
  erro?: string;
  opcional?: boolean;
}) {
  const descricao = [dica && `${nome}-dica`, erro && `${nome}-erro`]
    .filter(Boolean)
    .join(' ');
  return (
    <div>
      <label htmlFor={nome} className={`block ${ROTULO}`}>
        {rotulo}
        {opcional && (
          <span className="font-normal text-text-muted"> (se houver)</span>
        )}
      </label>
      {dica && (
        <p id={`${nome}-dica`} className={DICA}>
          {dica}
        </p>
      )}
      <input
        id={nome}
        name={nome}
        type="date"
        min="1900-01-01"
        defaultValue={valor}
        aria-invalid={Boolean(erro)}
        aria-describedby={descricao || undefined}
        className={`mt-1.5 max-w-60 ${CONTROLE} ${erro ? CONTROLE_ERRO : ''}`}
      />
      <Erro id={`${nome}-erro`} texto={erro} />
    </div>
  );
}

/** Anos e meses lado a lado, um só rótulo de grupo para os dois. */
function CampoDuracao({
  prefixo,
  rotulo,
  dica,
  anos,
  meses,
  erro,
}: {
  prefixo: string;
  rotulo: string;
  dica: string;
  anos: string;
  meses: string;
  erro?: string;
}) {
  const descricao = `${prefixo}-dica${erro ? ` ${prefixo}-erro` : ''}`;
  const borda = erro ? CONTROLE_ERRO : '';
  return (
    <fieldset aria-describedby={descricao}>
      <legend className={ROTULO}>{rotulo}</legend>
      <p id={`${prefixo}-dica`} className={DICA}>
        {dica}
      </p>
      <div className="mt-1.5 flex gap-4">
        {(['Anos', 'Meses'] as const).map((parte) => (
          <div key={parte} className="flex items-center gap-2">
            <input
              id={`${prefixo}${parte}`}
              name={`${prefixo}${parte}`}
              inputMode="numeric"
              defaultValue={parte === 'Anos' ? anos : meses}
              placeholder="0"
              aria-invalid={Boolean(erro)}
              className={`max-w-20 ${CONTROLE} ${borda}`}
            />
            <label
              htmlFor={`${prefixo}${parte}`}
              className="text-sm text-text-strong"
            >
              {parte.toLowerCase()}
            </label>
          </div>
        ))}
      </div>
      <Erro id={`${prefixo}-erro`} texto={erro} />
    </fieldset>
  );
}

export function FormularioSimulacao() {
  const [estado, enviar, simulando] = useActionState<EstadoSimulacao, FormData>(
    simular,
    {},
  );
  const campos = estado.campos ?? CAMPOS_VAZIOS;
  const erros: ErrosSimulacao = estado.erros ?? {};
  const [categoria, setCategoria] = useState(campos.categoria);
  const resultado = useRef<HTMLHeadingElement>(null);

  // O resultado aparece abaixo do formulário: o foco vai até ele, para o leitor de tela também.
  useEffect(() => {
    if (estado.simulacao) resultado.current?.focus();
  }, [estado.simulacao]);

  const especifico = ehCategoria(categoria)
    ? TEMPO_ESPECIFICO[categoria]
    : null;

  return (
    <>
      <form action={enviar} noValidate className="max-w-2xl space-y-6">
        {estado.erro && (
          <Aviso
            tom="erro"
            titulo="Não foi possível simular"
            id="erro-simulacao"
          >
            <p>{estado.erro}</p>
          </Aviso>
        )}

        <fieldset className={GRUPO}>
          <legend className={`${LEGENDA} float-left mb-5 w-full`}>
            Sobre você
          </legend>
          <CampoData
            nome="nascimento"
            rotulo="Data de nascimento"
            valor={campos.nascimento}
            erro={erros.nascimento}
          />
          <fieldset
            aria-describedby={erros.sexo ? 'sexo-erro' : 'sexo-dica'}
            className="clear-left"
          >
            <legend className={ROTULO}>Sexo</legend>
            <p id="sexo-dica" className={DICA}>
              Idade e tempo mínimos mudam conforme o sexo.
            </p>
            <div className="mt-2 flex gap-6">
              {(['mulher', 'homem'] as const).map((s) => (
                <label
                  key={s}
                  className="flex items-center gap-2 text-text-strong"
                >
                  <input
                    type="radio"
                    name="sexo"
                    value={s}
                    defaultChecked={campos.sexo === s}
                    className="size-4 accent-primary"
                  />
                  {s === 'mulher' ? 'Feminino' : 'Masculino'}
                </label>
              ))}
            </div>
            <Erro id="sexo-erro" texto={erros.sexo} />
          </fieldset>
        </fieldset>

        <fieldset
          className={GRUPO}
          aria-describedby={erros.categoria ? 'categoria-erro' : undefined}
        >
          <legend className={`${LEGENDA} float-left mb-5 w-full`}>
            Seu cargo
          </legend>
          <div className="clear-left space-y-3">
            {CATEGORIAS.map((c) => (
              <label
                key={c.valor}
                className="flex cursor-pointer gap-3 rounded-btn border border-border p-4 has-checked:border-primary has-checked:bg-primary-tint"
              >
                <input
                  type="radio"
                  name="categoria"
                  value={c.valor}
                  defaultChecked={campos.categoria === c.valor}
                  onChange={() => setCategoria(c.valor)}
                  className="mt-1 size-4 shrink-0 accent-primary"
                />
                <span>
                  <span className="block font-semibold text-text-strong">
                    {c.rotulo}
                  </span>
                  <span className="block text-sm text-text-muted">
                    {c.dica}
                  </span>
                </span>
              </label>
            ))}
          </div>
          <Erro id="categoria-erro" texto={erros.categoria} />
        </fieldset>

        <fieldset className={GRUPO}>
          <legend className={`${LEGENDA} float-left mb-5 w-full`}>
            Datas de ingresso
          </legend>
          <div className="clear-left space-y-5">
            <CampoData
              nome="ingressoServicoPublico"
              rotulo="Ingresso no serviço público"
              dica="O primeiro cargo público, em qualquer ente: União, estado ou município."
              valor={campos.ingressoServicoPublico}
              erro={erros.ingressoServicoPublico}
            />
            <CampoData
              nome="ingressoEstado"
              rotulo="Posse no Estado de Mato Grosso"
              dica="Só se você veio de outro ente. Em branco, vale o ingresso no serviço público."
              valor={campos.ingressoEstado}
              erro={erros.ingressoEstado}
              opcional
            />
            <CampoData
              nome="ingressoCargo"
              rotulo={
                categoria === 'policial'
                  ? 'Início na carreira policial atual'
                  : 'Início no cargo atual'
              }
              valor={campos.ingressoCargo}
              erro={erros.ingressoCargo}
            />
          </div>
        </fieldset>

        <fieldset className={GRUPO}>
          <legend className={`${LEGENDA} float-left mb-5 w-full`}>
            Tempo anterior
          </legend>
          <div className="clear-left space-y-5">
            <CampoDuracao
              prefixo="contribuicao"
              rotulo="Contribuição antes do serviço público"
              dica="INSS ou outro regime, antes do primeiro cargo público. O extrato do CNIS, no Meu INSS, traz esse tempo."
              anos={campos.contribuicaoAnos}
              meses={campos.contribuicaoMeses}
              erro={erros.contribuicao}
            />
            {especifico && (
              <CampoDuracao
                prefixo="especifico"
                rotulo={especifico.rotulo}
                dica={especifico.dica}
                anos={campos.especificoAnos}
                meses={campos.especificoMeses}
                erro={erros.especifico}
              />
            )}
          </div>
        </fieldset>

        <button type="submit" disabled={simulando} className={classeBotao()}>
          {simulando ? 'Simulando…' : 'Simular'}
        </button>
      </form>

      {estado.simulacao && (
        <ResultadoSimulacao simulacao={estado.simulacao} titulo={resultado} />
      )}
    </>
  );
}

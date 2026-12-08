import type { Falha } from '@/core/lib/resultado';
import { Aviso, Card } from '@/core/publico/blocos';
import { Icone, type NomeIcone } from '@/core/publico/icone';
import type { CodigoServico, Servico } from '@/features/servicos/tipos';

const ICONE_SERVICO: Record<CodigoServico, NomeIcone> = {
  MTP01: 'poltrona',
  MTP02: 'calculadora',
  MTP03: 'maos-coracao',
  MTP04: 'historico',
  MTP05: 'certidao',
  MTP06: 'digital',
  MTP07: 'prancheta',
  MTP08: 'balanca',
  MTP09: 'pasta',
  MTP10: 'etapas',
  OUTROS: 'conversa',
};

// Ícone e nome, sem a pergunta: nomes de tamanho parecido deixam a grade alinhada
// (a pergunta, de tamanho muito variável, mora na página do serviço). 10 serviços = 2 linhas de 5.
const GRADE_SERVICOS = 'grid grid-cols-2 gap-4 lg:grid-cols-5';

export function CardServico({ servico }: { servico: Servico }) {
  return (
    <Card
      href={`/servicos/${servico.codigo}`}
      className="flex h-full flex-col items-center gap-4 px-4 py-6 text-center"
    >
      <span className="grid size-14 place-items-center rounded-full bg-primary-tint text-link transition-colors duration-300 group-hover:bg-primary group-hover:text-primary-fg">
        <Icone nome={ICONE_SERVICO[servico.codigo]} className="size-6" />
      </span>
      <h3 className="text-base leading-snug font-semibold text-balance">
        {servico.nome}
      </h3>
    </Card>
  );
}

export function GradeServicos({ servicos }: { servicos: Servico[] }) {
  return (
    <ul className={GRADE_SERVICOS}>
      {servicos.map((s) => (
        <li key={s.codigo}>
          <CardServico servico={s} />
        </li>
      ))}
    </ul>
  );
}

export function GradeServicosCarregando() {
  return (
    <ul
      className={GRADE_SERVICOS}
      aria-busy="true"
      aria-label="Carregando serviços"
    >
      {Array.from({ length: 10 }, (_, i) => (
        <li
          key={i}
          className="h-40 animate-pulse rounded-card border border-border bg-surface-muted"
        />
      ))}
    </ul>
  );
}

export function ErroCarga({ falha }: { falha: Falha }) {
  return (
    <Aviso tom="atencao" titulo="Não foi possível carregar" id="erro-carga">
      <p>{falha.mensagem}</p>
    </Aviso>
  );
}

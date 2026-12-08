import type { Falha } from '@/core/lib/resultado';
import { Aviso, Card } from '@/core/publico/blocos';
import { GRADE_CARDS } from '@/core/publico/estilos';
import { Icone } from '@/core/publico/icone';
import type { Servico } from '@/features/servicos/tipos';

export function CardServico({ servico }: { servico: Servico }) {
  return (
    <Card
      href={`/servicos/${servico.codigo}`}
      className="flex h-full flex-col p-6"
    >
      <p className="text-sm font-semibold text-text-muted">{servico.codigo}</p>
      <h3 className="mt-1 text-lg leading-snug font-semibold">
        {servico.nome}
      </h3>
      <p className="mt-2 flex-1 text-base text-pretty text-text">
        {servico.perguntaExemplo}
      </p>
      <span className="mt-4 inline-flex items-center gap-1 text-sm font-semibold text-link">
        Ver orientações
        <Icone
          nome="chevron-right"
          className="size-4 transition-transform group-hover:translate-x-0.5"
        />
      </span>
    </Card>
  );
}

export function GradeServicos({ servicos }: { servicos: Servico[] }) {
  return (
    <ul className={GRADE_CARDS}>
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
      className={GRADE_CARDS}
      aria-busy="true"
      aria-label="Carregando serviços"
    >
      {Array.from({ length: 6 }, (_, i) => (
        <li
          key={i}
          className="h-48 animate-pulse rounded-card border border-border bg-surface-muted"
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

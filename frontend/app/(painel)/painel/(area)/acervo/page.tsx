import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import type { Metadata } from 'next';
import { redirect } from 'next/navigation';
import { Suspense } from 'react';

import { numero, plural } from '@/core/lib/formatos';
import { EsqueletoFiltros } from '@/core/painel/barra-filtros';
import { Carregando, EsqueletoTabela } from '@/core/painel/esqueletos';
import { CabecalhoPagina, EstadoErro } from '@/core/painel/textos';
import { listarAcervo } from '@/features/acervo/api';
import { filtrar, filtroDaUrl, urlDaLista } from '@/features/acervo/lista';
import { type DocumentoNoAcervo, estadoDe } from '@/features/acervo/tipos';

import { TabelaAcervo } from './_componentes/tabela-acervo';

export const metadata: Metadata = { title: 'Acervo' };

function Resumo({ documentos }: { documentos: DocumentoNoAcervo[] }) {
  const contar = (e: ReturnType<typeof estadoDe>) =>
    documentos.filter((d) => estadoDe(d.estado) === e).length;
  const semVigencia = contar('sem_vigencia');
  const partes = [
    `${numero(contar('na_busca'))} na busca`,
    plural(contar('suspenso'), 'suspenso', 'suspensos'),
    ...(semVigencia > 0 ? [`${numero(semVigencia)} fora de vigência`] : []),
    plural(contar('pendente'), 'pendente', 'pendentes'),
  ];
  return (
    <Typography variant="body2" color="textSecondary">
      {`${plural(documentos.length, 'documento', 'documentos')}: ${partes.join(', ')}.`}
    </Typography>
  );
}

async function Lista({
  searchParams,
}: {
  searchParams: PageProps<'/painel/acervo'>['searchParams'];
}) {
  const filtro = filtroDaUrl(await searchParams);
  const r = await listarAcervo();
  if (!r.ok) return <EstadoErro falha={r.falha} />;
  const filtrados = filtrar(r.dados, filtro);
  const ultima = Math.max(1, Math.ceil(filtrados.length / filtro.porPagina));
  if (filtro.pagina > ultima)
    redirect(urlDaLista({ ...filtro, pagina: ultima }));
  const inicio = (filtro.pagina - 1) * filtro.porPagina;
  return (
    <Stack spacing={2}>
      <Resumo documentos={r.dados} />
      <TabelaAcervo
        filtro={filtro}
        itens={filtrados.slice(inicio, inicio + filtro.porPagina)}
        total={filtrados.length}
      />
    </Stack>
  );
}

const COLUNAS_DO_ACERVO = [
  { titulo: 'Documento', tipo: 'nome' },
  { titulo: 'Estado', tipo: 'situacao' },
  { titulo: 'Trechos', tipo: 'data' },
  { titulo: 'Indexado em', tipo: 'dataHora' },
  { titulo: 'Ações', tipo: 'acoes' },
] as const;

export default function PaginaAcervo(props: PageProps<'/painel/acervo'>) {
  return (
    <Stack spacing={3}>
      <CabecalhoPagina
        titulo="Acervo"
        descricao="Os documentos oficiais que o agente consulta para responder. Aqui você acompanha o índice, tira um documento da busca e envia o arquivo que o site de origem bloqueia. Incluir um documento ou trocar a versão passa pela revisão do manifesto do acervo, com a equipe técnica."
      />
      <Suspense
        fallback={
          <Carregando espaco={2}>
            <Skeleton variant="text" width="45%" sx={{ typography: 'body2' }} />
            <EsqueletoFiltros filtros={1} />
            <EsqueletoTabela colunas={COLUNAS_DO_ACERVO} situacao />
          </Carregando>
        }
      >
        <Lista searchParams={props.searchParams} />
      </Suspense>
    </Stack>
  );
}

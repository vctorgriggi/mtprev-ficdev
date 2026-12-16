import Button from '@mui/material/Button';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import type { Metadata } from 'next';
import { redirect } from 'next/navigation';
import { Suspense } from 'react';

import { plural } from '@/core/lib/formatos';
import { EsqueletoFiltros } from '@/core/painel/barra-filtros';
import { Carregando, EsqueletoTabela } from '@/core/painel/esqueletos';
import { CabecalhoPagina, EstadoErro } from '@/core/painel/textos';
import { usuarioAtual } from '@/features/autenticacao/api';
import { assuntosDosDados, listarRelatorios } from '@/features/relatorios/api';
import {
  aguardamRevisao,
  filtrar,
  filtroDaUrl,
  urlDaLista,
} from '@/features/relatorios/lista';
import { REVISAM_RELATORIO } from '@/features/relatorios/tipos';
import { nomesDosServicos } from '@/features/servicos/api';

import { GerarRelatorio } from './_componentes/gerar-relatorio';
import { TabelaRelatorios } from './_componentes/tabela-relatorios';

export const metadata: Metadata = { title: 'Relatórios' };

const COLUNAS_DOS_RELATORIOS = [
  { titulo: 'Relatório', tipo: 'nome' },
  { titulo: 'Situação', tipo: 'situacao' },
  { titulo: 'Versão', tipo: 'data' },
  { titulo: 'Atualizado em', tipo: 'dataHora' },
  { titulo: 'Ações', tipo: 'acoes' },
] as const;

async function Lista({
  searchParams,
  revisa,
}: {
  searchParams: PageProps<'/painel/relatorios'>['searchParams'];
  revisa: boolean;
}) {
  const filtro = filtroDaUrl(await searchParams);
  const [r, nomes] = await Promise.all([
    listarRelatorios(),
    nomesDosServicos(),
  ]);
  if (!r.ok) return <EstadoErro falha={r.falha} />;
  const filtrados = filtrar(r.dados, filtro);
  const ultima = Math.max(1, Math.ceil(filtrados.length / filtro.porPagina));
  if (filtro.pagina > ultima)
    redirect(urlDaLista({ ...filtro, pagina: ultima }));
  const inicio = (filtro.pagina - 1) * filtro.porPagina;
  const fila = aguardamRevisao(r.dados);
  return (
    <Stack spacing={2}>
      {revisa && (
        <Typography variant="body2" color="textSecondary">
          {fila === 0
            ? 'Nenhum relatório espera revisão.'
            : `${plural(fila, 'relatório espera', 'relatórios esperam')} revisão.`}
        </Typography>
      )}
      <TabelaRelatorios
        filtro={filtro}
        itens={filtrados.slice(inicio, inicio + filtro.porPagina)}
        total={filtrados.length}
        comFiltro={revisa}
        nomesServico={nomes}
      />
    </Stack>
  );
}

async function Gerar() {
  // Sem os assuntos (a API falhou), o formulário segue com "Todos os assuntos".
  const r = await assuntosDosDados();
  return <GerarRelatorio assuntos={r.ok ? r.dados : []} />;
}

async function Pagina(props: PageProps<'/painel/relatorios'>) {
  const eu = await usuarioAtual();
  const revisa = eu.ok && REVISAM_RELATORIO.includes(eu.dados.perfil);
  return (
    <Stack spacing={3}>
      <CabecalhoPagina
        titulo="Relatórios gerenciais"
        descricao={
          revisa
            ? 'O modelo redige a minuta a partir dos indicadores calculados, e um programa confere cada número. Você revisa, edita e aprova, reprova ou pede correção, mas não aprova o que gerou ou editou; o gestor só vê o que for aprovado.'
            : 'Os relatórios gerenciais aprovados pela gestão estratégica, com os indicadores que cada um usou.'
        }
        acao={
          revisa ? (
            <Suspense
              fallback={
                <Button variant="contained" disabled>
                  Gerar relatório
                </Button>
              }
            >
              <Gerar />
            </Suspense>
          ) : undefined
        }
      />
      <Suspense
        fallback={
          <Carregando espaco={2}>
            <Skeleton variant="text" width="35%" sx={{ typography: 'body2' }} />
            {revisa && <EsqueletoFiltros filtros={0} />}
            <EsqueletoTabela colunas={COLUNAS_DOS_RELATORIOS} situacao />
          </Carregando>
        }
      >
        <Lista searchParams={props.searchParams} revisa={revisa} />
      </Suspense>
    </Stack>
  );
}

export default function PaginaRelatorios(
  props: PageProps<'/painel/relatorios'>,
) {
  return (
    <Suspense
      fallback={
        <Carregando espaco={3}>
          <Skeleton variant="text" width="40%" sx={{ typography: 'h4' }} />
          <EsqueletoTabela colunas={COLUNAS_DOS_RELATORIOS} situacao />
        </Carregando>
      }
    >
      <Pagina {...props} />
    </Suspense>
  );
}

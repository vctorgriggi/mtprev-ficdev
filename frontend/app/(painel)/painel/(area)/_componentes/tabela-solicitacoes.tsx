'use client';

import Box from '@mui/material/Box';
import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import Tab from '@mui/material/Tab';
import Tabs from '@mui/material/Tabs';
import Typography from '@mui/material/Typography';
import type { GridColDef } from '@mui/x-data-grid';
import { useRouter } from 'next/navigation';
import { useMemo, useTransition } from 'react';

import { dataHora, haQuantoTempo, numero } from '@/core/lib/formatos';
import { avisarNavegacao } from '@/core/navegacao/barra-progresso';
import {
  CartaoFiltros,
  FiltroSelect,
  FiltroTexto,
  useFiltros,
} from '@/core/painel/cartao-filtros';
import {
  CelulaData,
  CelulaEmpilhada,
  CelulaSecundaria,
  CelulaSituacao,
} from '@/core/painel/celulas';
import { COLUNAS } from '@/core/painel/grade';
import { colunaVer, TabelaLista } from '@/core/painel/tabela-lista';
import {
  CODIGOS_SERVICO,
  type CodigoServico,
  type NomesServico,
} from '@/features/servicos/tipos';
import {
  type Aba,
  ABAS,
  type FiltroFila,
  filtroPadrao,
  limparProtocolo,
  type PaginaFila,
  ROTULO_ABA,
  SITUACOES_EM_ABERTO,
  urlDaFila,
} from '@/features/solicitacoes/fila';
import {
  ROTULO_CANAL,
  ROTULO_SITUACAO,
  type Situacao,
  type SolicitacaoResumo,
  TOM_SITUACAO,
} from '@/features/solicitacoes/tipos';

const LEAD: Record<Aba, string> = {
  em_aberto:
    'Os pedidos que ainda esperam resposta, do mais antigo para o mais novo: o prazo corre desde a abertura. Abra um para ver a minuta e decidir.',
  respondidas:
    'O que já foi respondido ao solicitante, do mais recente para o mais antigo.',
};

const VAZIO: Record<Aba, string> = {
  em_aberto: 'Nenhuma solicitação esperando resposta.',
  respondidas: 'Nenhuma solicitação respondida.',
};

const TODAS = '';

const href = (s: SolicitacaoResumo) => `/painel/solicitacoes/${s.protocolo}`;

/** Os campos da barra, todos texto: '' é "sem filtro". */
interface CamposFiltro {
  busca: string;
  situacao: string;
  servico: string;
}

const camposDe = (f: FiltroFila): CamposFiltro => ({
  busca: f.protocolo,
  situacao: f.situacao,
  servico: f.servico,
});

function colunasDa(
  aba: Aba,
  nomes: NomesServico,
  agora: Date,
): GridColDef<SolicitacaoResumo>[] {
  const servico = (s: SolicitacaoResumo) => nomes[s.servico] ?? s.servico;
  return [
    {
      field: 'protocolo',
      headerName: 'Solicitação',
      ...COLUNAS.nome,
      renderCell: ({ row }) => (
        <CelulaEmpilhada principal={row.protocolo} apoio={servico(row)} />
      ),
    },
    {
      field: 'canal',
      headerName: 'Canal',
      ...COLUNAS.tipo,
      renderCell: ({ row }) => (
        <CelulaSecundaria valor={ROTULO_CANAL[row.canal]} />
      ),
    },
    // Na aba das respondidas, todas têm a mesma situação: a coluna não diria nada.
    ...(aba === 'em_aberto'
      ? [
          {
            field: 'situacao',
            headerName: 'Situação',
            ...COLUNAS.situacao,
            renderCell: ({ row }) => (
              <CelulaSituacao
                rotulo={ROTULO_SITUACAO[row.situacao]}
                tom={TOM_SITUACAO[row.situacao]}
              />
            ),
          } satisfies GridColDef<SolicitacaoResumo>,
        ]
      : []),
    aba === 'em_aberto'
      ? {
          field: 'criadaEm',
          headerName: 'Aberta em',
          ...COLUNAS.dataHora,
          renderCell: ({ row }) => (
            <CelulaData
              valor={dataHora(row.criadaEm)}
              apoio={haQuantoTempo(row.criadaEm, agora)}
            />
          ),
        }
      : {
          field: 'atualizadaEm',
          headerName: 'Atualizada em',
          ...COLUNAS.dataHora,
          renderCell: ({ row }) => (
            <CelulaData valor={dataHora(row.atualizadaEm)} />
          ),
        },
    colunaVer(href),
  ];
}

export function FilaDeSolicitacoes({
  filtro,
  pagina,
  emAberto,
  nomesServico,
  agora,
}: {
  filtro: FiltroFila;
  pagina: PaginaFila;
  /** O total da aba "Em aberto", sem filtro; `null` se a contagem falhou. */
  emAberto: number | null;
  nomesServico: NomesServico;
  /** A hora do servidor: servidor e navegador contam os mesmos dias. */
  agora: string;
}) {
  const router = useRouter();
  const [atualizando, iniciar] = useTransition();
  const ir = (destino: FiltroFila) => {
    avisarNavegacao();
    // Sem rolar ao topo: trocar de página ou de filtro mantém a tabela onde estava.
    iniciar(() => router.push(urlDaFila(destino), { scroll: false }));
  };
  const filtros = useFiltros(
    camposDe(filtro),
    camposDe(filtroPadrao(filtro.aba)),
    (c) =>
      ir({
        ...filtro,
        pagina: 1,
        protocolo: limparProtocolo(c.busca),
        situacao: c.situacao as Situacao | '',
        servico: c.servico as CodigoServico | '',
      }),
  );
  const colunas = useMemo(
    () => colunasDa(filtro.aba, nomesServico, new Date(agora)),
    [filtro.aba, nomesServico, agora],
  );
  const filtrado = Boolean(
    filtro.protocolo || filtro.situacao || filtro.servico,
  );

  return (
    <Box>
      <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Tabs
          value={filtro.aba}
          onChange={(_e, aba: Aba) => ir(filtroPadrao(aba))}
          aria-label="Situação das solicitações"
          variant="scrollable"
          scrollButtons="auto"
          allowScrollButtonsMobile
        >
          {ABAS.map((a) => (
            <Tab
              key={a}
              value={a}
              label={
                a === 'em_aberto' && emAberto
                  ? `${ROTULO_ABA[a]} (${numero(emAberto)})`
                  : ROTULO_ABA[a]
              }
              id={`aba-${a}`}
              aria-controls="painel-fila"
              sx={{ textTransform: 'none', fontWeight: 500, minHeight: 48 }}
            />
          ))}
        </Tabs>
      </Box>
      <Stack
        role="tabpanel"
        id="painel-fila"
        aria-labelledby={`aba-${filtro.aba}`}
        spacing={2}
        sx={{ pt: 3 }}
      >
        <Typography variant="body2" color="text.secondary">
          {LEAD[filtro.aba]}
        </Typography>
        <CartaoFiltros
          {...filtros.barra}
          busca={
            <FiltroTexto
              id="filtro-protocolo"
              rotulo="Buscar por protocolo"
              exemplo="Ex.: 13 ou MTP-2026-000013…"
              valor={filtros.rascunho.busca}
              aoMudar={filtros.definir('busca')}
              maximo={20}
            />
          }
        >
          {filtro.aba === 'em_aberto' && (
            <FiltroSelect
              key="situacao"
              id="filtro-situacao"
              rotulo="Situação"
              valor={filtros.rascunho.situacao}
              aoMudar={filtros.definir('situacao')}
            >
              <MenuItem value={TODAS}>Todas as situações</MenuItem>
              {SITUACOES_EM_ABERTO.map((s) => (
                <MenuItem key={s} value={s}>
                  {ROTULO_SITUACAO[s]}
                </MenuItem>
              ))}
            </FiltroSelect>
          )}
          <FiltroSelect
            key="servico"
            id="filtro-servico"
            rotulo="Serviço"
            valor={filtros.rascunho.servico}
            aoMudar={filtros.definir('servico')}
          >
            <MenuItem value={TODAS}>Todos os serviços</MenuItem>
            {CODIGOS_SERVICO.filter((c) => nomesServico[c]).map((c) => (
              <MenuItem key={c} value={c}>
                {nomesServico[c]}
              </MenuItem>
            ))}
          </FiltroSelect>
        </CartaoFiltros>
        <TabelaLista
          rotulo={ROTULO_ABA[filtro.aba]}
          linhas={pagina.itens}
          idDaLinha={(s) => s.protocolo}
          href={href}
          colunas={colunas}
          vazio={
            filtrado
              ? 'Nenhuma solicitação com esses filtros.'
              : VAZIO[filtro.aba]
          }
          movel={{
            titulo: (s) => s.protocolo,
            apoio: (s) =>
              `${nomesServico[s.servico] ?? s.servico} · aberta ${haQuantoTempo(s.criadaEm, new Date(agora))}`,
            situacao:
              filtro.aba === 'em_aberto'
                ? (s) => ({
                    rotulo: ROTULO_SITUACAO[s.situacao],
                    tom: TOM_SITUACAO[s.situacao],
                  })
                : undefined,
          }}
          paginacao={{
            pagina: filtro.pagina,
            porPagina: filtro.porPagina,
            total: pagina.total,
            aoMudar: (p, porPagina) => ir({ ...filtro, pagina: p, porPagina }),
          }}
          atualizando={atualizando}
        />
      </Stack>
    </Box>
  );
}

import Alert from '@mui/material/Alert';
import AlertTitle from '@mui/material/AlertTitle';
import Box from '@mui/material/Box';
import Divider from '@mui/material/Divider';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import { Fragment, Suspense } from 'react';

import { dataHora } from '@/core/lib/formatos';
import {
  CabecalhoFichaCarregando,
  Carregando,
  SecaoCarregando,
} from '@/core/painel/esqueletos';
import {
  CabecalhoFicha,
  Cartao,
  ColunaLateral,
  ColunaPrincipal,
  GradeFicha,
} from '@/core/painel/ficha';
import { EstadoErro, TituloSecao, ValorRotulado } from '@/core/painel/textos';
import { agenteDoRelatorio } from '@/features/auditoria/api';
import { usuarioAtual } from '@/features/autenticacao/api';
import { obterRelatorio } from '@/features/relatorios/api';
import {
  alertaLegivel,
  legivel,
  periodo,
  servicoDoRecorte,
  versaoDosDados,
} from '@/features/relatorios/apresentacao';
import {
  type Relatorio,
  REVISAM_RELATORIO,
  ROTULO_ATENDIMENTO,
  ROTULO_DECISAO,
  ROTULO_SITUACAO,
  TOM_SITUACAO,
} from '@/features/relatorios/tipos';
import { nomesDosServicos } from '@/features/servicos/api';
import { ROTULO_SITUACAO as ROTULO_PEDIDO } from '@/features/solicitacoes/tipos';

import { AgenteTrabalhando } from '../../_componentes/agente-trabalhando';

import { QuadroDoRelatorio } from './_componentes/quadro-do-relatorio';
import { RevisaoRelatorio } from './_componentes/revisao-relatorio';
import { TextoDoRelatorio } from './_componentes/texto-do-relatorio';

export async function generateMetadata({
  params,
}: PageProps<'/painel/relatorios/[id]'>): Promise<Metadata> {
  return { title: `Relatório nº ${(await params).id}` };
}

/** Versões e decisões numa linha do tempo só, da mais recente para a mais antiga. */
function Historico({ relatorio }: { relatorio: Relatorio }) {
  const eventos = [
    ...relatorio.versoes.map((v) => ({
      em: v.criadaEm,
      titulo: `Versão ${v.numero}`,
      apoio: v.doAgente
        ? 'Redigida pelo modelo'
        : `Editada por ${v.editadoPor ?? 'um analista'}`,
      texto:
        v.alertas.length > 0
          ? `${v.alertas.length} alerta(s) da conferência.`
          : null,
    })),
    ...relatorio.revisoes.map((r) => ({
      em: r.em,
      titulo: `${ROTULO_DECISAO[r.decisao]} a versão ${r.versao}`,
      apoio: r.revisor,
      texto: r.justificativa,
    })),
  ].sort((a, b) => b.em.localeCompare(a.em));
  return (
    <Stack component="ol" spacing={2} sx={{ m: 0, pl: 2.5 }}>
      {eventos.map((e, i) => (
        <li key={`${e.em}-${i}`}>
          <Typography sx={{ fontWeight: 600 }}>{e.titulo}</Typography>
          <Typography variant="body2" color="textSecondary">
            {dataHora(e.em)} · {e.apoio}
          </Typography>
          {e.texto && (
            <Typography
              variant="body2"
              sx={{ mt: 0.5, overflowWrap: 'anywhere' }}
            >
              {e.texto}
            </Typography>
          )}
        </li>
      ))}
    </Stack>
  );
}

const AGUARDAM_DECISAO: readonly Relatorio['situacao'][] = [
  'em_revisao',
  'em_correcao',
];

const AVISO_DA_SITUACAO: Partial<Record<Relatorio['situacao'], string>> = {
  em_correcao:
    'Correção pedida. Regere a minuta, para o modelo refazer com o que foi pedido, ou edite o texto.',
  reprovado:
    'Reprovado: não será publicado. Regerar recalcula os indicadores e escreve uma minuta nova.',
};

async function Ficha({
  params,
}: {
  params: PageProps<'/painel/relatorios/[id]'>['params'];
}) {
  const { id } = await params;
  const [r, eu, nomes, agente] = await Promise.all([
    obterRelatorio(id),
    usuarioAtual(),
    nomesDosServicos(),
    agenteDoRelatorio(id),
  ]);
  if (!r.ok) {
    if (r.falha.tipo === 'nao_encontrado') notFound();
    return <EstadoErro falha={r.falha} />;
  }
  const rel = r.dados;
  const revisa = eu.ok && REVISAM_RELATORIO.includes(eu.dados.perfil);
  const aviso = revisa ? AVISO_DA_SITUACAO[rel.situacao] : undefined;
  // Aprovado e reprovado já foram decididos: o alerta fica como registro, não como pendência.
  const decidir = AGUARDAM_DECISAO.includes(rel.situacao);

  return (
    <Stack>
      <CabecalhoFicha
        trilha={{ href: '/painel/relatorios', rotulo: 'Relatórios' }}
        titulo={`Relatório nº ${rel.id}`}
        situacao={{
          rotulo: ROTULO_SITUACAO[rel.situacao],
          tom: TOM_SITUACAO[rel.situacao],
        }}
        acoes={
          revisa && (
            <RevisaoRelatorio
              id={rel.id}
              versao={rel.versaoAtual}
              texto={rel.texto}
              situacao={rel.situacao}
              ehAutor={eu.ok && rel.autores.includes(eu.dados.login)}
            />
          )
        }
      />
      <GradeFicha>
        <ColunaPrincipal>
          <Cartao>
            {aviso && (
              <Alert severity="info" sx={{ mb: 3 }}>
                {aviso}
              </Alert>
            )}
            {revisa && rel.alertas.length > 0 && (
              <Alert severity={decidir ? 'warning' : 'info'} sx={{ mb: 3 }}>
                <AlertTitle>
                  {decidir
                    ? 'Confira antes de decidir: a conferência automática apontou'
                    : 'A conferência automática apontou nesta versão'}
                </AlertTitle>
                <Stack component="ul" spacing={0.5} sx={{ m: 0, pl: 2 }}>
                  {rel.alertas.map((a) => (
                    <li key={a}>{alertaLegivel(a)}</li>
                  ))}
                </Stack>
              </Alert>
            )}
            <TituloSecao>{`Texto (versão ${rel.versaoAtual})`}</TituloSecao>
            <TextoDoRelatorio texto={rel.texto} />
          </Cartao>
          {agente.ok && agente.dados.passos.length > 0 && (
            // Regerado, a ficha relida traz outra geração: o cartão recomeça dela.
            <AgenteTrabalhando key={rel.versaoAtual} inicial={agente.dados} />
          )}
          <Cartao>
            <TituloSecao>Indicadores usados</TituloSecao>
            <Typography variant="body2" color="textSecondary" sx={{ mb: 3 }}>
              Os números que o modelo recebeu, congelados na geração. Todo
              número do texto precisa estar aqui.
            </Typography>
            <Stack spacing={3}>
              {rel.quadros.map((q, i) => (
                <Fragment key={q.nome}>
                  {i > 0 && <Divider />}
                  <QuadroDoRelatorio quadro={q} />
                </Fragment>
              ))}
            </Stack>
          </Cartao>
        </ColunaPrincipal>

        <ColunaLateral>
          <Cartao>
            <TituloSecao>Recorte</TituloSecao>
            <Stack spacing={2}>
              <ValorRotulado rotulo="Período" valor={periodo(rel.filtros)} />
              <ValorRotulado
                rotulo="Assunto"
                valor={
                  rel.filtros.categoria
                    ? legivel(rel.filtros.categoria)
                    : 'Todos os assuntos'
                }
              />
              <ValorRotulado
                rotulo="Situação do atendimento"
                valor={
                  rel.filtros.situacao
                    ? ROTULO_ATENDIMENTO[rel.filtros.situacao]
                    : 'Todas as situações'
                }
              />
              {rel.filtros.servico && (
                <ValorRotulado
                  rotulo="Serviço dos pedidos"
                  valor={servicoDoRecorte(rel.filtros.servico, nomes)}
                />
              )}
              {rel.filtros.situacaoSolicitacao && (
                <ValorRotulado
                  rotulo="Situação dos pedidos"
                  valor={ROTULO_PEDIDO[rel.filtros.situacaoSolicitacao]}
                />
              )}
              <ValorRotulado
                rotulo="Versão dos dados"
                valor={versaoDosDados(rel.versaoDados)}
              />
              <Box
                component="details"
                sx={{ typography: 'body2', color: 'text.secondary' }}
              >
                <Box component="summary" sx={{ cursor: 'pointer' }}>
                  Identificador dos lotes
                </Box>
                <Typography
                  variant="body2"
                  sx={{ mt: 0.5, overflowWrap: 'anywhere' }}
                >
                  {rel.versaoDados}
                </Typography>
              </Box>
            </Stack>
          </Cartao>
          <Cartao>
            <TituloSecao>Histórico</TituloSecao>
            <Historico relatorio={rel} />
          </Cartao>
          <Cartao>
            <TituloSecao>Geração</TituloSecao>
            <Stack spacing={2}>
              <ValorRotulado rotulo="Pedido por" valor={rel.criadoPor} />
              <ValorRotulado
                rotulo="Criado em"
                valor={dataHora(rel.criadoEm)}
              />
              <ValorRotulado
                rotulo="Atualizado em"
                valor={dataHora(rel.atualizadoEm)}
              />
            </Stack>
          </Cartao>
        </ColunaLateral>
      </GradeFicha>
    </Stack>
  );
}

export default function PaginaRelatorio(
  props: PageProps<'/painel/relatorios/[id]'>,
) {
  return (
    <Suspense
      fallback={
        <Carregando espaco={0}>
          <CabecalhoFichaCarregando acoes={1} />
          <GradeFicha>
            <ColunaPrincipal>
              <Cartao>
                <SecaoCarregando linhas={12} />
              </Cartao>
              <Cartao>
                <SecaoCarregando linhas={8} />
              </Cartao>
            </ColunaPrincipal>
            <ColunaLateral>
              <Cartao>
                <SecaoCarregando itens={4} />
              </Cartao>
              <Cartao>
                <SecaoCarregando itens={3} />
              </Cartao>
            </ColunaLateral>
          </GradeFicha>
        </Carregando>
      }
    >
      <Ficha params={props.params} />
    </Suspense>
  );
}

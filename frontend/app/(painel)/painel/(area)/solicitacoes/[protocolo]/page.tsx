import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Divider from '@mui/material/Divider';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import { type ReactNode, Suspense } from 'react';

import { cpf, dataHora } from '@/core/lib/formatos';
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
  LinhaVazia,
} from '@/core/painel/ficha';
import { EstadoErro, TituloSecao, ValorRotulado } from '@/core/painel/textos';
import { acompanharAgente } from '@/features/auditoria/api';
import { LEEM_A_TRILHA } from '@/features/auditoria/tipos';
import { usuarioAtual } from '@/features/autenticacao/api';
import { ROTULO_PERFIL } from '@/features/autenticacao/tipos';
import { nomesDosServicos } from '@/features/servicos/api';
import { obterSolicitacao } from '@/features/solicitacoes/api';
import {
  descreverOrigem,
  orientacao,
  resumoDasVerificacoes,
  semAprovarOProprioTexto,
} from '@/features/solicitacoes/ficha';
import { filtroPadrao, urlDaFila } from '@/features/solicitacoes/fila';
import {
  type Anexo,
  type Complementacao,
  DECISOES_DO_PERFIL,
  EDITAM_MINUTA,
  type Minuta,
  REPROCESSAM,
  ROTULO_ATOR,
  ROTULO_CANAL,
  ROTULO_SITUACAO,
  type Solicitante,
  TOM_SITUACAO,
} from '@/features/solicitacoes/tipos';

import { AgenteTrabalhando } from '../../_componentes/agente-trabalhando';
import { TirarDuvida } from '../../_componentes/tirar-duvida';

import { Anexos } from './_componentes/anexos';
import { Reprocessar } from './_componentes/reprocessar';
import { RevisaoMinuta } from './_componentes/revisao-minuta';
import { TrilhaDeAuditoria } from './_componentes/trilha-de-auditoria';
import { Verificacoes } from './_componentes/verificacoes';

/** O CPF e o cadastro que bate com ele; só o login da área prova que é a própria pessoa. */
function QuemPediu({ solicitante }: { solicitante: Solicitante | null }) {
  if (!solicitante) return 'Não se identificou';
  const { cadastro } = solicitante;
  return (
    <>
      {cadastro
        ? `${cadastro.nome}, matrícula ${cadastro.matricula}`
        : 'Sem cadastro com este CPF'}
      <Typography component="span" variant="body2" color="textSecondary">
        {' · '}CPF {cpf(solicitante.cpf)},{' '}
        {solicitante.verificado
          ? 'verificado pelo login da área do segurado'
          : 'informado no portal, não verificado'}
      </Typography>
    </>
  );
}

type Fonte = Minuta['fontes'][number];

function lugar(f: Fonte): string | null {
  return f.pagina ? `p. ${f.pagina}` : f.secao;
}

/** Um bloco por documento: a minuta costuma citar vários trechos do mesmo. */
function porDocumento(fontes: Fonte[]): Fonte[][] {
  const grupos = new Map<string, Fonte[]>();
  for (const f of fontes)
    grupos.set(f.documento, [...(grupos.get(f.documento) ?? []), f]);
  return [...grupos.values()];
}

function SecaoResposta({
  minuta,
  acoes,
}: {
  minuta: Minuta;
  acoes?: ReactNode;
}) {
  return (
    <Cartao
      titulo={`Resposta proposta (versão ${minuta.versao})`}
      acoes={acoes}
    >
      {minuta.texto ? (
        <Typography sx={{ whiteSpace: 'pre-line', overflowWrap: 'anywhere' }}>
          {minuta.texto}
        </Typography>
      ) : (
        <Typography color="textSecondary">
          Esta versão não tem minuta. Um analista escreve a resposta em
          “Escrever minuta”.
        </Typography>
      )}
      {minuta.edicao && (
        <Typography variant="body2" color="textSecondary" sx={{ mt: 2 }}>
          Reescrita por {minuta.edicao.responsavel} em{' '}
          {dataHora(minuta.edicao.em)}.
        </Typography>
      )}
      {minuta.conclusao && (
        <Typography variant="body2" color="textSecondary" sx={{ mt: 2 }}>
          Conclusão proposta: {minuta.conclusao}
        </Typography>
      )}
      {minuta.revisao && (
        <Alert
          severity={minuta.revisao.decisao === 'aprovada' ? 'success' : 'info'}
          sx={{ mt: 3 }}
        >
          {ROTULO_SITUACAO[minuta.revisao.decisao]} por{' '}
          {minuta.revisao.responsavel} em {dataHora(minuta.revisao.em)}
          {minuta.revisao.justificativa && `: ${minuta.revisao.justificativa}`}
          {minuta.revisao.pendencias.length > 0 && (
            <>
              <Typography variant="body2" sx={{ mt: 1, fontWeight: 600 }}>
                O solicitante vê:
              </Typography>
              <Box component="ul" sx={{ m: 0, pl: 2.5 }}>
                {minuta.revisao.pendencias.map((p, i) => (
                  <li key={`${p}-${i}`}>{p}</li>
                ))}
              </Box>
            </>
          )}
        </Alert>
      )}
    </Cartao>
  );
}

/**
 * O que sustenta a resposta: as verificações e as fontes. Para quem decide, o que pede atenção
 * vem num alerta no topo.
 */
function SecaoConferencia({
  minuta,
  anexos,
  decidindo,
}: {
  minuta: Minuta;
  anexos: Anexo[];
  decidindo: boolean;
}) {
  const atencao = decidindo ? resumoDasVerificacoes(minuta.verificacoes) : null;
  return (
    <Cartao titulo="Conferência">
      {atencao && (
        <Alert severity={atencao.gravidade} sx={{ mb: 3 }}>
          {atencao.texto}
        </Alert>
      )}
      {minuta.dados.length > 0 && (
        <>
          <TituloSecao nivel="h3">Dados extraídos</TituloSecao>
          <Stack component="dl" spacing={1.5} sx={{ m: 0 }}>
            {minuta.dados.map((d) => (
              <div key={d.campo}>
                <Typography
                  component="dt"
                  variant="body2"
                  color="textSecondary"
                >
                  {d.campo}
                </Typography>
                <Typography component="dd" sx={{ m: 0 }}>
                  {d.valor === null ? '—' : String(d.valor)}
                </Typography>
                <Typography
                  component="dd"
                  variant="body2"
                  color="textSecondary"
                  sx={{ m: 0 }}
                >
                  {descreverOrigem(d.origem, anexos)}
                  {d.origem.trecho && `: “${d.origem.trecho}”`}
                </Typography>
              </div>
            ))}
          </Stack>
          <Divider sx={{ my: 3 }} />
        </>
      )}

      {minuta.verificacoes.length > 0 && (
        <>
          <Verificacoes verificacoes={minuta.verificacoes} />
          <Divider sx={{ my: 3 }} />
        </>
      )}

      {minuta.pendencias.length > 0 && (
        <>
          <TituloSecao nivel="h3">Pendências propostas pelo agente</TituloSecao>
          <Stack component="ul" spacing={0.5} sx={{ m: 0, pl: 2.5 }}>
            {minuta.pendencias.map((p, i) => (
              <Typography component="li" variant="body2" key={`${p}-${i}`}>
                {p}
              </Typography>
            ))}
          </Stack>
          <Divider sx={{ my: 3 }} />
        </>
      )}

      <TituloSecao nivel="h3">Fontes citadas</TituloSecao>
      {minuta.fontes.length === 0 ? (
        <Typography variant="body2" color="textSecondary">
          Nenhuma fonte citada.
        </Typography>
      ) : (
        <Stack component="ul" spacing={2.5} sx={{ m: 0, pl: 2.5 }}>
          {porDocumento(minuta.fontes).map(([primeira, ...demais]) => (
            <li key={primeira.documento}>
              <Typography sx={{ fontWeight: 600 }}>
                {primeira.titulo}
              </Typography>
              <Typography variant="body2" color="textSecondary">
                {primeira.documento}
                {primeira.versao && ` · versão ${primeira.versao}`}
              </Typography>
              <Stack spacing={0.75} sx={{ mt: 1 }}>
                {[primeira, ...demais].map((f, i) => (
                  <Typography
                    key={`${f.trecho}-${i}`}
                    variant="body2"
                    component="blockquote"
                    sx={{
                      m: 0,
                      pl: 1.5,
                      borderLeft: 2,
                      borderColor: 'divider',
                    }}
                  >
                    {f.trecho}
                    {lugar(f) && ` (${lugar(f)})`}
                  </Typography>
                ))}
              </Stack>
            </li>
          ))}
        </Stack>
      )}
    </Cartao>
  );
}

function Complementacoes({
  complementacoes,
  anexos,
}: {
  complementacoes: Complementacao[];
  anexos: Anexo[];
}) {
  return (
    <Stack spacing={3}>
      {complementacoes.map((c) => {
        const arquivos = anexos.filter((a) => a.complementacaoId === c.id);
        return (
          <Box key={c.id}>
            <Typography sx={{ fontWeight: 600 }}>
              Enviada em {dataHora(c.em)}
            </Typography>
            {c.pendencias.length > 0 && (
              <Box sx={{ mt: 1.5 }}>
                <Typography variant="body2" color="textSecondary">
                  O que foi pedido
                </Typography>
                <Box component="ul" sx={{ m: 0, mt: 0.5, pl: 2.5 }}>
                  {c.pendencias.map((p, i) => (
                    <Typography component="li" key={`${p}-${i}`}>
                      {p}
                    </Typography>
                  ))}
                </Box>
              </Box>
            )}
            <Stack spacing={1.5} sx={{ mt: 1.5 }}>
              <ValorRotulado rotulo="Resposta do solicitante" valor={c.texto} />
              <ValorRotulado
                rotulo="Arquivos"
                valor={
                  arquivos.length > 0
                    ? `${arquivos.map((a) => a.nome).join(', ')} (em Anexos)`
                    : 'Nenhum arquivo nesta complementação.'
                }
              />
            </Stack>
          </Box>
        );
      })}
    </Stack>
  );
}

/** O protocolo no título da aba: várias fichas abertas se distinguem. */
export async function generateMetadata({
  params,
}: PageProps<'/painel/solicitacoes/[protocolo]'>): Promise<Metadata> {
  return { title: `Solicitação ${(await params).protocolo}` };
}

async function Ficha({
  params,
}: {
  params: PageProps<'/painel/solicitacoes/[protocolo]'>['params'];
}) {
  const { protocolo } = await params;
  const [r, nomes, eu, agente] = await Promise.all([
    obterSolicitacao(protocolo),
    nomesDosServicos(),
    usuarioAtual(),
    acompanharAgente(protocolo),
  ]);
  if (!r.ok) {
    if (r.falha.tipo === 'nao_encontrado') notFound();
    return <EstadoErro falha={r.falha} />;
  }
  const s = r.dados;
  const escreveu = eu.ok && s.autoresDaMinuta.includes(eu.dados.login);
  const decisoes =
    s.situacao === 'aguardando_revisao' && s.minuta && eu.ok
      ? semAprovarOProprioTexto(
          DECISOES_DO_PERFIL[eu.dados.perfil] ?? [],
          escreveu,
        )
      : [];
  const reprocessa =
    s.situacao === 'erro_processamento' &&
    eu.ok &&
    REPROCESSAM.includes(eu.dados.perfil);
  const quando = new Map(s.complementacoes.map((c) => [c.id, c.em]));
  const origem = Object.fromEntries(
    s.anexos.map((a) => {
      const em = a.complementacaoId ? quando.get(a.complementacaoId) : null;
      return [a.id, em ? `Complementação de ${dataHora(em)}` : 'Na abertura'];
    }),
  );

  const fila = urlDaFila(
    filtroPadrao(s.situacao === 'respondida' ? 'respondidas' : 'em_aberto'),
  );

  return (
    <Stack>
      <CabecalhoFicha
        // Volta à aba em que a solicitação está; filtro e página voltam pelo navegador.
        trilha={{ href: fila, rotulo: 'Solicitações' }}
        titulo={`${nomes[s.servico] ?? s.servico} · ${s.protocolo}`}
        situacao={{
          rotulo: ROTULO_SITUACAO[s.situacao],
          tom: TOM_SITUACAO[s.situacao],
        }}
        acoes={reprocessa && <Reprocessar protocolo={s.protocolo} />}
        orientacao={orientacao(
          s.situacao,
          decisoes,
          reprocessa,
          Boolean(s.minuta?.texto),
          escreveu,
        )}
      />
      <GradeFicha>
        <ColunaPrincipal>
          <Cartao
            titulo="Pergunta do solicitante"
            acoes={<TirarDuvida servico={nomes[s.servico] ?? s.servico} />}
          >
            <Typography
              sx={{
                whiteSpace: 'pre-line',
                overflowWrap: 'anywhere',
                pl: 2,
                borderLeft: 3,
                borderColor: 'primary.main',
              }}
            >
              {s.texto || 'Pedido enviado por áudio, sem texto digitado.'}
            </Typography>
            {s.complementacoes.length > 0 && (
              <>
                <Divider sx={{ my: 3 }} />
                <TituloSecao nivel="h3">Complementações</TituloSecao>
                <Complementacoes
                  complementacoes={s.complementacoes}
                  anexos={s.anexos}
                />
              </>
            )}
          </Cartao>
          {agente.ok &&
            (agente.dados.emAndamento || agente.dados.passos.length > 0) && (
              <AgenteTrabalhando
                // A ficha relida depois do agente traz outra situação: o cartão recomeça dela.
                key={`${s.situacao}-${s.atualizadaEm}`}
                endereco={`/painel/solicitacoes/${s.protocolo}/agente`}
                inicial={agente.dados}
                releAoTerminar
              />
            )}
          {s.minuta && (
            <SecaoResposta
              minuta={s.minuta}
              acoes={
                decisoes.length > 0 && (
                  <RevisaoMinuta
                    protocolo={s.protocolo}
                    versao={s.minuta.versao}
                    texto={s.minuta.texto}
                    podeEditar={
                      eu.ok && EDITAM_MINUTA.includes(eu.dados.perfil)
                    }
                    decisoes={decisoes}
                    escreveu={escreveu}
                    pendenciasPropostas={s.minuta.pendencias}
                  />
                )
              }
            />
          )}
          {s.minuta && (
            <SecaoConferencia
              minuta={s.minuta}
              anexos={s.anexos}
              decidindo={decisoes.length > 0}
            />
          )}
          {eu.ok && LEEM_A_TRILHA.includes(eu.dados.perfil) && (
            <Suspense
              fallback={
                <Cartao>
                  <SecaoCarregando linhas={1} itens={3} />
                </Cartao>
              }
            >
              <TrilhaDeAuditoria protocolo={s.protocolo} />
            </Suspense>
          )}
        </ColunaPrincipal>

        <ColunaLateral>
          <Cartao titulo="Sobre o pedido">
            <Stack spacing={2}>
              <ValorRotulado
                rotulo="Serviço"
                valor={
                  nomes[s.servico]
                    ? `${nomes[s.servico]} (${s.servico})`
                    : s.servico
                }
              />
              <ValorRotulado rotulo="Canal" valor={ROTULO_CANAL[s.canal]} />
              <ValorRotulado
                rotulo="Solicitante"
                valor={<QuemPediu solicitante={s.solicitante} />}
              />
              <ValorRotulado rotulo="Aberta em" valor={dataHora(s.criadaEm)} />
              <ValorRotulado
                rotulo="Atualizada em"
                valor={dataHora(s.atualizadaEm)}
              />
            </Stack>
          </Cartao>
          <Cartao titulo="Anexos">
            {s.anexos.length === 0 ? (
              <LinhaVazia>Nenhum arquivo enviado.</LinhaVazia>
            ) : (
              <Anexos
                protocolo={s.protocolo}
                anexos={s.anexos}
                origem={origem}
              />
            )}
          </Cartao>
          <Cartao titulo="Histórico">
            <Stack component="ol" spacing={2} sx={{ m: 0, pl: 2.5 }}>
              {s.historico.map((h, i) => (
                <li key={`${h.para}-${i}`}>
                  <Typography sx={{ fontWeight: 600 }}>
                    {h.de
                      ? `${ROTULO_SITUACAO[h.de]} → ${ROTULO_SITUACAO[h.para]}`
                      : ROTULO_SITUACAO[h.para]}
                  </Typography>
                  <Typography variant="body2" color="textSecondary">
                    {dataHora(h.em)} · {ROTULO_ATOR[h.ator]}
                    {h.perfil ? ` (${ROTULO_PERFIL[h.perfil]})` : ''}
                  </Typography>
                  {h.justificativa && (
                    <Typography
                      variant="body2"
                      sx={{ mt: 0.5, overflowWrap: 'anywhere' }}
                    >
                      {h.justificativa}
                    </Typography>
                  )}
                </li>
              ))}
            </Stack>
          </Cartao>
        </ColunaLateral>
      </GradeFicha>
    </Stack>
  );
}

export default function PaginaSolicitacao(
  props: PageProps<'/painel/solicitacoes/[protocolo]'>,
) {
  return (
    <Suspense
      fallback={
        <Carregando espaco={0}>
          <CabecalhoFichaCarregando />
          <GradeFicha>
            <ColunaPrincipal>
              <Cartao>
                <SecaoCarregando linhas={3} />
              </Cartao>
              <Cartao>
                <Stack spacing={3}>
                  <SecaoCarregando linhas={10} />
                  <SecaoCarregando itens={2} />
                </Stack>
              </Cartao>
            </ColunaPrincipal>
            <ColunaLateral>
              <Cartao>
                <SecaoCarregando campos={5} />
              </Cartao>
              <Cartao>
                <SecaoCarregando linhas={1} />
              </Cartao>
              <Cartao>
                <SecaoCarregando itens={5} />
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

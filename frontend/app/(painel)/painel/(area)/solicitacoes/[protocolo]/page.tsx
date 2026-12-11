import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Chip from '@mui/material/Chip';
import Divider from '@mui/material/Divider';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import { Suspense } from 'react';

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
import { LinkVoltar } from '@/core/painel/links';
import {
  EstadoErro,
  TituloSecao,
  ValoresRotulados,
  ValorRotulado,
} from '@/core/painel/textos';
import { LE_A_TRILHA } from '@/features/auditoria/tipos';
import { usuarioAtual } from '@/features/autenticacao/api';
import { ROTULO_PERFIL } from '@/features/autenticacao/tipos';
import { nomesDosServicos } from '@/features/servicos/api';
import { obterSolicitacao } from '@/features/solicitacoes/api';
import { filtroPadrao, urlDaFila } from '@/features/solicitacoes/fila';
import {
  type Anexo,
  type Complementacao,
  DECISOES_DO_PERFIL,
  EDITA_MINUTA,
  type Minuta,
  REPROCESSAM,
  ROTULO_ATOR,
  ROTULO_CANAL,
  ROTULO_SITUACAO,
  type Solicitante,
  TOM_SITUACAO,
} from '@/features/solicitacoes/tipos';

import { Anexos } from './_componentes/anexos';
import { Reprocessar } from './_componentes/reprocessar';
import { RevisaoMinuta } from './_componentes/revisao-minuta';
import { TrilhaDeAuditoria } from './_componentes/trilha-de-auditoria';

const COR_VERIFICACAO = {
  ok: 'success',
  falhou: 'error',
  inconclusivo: 'warning',
} as const;

const ROTULO_VERIFICACAO = {
  ok: 'OK',
  falhou: 'Falhou',
  inconclusivo: 'Inconclusiva',
} as const;

/** O CPF e o cadastro que bate com ele; só o login da área prova que é a própria pessoa. */
function QuemPediu({ solicitante }: { solicitante: Solicitante | null }) {
  if (!solicitante) return 'Não se identificou';
  const { cadastro } = solicitante;
  return (
    <>
      {cadastro
        ? `${cadastro.nome}, matrícula ${cadastro.matricula}`
        : 'Sem cadastro com este CPF'}
      <Typography component="span" variant="body2" color="text.secondary">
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

function SecaoMinuta({ minuta }: { minuta: Minuta }) {
  return (
    <Cartao>
      <TituloSecao>{`Minuta da resposta (versão ${minuta.versao})`}</TituloSecao>
      {minuta.texto ? (
        <Typography sx={{ whiteSpace: 'pre-line', overflowWrap: 'anywhere' }}>
          {minuta.texto}
        </Typography>
      ) : (
        <Typography color="text.secondary">
          Esta versão não tem minuta. Um analista escreve a resposta em
          “Escrever minuta”.
        </Typography>
      )}
      {minuta.edicao && (
        <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
          Reescrita por {minuta.edicao.responsavel} em{' '}
          {dataHora(minuta.edicao.em)}.
        </Typography>
      )}
      {minuta.conclusao && (
        <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
          Conclusão proposta: {minuta.conclusao}
        </Typography>
      )}

      {minuta.verificacoes.length > 0 && (
        <>
          <Divider sx={{ my: 3 }} />
          <Typography component="h3" sx={{ fontWeight: 600, mb: 1 }}>
            Verificações
          </Typography>
          <Stack
            component="ul"
            spacing={1}
            sx={{ m: 0, pl: 0, listStyle: 'none' }}
          >
            {minuta.verificacoes.map((v, i) => (
              <Stack
                component="li"
                key={`${v.regra}-${i}`}
                direction="row"
                spacing={1.5}
                sx={{ alignItems: 'flex-start' }}
              >
                <Chip
                  size="small"
                  variant="outlined"
                  color={COR_VERIFICACAO[v.resultado]}
                  label={ROTULO_VERIFICACAO[v.resultado]}
                  sx={{ flexShrink: 0, minWidth: 96 }}
                />
                {/* Alinha a primeira linha do texto ao centro do chip (24px). */}
                <Typography variant="body2" sx={{ pt: '2px', minWidth: 0 }}>
                  {v.regra}
                  {v.detalhe && ` — ${v.detalhe}`}
                </Typography>
              </Stack>
            ))}
          </Stack>
        </>
      )}

      {minuta.pendencias.length > 0 && (
        <>
          <Divider sx={{ my: 3 }} />
          <Typography component="h3" sx={{ fontWeight: 600, mb: 1 }}>
            Pendências propostas pelo agente
          </Typography>
          <Stack component="ul" spacing={0.5} sx={{ m: 0, pl: 2.5 }}>
            {minuta.pendencias.map((p, i) => (
              <Typography component="li" variant="body2" key={`${p}-${i}`}>
                {p}
              </Typography>
            ))}
          </Stack>
        </>
      )}

      <Divider sx={{ my: 3 }} />
      <Typography component="h3" sx={{ fontWeight: 600, mb: 1 }}>
        Fontes citadas
      </Typography>
      {minuta.fontes.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          Nenhuma fonte citada.
        </Typography>
      ) : (
        <Stack component="ul" spacing={2.5} sx={{ m: 0, pl: 2.5 }}>
          {porDocumento(minuta.fontes).map(([primeira, ...demais]) => (
            <li key={primeira.documento}>
              <Typography sx={{ fontWeight: 600 }}>
                {primeira.titulo}
              </Typography>
              <Typography variant="body2" color="text.secondary">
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
                <Typography variant="body2" color="text.secondary">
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
  const [r, nomes, eu] = await Promise.all([
    obterSolicitacao(protocolo),
    nomesDosServicos(),
    usuarioAtual(),
  ]);
  if (!r.ok) {
    if (r.falha.tipo === 'nao_encontrado') notFound();
    return <EstadoErro falha={r.falha} />;
  }
  const s = r.dados;
  const decisoes =
    s.situacao === 'aguardando_revisao' && s.minuta && eu.ok
      ? (DECISOES_DO_PERFIL[eu.dados.perfil] ?? [])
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

  return (
    <Stack>
      <LinkVoltar
        // Volta à aba em que a solicitação está; filtro e página voltam pelo navegador.
        href={urlDaFila(
          filtroPadrao(
            s.situacao === 'respondida' ? 'respondidas' : 'em_aberto',
          ),
        )}
        rotulo="Solicitações"
      />
      <GradeFicha>
        <ColunaPrincipal>
          <Cartao>
            <CabecalhoFicha
              titulo={`Solicitação ${s.protocolo}`}
              situacao={{
                rotulo: ROTULO_SITUACAO[s.situacao],
                tom: TOM_SITUACAO[s.situacao],
              }}
              acoes={
                (decisoes.length > 0 && (
                  <RevisaoMinuta
                    protocolo={s.protocolo}
                    versao={s.minuta?.versao ?? 1}
                    texto={s.minuta?.texto ?? null}
                    podeEditar={eu.ok && eu.dados.perfil === EDITA_MINUTA}
                    decisoes={decisoes}
                    pendenciasPropostas={s.minuta?.pendencias ?? []}
                  />
                )) ||
                (reprocessa && <Reprocessar protocolo={s.protocolo} />)
              }
            />
            <TituloSecao>Pedido</TituloSecao>
            <ValoresRotulados>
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
            </ValoresRotulados>
            <Box sx={{ mt: 2 }}>
              <ValorRotulado
                rotulo="Texto do solicitante"
                valor={
                  s.texto || 'Pedido enviado por áudio (sem texto digitado).'
                }
              />
            </Box>
            {s.complementacoes.length > 0 && (
              <>
                <Divider sx={{ my: 3 }} />
                <TituloSecao>Complementações</TituloSecao>
                <Complementacoes
                  complementacoes={s.complementacoes}
                  anexos={s.anexos}
                />
              </>
            )}
          </Cartao>
          {s.minuta && <SecaoMinuta minuta={s.minuta} />}
          {eu.ok && eu.dados.perfil === LE_A_TRILHA && (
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
          <Cartao>
            <TituloSecao>Anexos</TituloSecao>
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
          <Cartao>
            <TituloSecao>Histórico</TituloSecao>
            <Stack component="ol" spacing={2} sx={{ m: 0, pl: 2.5 }}>
              {s.historico.map((h, i) => (
                <li key={`${h.para}-${i}`}>
                  <Typography sx={{ fontWeight: 600 }}>
                    {h.de
                      ? `${ROTULO_SITUACAO[h.de]} → ${ROTULO_SITUACAO[h.para]}`
                      : ROTULO_SITUACAO[h.para]}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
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
          <Cartao>
            <TituloSecao>Recebimento</TituloSecao>
            <Stack spacing={2}>
              <ValorRotulado rotulo="Aberta em" valor={dataHora(s.criadaEm)} />
              <ValorRotulado
                rotulo="Atualizada em"
                valor={dataHora(s.atualizadaEm)}
              />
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
          <LinkVoltar
            href={urlDaFila(filtroPadrao('em_aberto'))}
            rotulo="Solicitações"
          />
          <GradeFicha>
            <ColunaPrincipal>
              <Cartao>
                <CabecalhoFichaCarregando acoes={1} />
                <SecaoCarregando campos={3} linhas={3} />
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
                <SecaoCarregando linhas={1} />
              </Cartao>
              <Cartao>
                <SecaoCarregando itens={5} />
              </Cartao>
              <Cartao>
                <SecaoCarregando itens={2} />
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

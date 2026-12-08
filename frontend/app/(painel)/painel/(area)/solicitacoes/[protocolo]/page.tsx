import Alert from '@mui/material/Alert';
import Chip from '@mui/material/Chip';
import Divider from '@mui/material/Divider';
import Link from '@mui/material/Link';
import Paper from '@mui/material/Paper';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { notFound } from 'next/navigation';
import { Suspense } from 'react';

import { dataHora } from '@/core/lib/formatos';
import {
  CabecalhoPagina,
  EstadoErro,
  TituloSecao,
  ValoresRotulados,
  ValorRotulado,
} from '@/core/painel/textos';
import { COR_DO_TOM } from '@/core/painel/tom';
import { usuarioAtual } from '@/features/autenticacao/api';
import { nomesDosServicos } from '@/features/servicos/api';
import { tamanhoLegivel } from '@/features/solicitacoes/anexos';
import { obterSolicitacao } from '@/features/solicitacoes/api';
import {
  DECISOES_DO_PERFIL,
  EDITA_MINUTA,
  type Minuta,
  ROTULO_ATOR,
  ROTULO_CANAL,
  ROTULO_SITUACAO,
  TOM_SITUACAO,
} from '@/features/solicitacoes/tipos';

import { RevisaoMinuta } from './_componentes/revisao-minuta';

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
    <Paper variant="outlined" sx={{ p: 3 }}>
      <TituloSecao>{`Minuta da resposta (versão ${minuta.versao})`}</TituloSecao>
      {minuta.texto ? (
        <Typography sx={{ whiteSpace: 'pre-line', overflowWrap: 'anywhere' }}>
          {minuta.texto}
        </Typography>
      ) : (
        <Typography color="text.secondary">
          O agente não redigiu minuta para esta solicitação.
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
                spacing={1}
                sx={{ alignItems: 'baseline' }}
              >
                <Chip
                  size="small"
                  variant="outlined"
                  color={COR_VERIFICACAO[v.resultado]}
                  label={ROTULO_VERIFICACAO[v.resultado]}
                />
                <Typography variant="body2">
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
            Pendências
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

      {minuta.revisao && (
        <Alert
          severity={minuta.revisao.decisao === 'aprovada' ? 'success' : 'info'}
          sx={{ mt: 3 }}
        >
          {ROTULO_SITUACAO[minuta.revisao.decisao]} por{' '}
          {minuta.revisao.responsavel} em {dataHora(minuta.revisao.em)}
          {minuta.revisao.justificativa && `: ${minuta.revisao.justificativa}`}
        </Alert>
      )}
    </Paper>
  );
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
    return <EstadoErro mensagem={r.falha.mensagem} />;
  }
  const s = r.dados;
  const decisoes =
    s.situacao === 'aguardando_revisao' && s.minuta && eu.ok
      ? (DECISOES_DO_PERFIL[eu.dados.perfil] ?? [])
      : [];
  const situacao = (
    <Chip
      size="small"
      variant="outlined"
      color={COR_DO_TOM[TOM_SITUACAO[s.situacao]]}
      label={ROTULO_SITUACAO[s.situacao]}
    />
  );

  return (
    <>
      <CabecalhoPagina
        titulo={`Solicitação ${s.protocolo}`}
        descricao={`Aberta em ${dataHora(s.criadaEm)}`}
      />
      <Paper variant="outlined" sx={{ p: 3 }}>
        <TituloSecao>Dados</TituloSecao>
        <ValoresRotulados>
          <ValorRotulado
            rotulo="Serviço"
            valor={
              nomes[s.servico]
                ? `${nomes[s.servico]} (${s.servico})`
                : s.servico
            }
          />
          <ValorRotulado rotulo="Situação" valor={situacao} />
          <ValorRotulado rotulo="Canal" valor={ROTULO_CANAL[s.canal]} />
          <ValorRotulado
            rotulo="Atualizada em"
            valor={dataHora(s.atualizadaEm)}
          />
        </ValoresRotulados>
      </Paper>
      <Paper variant="outlined" sx={{ p: 3 }}>
        <TituloSecao>Texto do solicitante</TituloSecao>
        <Typography sx={{ whiteSpace: 'pre-line', overflowWrap: 'anywhere' }}>
          {s.texto}
        </Typography>
      </Paper>
      <Paper variant="outlined" sx={{ p: 3 }}>
        <TituloSecao>Anexos</TituloSecao>
        {s.anexos.length === 0 ? (
          <Typography color="text.secondary">
            O solicitante não enviou arquivos.
          </Typography>
        ) : (
          <Stack component="ul" spacing={1} sx={{ m: 0, pl: 2.5 }}>
            {s.anexos.map((a) => (
              <li key={a.id}>
                <Link
                  href={`/painel/solicitacoes/${s.protocolo}/anexos/${a.id}`}
                  download={a.nome}
                  sx={{ overflowWrap: 'anywhere' }}
                >
                  {a.nome}
                </Link>
                <Typography
                  component="span"
                  variant="body2"
                  color="text.secondary"
                >
                  {` · ${a.tipo} · ${tamanhoLegivel(a.tamanho)}`}
                </Typography>
              </li>
            ))}
          </Stack>
        )}
      </Paper>
      {s.minuta && <SecaoMinuta minuta={s.minuta} />}
      {decisoes.length > 0 && (
        <Paper variant="outlined" sx={{ p: 3 }}>
          <TituloSecao>Revisão</TituloSecao>
          <RevisaoMinuta
            protocolo={s.protocolo}
            versao={s.minuta?.versao ?? 1}
            texto={s.minuta?.texto ?? null}
            podeEditar={eu.ok && eu.dados.perfil === EDITA_MINUTA}
            decisoes={decisoes}
          />
        </Paper>
      )}
      <Paper variant="outlined" sx={{ p: 3 }}>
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
                {h.perfil ? ` (${h.perfil})` : ''}
              </Typography>
              {h.justificativa && (
                <Typography variant="body2">{h.justificativa}</Typography>
              )}
            </li>
          ))}
        </Stack>
      </Paper>
    </>
  );
}

export default function PaginaSolicitacao(
  props: PageProps<'/painel/solicitacoes/[protocolo]'>,
) {
  return (
    <Suspense fallback={<Skeleton variant="rounded" height={480} />}>
      <Ficha params={props.params} />
    </Suspense>
  );
}

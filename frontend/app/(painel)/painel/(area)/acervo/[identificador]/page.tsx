import Alert from '@mui/material/Alert';
import Link from '@mui/material/Link';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import { Suspense } from 'react';

import { data, dataHora, numero } from '@/core/lib/formatos';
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
import {
  EstadoErro,
  TituloSecao,
  ValoresRotulados,
  ValorRotulado,
} from '@/core/painel/textos';
import { obterDocumento } from '@/features/acervo/api';
import {
  estadoDe,
  type FichaDoAcervo,
  ROTULO_ACAO,
  ROTULO_ESTADO,
  ROTULO_SITUACAO_NO_INDICE,
  ROTULO_VIGENCIA,
  TOM_ESTADO,
} from '@/features/acervo/tipos';
import { nomesDosServicos } from '@/features/servicos/api';

import { AcoesDocumento } from './_componentes/acoes-documento';
import { AtualizarEnquantoNaFila } from './_componentes/atualizar-enquanto-na-fila';

export const metadata: Metadata = { title: 'Documento do acervo' };

/** O que o curador precisa ler antes de agir; no máximo um aviso por motivo. */
function Avisos({ f }: { f: FichaDoAcervo }) {
  const avisos = [];
  if (f.estado.suspenso)
    avisos.push(
      <Alert key="suspenso" severity="error">
        Suspenso: o agente não usa este documento. O índice continua guardado.
      </Alert>,
    );
  if (f.estado.foraDeVigencia) {
    const { situacao, fim } = f.documento.vigencia ?? {};
    const motivo =
      situacao === 'revogado'
        ? 'o documento está revogado'
        : `a vigência terminou em ${data(fim ?? null)}`;
    avisos.push(
      <Alert key="vigencia" severity="warning">
        {`Fora da busca: ${motivo}. O agente não usa este documento. Para ele voltar, a vigência precisa ser corrigida no manifesto do acervo, com a equipe técnica.`}
      </Alert>,
    );
  }
  if (f.estado.naFila)
    avisos.push(
      <Alert key="fila" severity="info">
        Há um pedido na fila do worker. Esta página se atualiza sozinha quando
        ele terminar.
      </Alert>,
    );
  if (f.pendenteNaCuradoria)
    avisos.push(
      <Alert key="curadoria" severity="warning">
        {`Pendente na curadoria: ${f.pendenteNaCuradoria}. Enquanto isso, o painel não coleta nem indexa este documento.`}
      </Alert>,
    );
  else if (f.estado.situacao === 'pendente' && f.estado.motivo)
    avisos.push(
      <Alert key="pendente" severity="warning">
        {`Fora da busca: ${f.estado.motivo}.`}
      </Alert>,
    );
  return avisos.length > 0 ? (
    <Stack spacing={1.5} sx={{ mb: 3 }}>
      {avisos}
    </Stack>
  ) : null;
}

async function Ficha({
  params,
}: {
  params: PageProps<'/painel/acervo/[identificador]'>['params'];
}) {
  const { identificador } = await params;
  const [r, nomes] = await Promise.all([
    obterDocumento(identificador),
    nomesDosServicos(),
  ]);
  if (!r.ok) {
    if (r.falha.tipo === 'nao_encontrado') notFound();
    return <EstadoErro falha={r.falha} />;
  }
  const f = r.dados;
  const d = f.documento;
  const estado = estadoDe(f.estado);
  const servicos = d.servicosRelacionados.map((c) =>
    nomes[c] ? `${nomes[c]} (${c})` : c,
  );

  return (
    <Stack>
      {f.estado.naFila && <AtualizarEnquantoNaFila />}
      <CabecalhoFicha
        trilha={{ href: '/painel/acervo', rotulo: 'Acervo' }}
        titulo={d.titulo}
        situacao={{
          rotulo: ROTULO_ESTADO[estado],
          tom: TOM_ESTADO[estado],
        }}
        acoes={
          <AcoesDocumento
            identificador={d.identificador}
            formato={d.formato}
            suspenso={f.estado.suspenso}
            naFila={f.estado.naFila}
            bloqueadoNaCuradoria={f.pendenteNaCuradoria !== null}
            recebeArquivo={f.recebeArquivo}
            temArquivo={f.estado.arquivo !== null}
          />
        }
      />
      <GradeFicha>
        <ColunaPrincipal>
          <Cartao>
            <Avisos f={f} />
            <TituloSecao>Ficha do documento</TituloSecao>
            <ValoresRotulados>
              <ValorRotulado rotulo="Identificador" valor={d.identificador} />
              <ValorRotulado rotulo="Órgão" valor={d.orgao} />
              <ValorRotulado rotulo="Tipo" valor={d.tipo} />
              <ValorRotulado rotulo="Formato" valor={d.formato.toUpperCase()} />
              <ValorRotulado
                rotulo="Data de publicação"
                valor={
                  d.dataPublicacao
                    ? data(d.dataPublicacao)
                    : 'Não informada no documento'
                }
              />
              <ValorRotulado
                rotulo="Data de acesso"
                valor={data(d.dataAcesso)}
              />
              <ValorRotulado rotulo="Versão" valor={d.versao} />
              <ValorRotulado rotulo="Vigência" valor={d.vigencia?.texto} />
              {d.vigencia?.situacao && (
                <ValorRotulado
                  rotulo="Situação da vigência"
                  valor={ROTULO_VIGENCIA[d.vigencia.situacao]}
                />
              )}
              {d.vigencia?.fim && (
                <ValorRotulado
                  rotulo="Fim da vigência"
                  valor={data(d.vigencia.fim)}
                />
              )}
            </ValoresRotulados>
            <Stack spacing={2} sx={{ mt: 2 }}>
              <ValorRotulado
                rotulo="Serviços relacionados"
                valor={
                  servicos.length > 0
                    ? servicos.join('\n')
                    : 'Nenhum: documento institucional'
                }
              />
              <ValorRotulado rotulo="Finalidade" valor={d.finalidade} />
              <ValorRotulado
                rotulo="Origem"
                valor={
                  <Link
                    href={d.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    sx={{ overflowWrap: 'anywhere' }}
                  >
                    {d.url}
                  </Link>
                }
              />
            </Stack>
          </Cartao>
        </ColunaPrincipal>

        <ColunaLateral>
          <Cartao>
            <TituloSecao>No índice</TituloSecao>
            <Stack spacing={2}>
              <ValorRotulado
                rotulo="Situação"
                valor={ROTULO_SITUACAO_NO_INDICE[f.estado.situacao]}
              />
              <ValorRotulado
                rotulo="Páginas ou seções"
                valor={numero(f.estado.paginas)}
              />
              <ValorRotulado
                rotulo="Trechos"
                valor={numero(f.estado.trechos)}
              />
              <ValorRotulado rotulo="Arquivo" valor={f.estado.arquivo} />
              <ValorRotulado
                rotulo="Coletado em"
                valor={dataHora(f.estado.coletadoEm)}
              />
              <ValorRotulado
                rotulo="Indexado em"
                valor={dataHora(f.estado.indexadoEm)}
              />
              {f.recorte && (
                <ValorRotulado
                  rotulo="Recorte"
                  valor="Extrato do Diário Oficial: só o ato deste documento entra no índice; os outros atos da página ficam de fora."
                />
              )}
            </Stack>
          </Cartao>
          <Cartao>
            <TituloSecao>Histórico</TituloSecao>
            {f.eventos.length === 0 ? (
              <LinhaVazia>Nenhuma ação feita pelo painel.</LinhaVazia>
            ) : (
              <Stack component="ol" spacing={2} sx={{ m: 0, pl: 2.5 }}>
                {f.eventos.map((e, i) => (
                  <li key={`${e.em}-${i}`}>
                    <Typography sx={{ fontWeight: 600 }}>
                      {ROTULO_ACAO[e.acao]}
                    </Typography>
                    <Typography variant="body2" color="textSecondary">
                      {dataHora(e.em)} · {e.autor ?? 'Sistema'}
                    </Typography>
                    {e.detalhe && (
                      <Typography
                        variant="body2"
                        sx={{ mt: 0.5, overflowWrap: 'anywhere' }}
                      >
                        {e.detalhe}
                      </Typography>
                    )}
                  </li>
                ))}
              </Stack>
            )}
          </Cartao>
        </ColunaLateral>
      </GradeFicha>
    </Stack>
  );
}

export default function PaginaDocumento(
  props: PageProps<'/painel/acervo/[identificador]'>,
) {
  return (
    <Suspense
      fallback={
        <Carregando espaco={0}>
          <CabecalhoFichaCarregando acoes={2} />
          <GradeFicha>
            <ColunaPrincipal>
              <Cartao>
                <SecaoCarregando campos={6} linhas={2} />
              </Cartao>
            </ColunaPrincipal>
            <ColunaLateral>
              <Cartao>
                <SecaoCarregando itens={6} />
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

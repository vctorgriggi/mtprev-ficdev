import Chip from '@mui/material/Chip';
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
import { nomesDosServicos } from '@/features/servicos/api';
import { obterSolicitacao } from '@/features/solicitacoes/api';
import {
  ROTULO_ATOR,
  ROTULO_CANAL,
  ROTULO_SITUACAO,
  TOM_SITUACAO,
} from '@/features/solicitacoes/tipos';

async function Ficha({
  params,
}: {
  params: PageProps<'/painel/solicitacoes/[protocolo]'>['params'];
}) {
  const { protocolo } = await params;
  const [r, nomes] = await Promise.all([
    obterSolicitacao(protocolo),
    nomesDosServicos(),
  ]);
  if (!r.ok) {
    if (r.falha.tipo === 'nao_encontrado') notFound();
    return <EstadoErro mensagem={r.falha.mensagem} />;
  }
  const s = r.dados;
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

import Chip from '@mui/material/Chip';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';

import { dataHora, numero, plural } from '@/core/lib/formatos';
import { Cartao, LinhaVazia } from '@/core/painel/ficha';
import { EstadoErro, TituloSecao } from '@/core/painel/textos';
import { COR_DO_TOM } from '@/core/painel/tom';
import { trilhaDoProtocolo } from '@/features/auditoria/api';
import {
  dolares,
  duracao,
  resumir,
  type ResumoDaTrilha,
} from '@/features/auditoria/resumo';
import {
  type Execucao,
  ROTULO_STATUS,
  rotuloDaEtapa,
  TOM_STATUS,
} from '@/features/auditoria/tipos';
import { ROTULO_ATOR } from '@/features/solicitacoes/tipos';

function frase(r: ResumoDaTrilha): string {
  const partes = [
    `${plural(r.execucoes, 'execução', 'execuções')}, ${plural(r.semSucesso, 'sem sucesso', 'sem sucesso')}`,
  ];
  if (r.tokensEntrada || r.tokensSaida)
    partes.push(
      `${numero(r.tokensEntrada)} tokens de entrada e ${numero(r.tokensSaida)} de saída`,
    );
  if (r.custoUsd != null) partes.push(`custo de ${dolares(r.custoUsd)}`);
  return `${partes.join(' · ')}.`;
}

/** Só o que a execução registrou: a entrega não chama modelo, e traço em tudo seria ruído. */
function detalhes(e: Execucao): [string, string][] {
  const tokens =
    e.tokensEntrada != null || e.tokensSaida != null
      ? `${numero(e.tokensEntrada ?? 0)} de entrada, ${numero(e.tokensSaida ?? 0)} de saída`
      : null;
  const pares: [string, string | null][] = [
    ['Modelo', e.modelo],
    ['Versão do prompt', e.versaoPrompt],
    ['Tokens', tokens],
    ['Custo', e.custoUsd != null ? dolares(Number(e.custoUsd)) : null],
    ['Fontes', e.fontes.length > 0 ? e.fontes.join(', ') : null],
    ['Erro', e.erro],
  ];
  return pares.filter((p): p is [string, string] => p[1] != null);
}

function Hash({ rotulo, valor }: { rotulo: string; valor: string | null }) {
  if (!valor) return null;
  return (
    <Typography
      variant="body2"
      color="textSecondary"
      sx={{ overflowWrap: 'anywhere' }}
    >
      {rotulo}:{' '}
      <Typography
        component="code"
        variant="body2"
        sx={{ fontFamily: 'monospace', fontSize: '0.8125rem' }}
      >
        {valor}
      </Typography>
    </Typography>
  );
}

function ItemDaTrilha({ e }: { e: Execucao }) {
  return (
    <Stack component="li" spacing={1}>
      <Stack
        direction="row"
        spacing={1.5}
        sx={{ alignItems: 'center', flexWrap: 'wrap', rowGap: 0.5 }}
      >
        <Chip
          size="small"
          variant="outlined"
          color={COR_DO_TOM[TOM_STATUS[e.status]]}
          label={ROTULO_STATUS[e.status]}
          sx={{ flexShrink: 0, minWidth: 96 }}
        />
        <Typography sx={{ fontWeight: 600 }}>
          {rotuloDaEtapa(e.etapa)}
          {e.tentativa > 1 && ` (tentativa ${e.tentativa})`}
        </Typography>
      </Stack>
      <Typography variant="body2" color="textSecondary">
        {dataHora(e.inicio)} · {duracao(e.duracaoMs)} · {ROTULO_ATOR[e.ator]}
        {e.responsavel && ` (${e.responsavel})`}
        {e.ferramenta && ` · ${e.ferramenta}`}
      </Typography>
      {detalhes(e).map(([rotulo, valor]) => (
        <Typography
          key={rotulo}
          variant="body2"
          sx={{ overflowWrap: 'anywhere' }}
        >
          <Typography component="span" variant="body2" color="textSecondary">
            {rotulo}:
          </Typography>{' '}
          {valor}
        </Typography>
      ))}
      <Hash rotulo="SHA-256 da entrada" valor={e.hashEntrada} />
      <Hash rotulo="SHA-256 da saída" valor={e.hashSaida} />
    </Stack>
  );
}

/**
 * As execuções do agente e do sistema e as decisões dos servidores sobre o protocolo (RF12), para
 * o controle interno. Entrada e saída aparecem só como hash, nunca o conteúdo.
 */
export async function TrilhaDeAuditoria({ protocolo }: { protocolo: string }) {
  const r = await trilhaDoProtocolo(protocolo);
  return (
    <Cartao>
      <TituloSecao>Trilha de auditoria</TituloSecao>
      {!r.ok ? (
        <EstadoErro falha={r.falha} />
      ) : r.dados.length === 0 ? (
        <LinhaVazia>
          Nenhuma execução registrada para este protocolo.
        </LinhaVazia>
      ) : (
        <Stack spacing={3}>
          <Typography variant="body2" color="textSecondary">
            {frase(resumir(r.dados))}
          </Typography>
          <Stack
            component="ol"
            spacing={3}
            sx={{ m: 0, pl: 0, listStyle: 'none' }}
          >
            {r.dados.map((e) => (
              <ItemDaTrilha key={e.id} e={e} />
            ))}
          </Stack>
        </Stack>
      )}
    </Cartao>
  );
}

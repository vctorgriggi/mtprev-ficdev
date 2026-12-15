'use client';

import ArticleRoundedIcon from '@mui/icons-material/ArticleRounded';
import AttachFileRoundedIcon from '@mui/icons-material/AttachFileRounded';
import CalculateRoundedIcon from '@mui/icons-material/CalculateRounded';
import EditNoteRoundedIcon from '@mui/icons-material/EditNoteRounded';
import ErrorOutlineRoundedIcon from '@mui/icons-material/ErrorOutlineRounded';
import FactCheckRoundedIcon from '@mui/icons-material/FactCheckRounded';
import ReplayRoundedIcon from '@mui/icons-material/ReplayRounded';
import SearchRoundedIcon from '@mui/icons-material/SearchRounded';
import SendRoundedIcon from '@mui/icons-material/SendRounded';
import ShieldRoundedIcon from '@mui/icons-material/ShieldRounded';
import SkipNextRoundedIcon from '@mui/icons-material/SkipNextRounded';
import Avatar from '@mui/material/Avatar';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Chip from '@mui/material/Chip';
import CircularProgress from '@mui/material/CircularProgress';
import Collapse from '@mui/material/Collapse';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useRouter } from 'next/navigation';
import { type ReactNode, useEffect, useState } from 'react';

import { dataHora } from '@/core/lib/formatos';
import { Cartao } from '@/core/painel/ficha';
import {
  type ExecucaoDoAgente,
  INTERVALO_DE_CONSULTA_MS,
  type PassoDoAgente,
  tempoDaRodada,
  tempoNaReproducao,
  type TipoPasso,
} from '@/features/auditoria/agente';
import { duracao } from '@/features/auditoria/resumo';

const ICONE: Record<TipoPasso, ReactNode> = {
  leitura: <AttachFileRoundedIcon fontSize="small" />,
  ficha: <ArticleRoundedIcon fontSize="small" />,
  busca: <SearchRoundedIcon fontSize="small" />,
  calculo: <CalculateRoundedIcon fontSize="small" />,
  redacao: <EditNoteRoundedIcon fontSize="small" />,
  barreira: <ShieldRoundedIcon fontSize="small" />,
  verificacao: <FactCheckRoundedIcon fontSize="small" />,
  encaminhamento: <SendRoundedIcon fontSize="small" />,
  erro: <ErrorOutlineRoundedIcon fontSize="small" />,
};

const COR: Record<TipoPasso, string> = {
  leitura: 'primary.main',
  ficha: 'primary.main',
  busca: 'primary.main',
  calculo: 'primary.main',
  redacao: 'primary.main',
  barreira: 'warning.main',
  verificacao: 'success.main',
  encaminhamento: 'success.main',
  erro: 'error.main',
};

function Marcador({ children, cor }: { children: ReactNode; cor: string }) {
  return (
    <Avatar sx={{ width: 32, height: 32, bgcolor: cor, color: '#fff' }}>
      {children}
    </Avatar>
  );
}

function Linha({
  marcador,
  titulo,
  detalhe,
  fontes = [],
  tempo,
}: {
  marcador: ReactNode;
  titulo: string;
  detalhe?: string | null;
  fontes?: string[];
  tempo?: string;
}) {
  return (
    <Stack direction="row" spacing={1.5} sx={{ py: 1 }}>
      {marcador}
      <Box sx={{ flex: 1, minWidth: 0, pt: 0.5 }}>
        <Typography sx={{ fontWeight: 600 }}>{titulo}</Typography>
        {detalhe && (
          <Typography
            variant="body2"
            color="textSecondary"
            sx={{ overflowWrap: 'anywhere' }}
          >
            {detalhe}
          </Typography>
        )}
        {fontes.length > 0 && (
          <Stack
            direction="row"
            sx={{ flexWrap: 'wrap', gap: 0.5, mt: 0.5 }}
            aria-label="Fontes"
          >
            {fontes.map((f) => (
              <Chip key={f} label={f} size="small" variant="outlined" />
            ))}
          </Stack>
        )}
      </Box>
      {tempo && (
        <Typography
          variant="caption"
          color="textSecondary"
          sx={{ pt: 0.75, whiteSpace: 'nowrap' }}
        >
          {tempo}
        </Typography>
      )}
    </Stack>
  );
}

const Feito = ({ p }: { p: PassoDoAgente }) => (
  <Linha
    marcador={<Marcador cor={COR[p.tipo]}>{ICONE[p.tipo]}</Marcador>}
    titulo={p.titulo}
    detalhe={p.detalhe}
    fontes={p.fontes}
    tempo={duracao(p.duracaoMs)}
  />
);

const EmCurso = ({
  titulo,
  detalhe,
}: {
  titulo: string;
  detalhe?: string | null;
}) => (
  <Linha
    marcador={
      <Box
        sx={{ width: 32, height: 32, display: 'grid', placeItems: 'center' }}
      >
        <CircularProgress size={22} aria-label="Em curso" />
      </Box>
    }
    titulo={titulo}
    detalhe={detalhe}
  />
);

async function consultar(endereco: string): Promise<ExecucaoDoAgente | null> {
  const r = await fetch(endereco, { cache: 'no-store' });
  return r.ok ? ((await r.json()) as ExecucaoDoAgente) : null;
}

/**
 * O agente trabalhando, na ficha do pedido, na do relatório e no diálogo que gera o relatório:
 * enquanto ele roda, os passos aparecem conforme a auditoria os grava; depois, "Reproduzir"
 * refaz a rodada no ritmo real, apertado (`tempoNaReproducao`).
 */
export function AgenteTrabalhando({
  endereco,
  inicial,
  releAoTerminar = false,
  parado = false,
  semCartao = false,
}: {
  /** O route handler do painel que devolve a `ExecucaoDoAgente`; sem ele, só reproduz. */
  endereco?: string;
  inicial: ExecucaoDoAgente;
  /** Terminado o trabalho, a página relê a minuta, a situação e as ações. */
  releAoTerminar?: boolean;
  /**
   * Quem pediu o trabalho já tem a resposta (o diálogo de gerar): a consulta para, depois de
   * uma última leitura para trazer o passo que a falha gravou.
   */
  parado?: boolean;
  semCartao?: boolean;
}) {
  const router = useRouter();
  const [execucao, setExecucao] = useState(inicial);
  // Na reprodução, o passo em curso; fora dela, null e todos aparecem.
  const [passo, setPasso] = useState<number | null>(null);
  const { passos } = execucao;
  const emAndamento = execucao.emAndamento && !parado;

  useEffect(() => {
    if (!emAndamento || !endereco) return;
    const id = setInterval(async () => {
      const nova = await consultar(endereco);
      if (!nova) return;
      setExecucao(nova);
      if (!nova.emAndamento && releAoTerminar) router.refresh();
    }, INTERVALO_DE_CONSULTA_MS);
    return () => clearInterval(id);
  }, [emAndamento, endereco, releAoTerminar, router]);

  useEffect(() => {
    if (!parado || !endereco) return;
    let vale = true;
    void consultar(endereco).then((nova) => {
      if (vale && nova) setExecucao({ ...nova, emAndamento: false });
    });
    return () => {
      vale = false;
    };
  }, [parado, endereco]);

  useEffect(() => {
    if (passo === null) return;
    const t = setTimeout(
      () => setPasso(passo + 1 < passos.length ? passo + 1 : null),
      tempoNaReproducao(passos[passo]?.duracaoMs ?? 0),
    );
    return () => clearTimeout(t);
  }, [passo, passos]);

  const reproduzindo = passo !== null;
  const feitos = reproduzindo ? passos.slice(0, passo) : passos;
  const total = tempoDaRodada(passos);
  const legenda = emAndamento
    ? 'Os passos aparecem conforme o agente os conclui.'
    : [
        execucao.desde && `Rodada de ${dataHora(execucao.desde)}`,
        total != null && `${duracao(total)} do início ao fim`,
      ]
        .filter(Boolean)
        .join(' · ');

  const titulo = emAndamento
    ? 'O agente está trabalhando'
    : 'O que o agente fez';
  const acoes =
    !emAndamento &&
    passos.length > 0 &&
    !semCartao &&
    (reproduzindo ? (
      <Button
        size="small"
        startIcon={<SkipNextRoundedIcon />}
        onClick={() => setPasso(null)}
      >
        Mostrar tudo
      </Button>
    ) : (
      <Button
        size="small"
        variant="outlined"
        startIcon={<ReplayRoundedIcon />}
        onClick={() => setPasso(0)}
      >
        Reproduzir
      </Button>
    ));
  const conteudo = (
    <>
      {legenda && (
        <Typography variant="body2" color="textSecondary" sx={{ mb: 1 }}>
          {legenda}
        </Typography>
      )}
      <Box
        component="ol"
        aria-live="polite"
        sx={{ m: 0, p: 0, listStyle: 'none' }}
      >
        {feitos.map((p, i) => (
          <Collapse in appear component="li" key={`${p.inicio}-${i}`}>
            <Feito p={p} />
          </Collapse>
        ))}
        {reproduzindo && passos[passo] && (
          <Collapse in appear component="li" key="em-curso-reproducao">
            <EmCurso
              titulo={passos[passo].titulo}
              detalhe={passos[passo].detalhe}
            />
          </Collapse>
        )}
        {emAndamento && (
          <Collapse in appear component="li" key="em-curso">
            <EmCurso titulo={execucao.agora ?? 'O agente está trabalhando'} />
          </Collapse>
        )}
      </Box>
    </>
  );

  if (semCartao) return <Box sx={{ mt: 2 }}>{conteudo}</Box>;
  return (
    <Cartao titulo={titulo} acoes={acoes}>
      {conteudo}
    </Cartao>
  );
}

'use client';

import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import ToggleButton from '@mui/material/ToggleButton';
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup';
import Typography from '@mui/material/Typography';
import { useState } from 'react';

import { ESCALA_TITULOS } from '@/core/painel/tema';

import {
  caminhoSvg,
  FLUXOS,
  type IdNo,
  LIGACOES,
  ORDEM_DAS_PECAS,
  PECAS,
  PILHA,
} from './dados';
import {
  Controles,
  COR,
  Corredor,
  desenhar,
  ListaDePassos,
  PassoEmDestaque,
  pulsar,
  useMovimentoReduzido,
  useReproducao,
} from './reproducao';

function Peca({
  id,
  ativa,
  escolhida,
  escolher,
}: {
  id: IdNo;
  ativa: boolean;
  escolhida: boolean;
  escolher: (id: IdNo) => void;
}) {
  const p = PECAS[id];
  const cx = p.x + p.w / 2;
  const ty = p.grupo ? p.y + 20 : p.y + p.h / 2 + (p.sub ? -4 : 5);
  const destaque = ativa || escolhida;
  return (
    <Box
      component="g"
      role="button"
      tabIndex={0}
      aria-label={p.sub ? `${p.titulo}, ${p.sub}` : p.titulo}
      aria-pressed={escolhida}
      onClick={() => escolher(id)}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          escolher(id);
        }
      }}
      sx={{
        cursor: 'pointer',
        outline: 'none',
        '&:focus-visible rect:first-of-type': { strokeWidth: 3.5 },
      }}
    >
      {ativa && !p.grupo && (
        <Box
          component="rect"
          x={p.x}
          y={p.y}
          width={p.w}
          height={p.h}
          rx={10}
          style={{ fill: 'none', stroke: COR.acento, strokeWidth: 3 }}
          sx={{
            transformBox: 'fill-box',
            transformOrigin: 'center',
            animation: `${pulsar} 1.4s ease-out infinite`,
          }}
        />
      )}
      <rect
        x={p.x}
        y={p.y}
        width={p.w}
        height={p.h}
        rx={10}
        style={{
          fill: p.grupo
            ? COR.fundo
            : p.pessoa
              ? 'rgba(56,184,152,.10)'
              : COR.papel,
          stroke: destaque && !p.grupo ? COR.acento : COR.linha,
          strokeWidth: destaque && !p.grupo ? 3 : 1.5,
          strokeDasharray: p.grupo ? '5 4' : undefined,
          transition: 'stroke .3s, stroke-width .3s',
        }}
      />
      <text
        x={p.grupo ? p.x + 14 : cx}
        y={ty}
        textAnchor={p.grupo ? 'start' : 'middle'}
        style={{ fill: COR.texto, fontSize: 14, fontWeight: 700 }}
      >
        {p.titulo}
      </text>
      {p.sub && !p.grupo && (
        <text
          x={cx}
          y={ty + 17}
          textAnchor="middle"
          style={{ fill: COR.suave, fontSize: 12 }}
        >
          {p.sub}
        </text>
      )}
    </Box>
  );
}

export function Tecnologias() {
  const [idFluxo, setIdFluxo] = useState(FLUXOS[0].id);
  const fluxo = FLUXOS.find((f) => f.id === idFluxo) ?? FLUXOS[0];
  const r = useReproducao(fluxo.passos.length, 3200, fluxo.id);
  const reduzido = useMovimentoReduzido();
  const passo = fluxo.passos[r.passo];
  const [escolhida, setEscolhida] = useState<{
    id: IdNo;
    passo: string;
  } | null>(null);
  const chavePasso = `${fluxo.id}-${r.passo}`;
  // A peça clicada vale até o passo mudar; depois, a última peça do passo.
  const idDetalhe =
    escolhida?.passo === chavePasso
      ? escolhida.id
      : passo.pecas[passo.pecas.length - 1];
  const detalhe = idDetalhe ? PECAS[idDetalhe] : undefined;

  return (
    <>
      <ToggleButtonGroup
        exclusive
        size="small"
        value={fluxo.id}
        onChange={(_, novo: string | null) => novo && setIdFluxo(novo)}
        aria-label="Fluxo"
        sx={{ flexWrap: 'wrap', mb: 2 }}
      >
        {FLUXOS.map((f) => (
          <ToggleButton
            key={f.id}
            value={f.id}
            sx={{ px: 2, textTransform: 'none' }}
          >
            {f.titulo}
          </ToggleButton>
        ))}
      </ToggleButtonGroup>
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: {
            xs: 'minmax(0,1fr)',
            xl: 'minmax(0,2fr) minmax(0,1fr)',
          },
          gap: 3,
          alignItems: 'start',
        }}
      >
        <Paper variant="outlined" sx={{ p: 2, minWidth: 0 }}>
          <PassoEmDestaque
            chave={chavePasso}
            numero={r.passo + 1}
            quem={passo.quem}
            texto={passo.texto}
          />
          <Box sx={{ overflowX: 'auto' }}>
            <Box
              component="svg"
              viewBox="0 0 1000 490"
              role="img"
              aria-label="Diagrama: cidadão e servidor passam pelo Caddy até o Next e o Streamlit, que chamam a API; a API e o worker usam Postgres, Redis e o volume de arquivos e chamam a OpenAI; o WhatsApp entra pela Evolution e pelo n8n."
              sx={{
                display: 'block',
                width: '100%',
                minWidth: 720,
                height: 'auto',
                fontFamily: 'inherit',
              }}
            >
              <defs>
                <marker
                  id="pd-seta"
                  viewBox="0 0 10 10"
                  refX="9"
                  refY="5"
                  markerWidth="7"
                  markerHeight="7"
                  orient="auto-start-reverse"
                >
                  <path d="M0,0L10,5L0,10z" style={{ fill: COR.suave }} />
                </marker>
                <marker
                  id="pd-seta-on"
                  viewBox="0 0 10 10"
                  refX="9"
                  refY="5"
                  markerWidth="6"
                  markerHeight="6"
                  orient="auto-start-reverse"
                >
                  <path d="M0,0L10,5L0,10z" style={{ fill: COR.acento }} />
                </marker>
              </defs>
              {ORDEM_DAS_PECAS.map((id) => (
                <Peca
                  key={id}
                  id={id}
                  ativa={passo.pecas.includes(id)}
                  escolhida={
                    idDetalhe === id && escolhida?.passo === chavePasso
                  }
                  escolher={(novo) => {
                    r.pausar();
                    setEscolhida({ id: novo, passo: chavePasso });
                  }}
                />
              ))}
              {LIGACOES.map((l) => {
                const d = caminhoSvg(l.pontos);
                return (
                  <path
                    key={l.id}
                    d={d}
                    markerEnd="url(#pd-seta)"
                    markerStart={l.duasMaos ? 'url(#pd-seta)' : undefined}
                    style={{
                      fill: 'none',
                      stroke: COR.suave,
                      strokeWidth: 1.5,
                      opacity: 0.35,
                    }}
                  />
                );
              })}
              {LIGACOES.filter((l) => passo.ligacoes.includes(l.id)).map(
                (l) => {
                  const d = caminhoSvg(l.pontos);
                  return (
                    <g key={`${chavePasso}-${l.id}`}>
                      <Box
                        component="path"
                        d={d}
                        pathLength={1}
                        markerEnd="url(#pd-seta-on)"
                        markerStart={
                          l.duasMaos ? 'url(#pd-seta-on)' : undefined
                        }
                        style={{
                          fill: 'none',
                          stroke: COR.acento,
                          strokeWidth: 3.2,
                          strokeDasharray: 1,
                        }}
                        sx={{ animation: `${desenhar} .7s ease-out both` }}
                      />
                      <text
                        x={l.rotuloEm[0]}
                        y={l.rotuloEm[1]}
                        textAnchor={l.ancora ?? 'middle'}
                        style={{
                          fill: COR.texto,
                          fontSize: 11.5,
                          fontWeight: 600,
                          paintOrder: 'stroke',
                          stroke: COR.papel,
                          strokeWidth: 4,
                          strokeLinejoin: 'round',
                        }}
                      >
                        {l.rotulo}
                      </text>
                      {!reduzido && <Corredor d={d} repetir duracao={1.4} />}
                    </g>
                  );
                },
              )}
            </Box>
          </Box>
          <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
            No servidor, só o Caddy tem porta aberta. API, worker, banco e Redis
            ficam na rede interna do Docker. Clique numa peça para ver o que ela
            faz.
          </Typography>
        </Paper>
        <Paper variant="outlined" sx={{ p: 2.5, minWidth: 0 }}>
          <Typography component="h2" sx={{ ...ESCALA_TITULOS.secao, mb: 1.5 }}>
            {fluxo.titulo}
          </Typography>
          <ListaDePassos passos={fluxo.passos} atual={r.passo} ir={r.ir} />
          <Controles
            passo={r.passo}
            total={fluxo.passos.length}
            tocando={r.tocando}
            ir={r.ir}
            alternar={r.alternar}
          />
          {detalhe && (
            <Box
              key={idDetalhe}
              sx={{ mt: 2, pt: 2, borderTop: 1, borderColor: 'divider' }}
            >
              <Typography component="h3" sx={{ ...ESCALA_TITULOS.secao }}>
                {detalhe.titulo}
                {detalhe.sub && !detalhe.grupo ? ` · ${detalhe.sub}` : ''}
              </Typography>
              <Typography variant="body2" sx={{ mt: 0.5 }}>
                {detalhe.texto}
              </Typography>
              {detalhe.versao && (
                <Typography
                  variant="caption"
                  color="textSecondary"
                  sx={{ display: 'block', mt: 0.5 }}
                >
                  {detalhe.versao}
                </Typography>
              )}
            </Box>
          )}
        </Paper>
      </Box>
      <Paper variant="outlined" sx={{ p: 2.5, mt: 3 }}>
        <Typography component="h2" sx={{ ...ESCALA_TITULOS.secao, mb: 2 }}>
          A pilha, com as versões do código
        </Typography>
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))',
            gap: 3,
          }}
        >
          {PILHA.map((g) => (
            <Box key={g.grupo}>
              <Typography variant="subtitle2" color="primary" sx={{ mb: 0.5 }}>
                {g.grupo}
              </Typography>
              <Box component="ul" sx={{ m: 0, p: 0, listStyle: 'none' }}>
                {g.itens.map(([nome, nota]) => (
                  <Box
                    component="li"
                    key={nome}
                    sx={{ py: 0.5, borderBottom: 1, borderColor: 'divider' }}
                  >
                    <Typography variant="body2">{nome}</Typography>
                    {nota && (
                      <Typography variant="caption" color="textSecondary">
                        {nota}
                      </Typography>
                    )}
                  </Box>
                ))}
              </Box>
            </Box>
          ))}
        </Box>
      </Paper>
    </>
  );
}

'use client';

import Box from '@mui/material/Box';
import Chip from '@mui/material/Chip';
import Paper from '@mui/material/Paper';
import ToggleButton from '@mui/material/ToggleButton';
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup';
import Typography from '@mui/material/Typography';
import { useState } from 'react';

import { ESCALA_TITULOS } from '@/core/painel/tema';
import {
  ROTULO_ETAPA,
  ROTULO_SITUACAO,
  type Situacao,
  SITUACOES,
} from '@/features/solicitacoes/tipos';

import {
  ALTURA_DA_SITUACAO,
  CAIXA_DA_SITUACAO,
  caminhoSvg,
  CENARIOS,
  ETAPA_DA_SITUACAO,
  REGRAS,
  transicaoDoPasso,
  TRANSICOES,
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

function Estado({
  s,
  atual,
  visto,
}: {
  s: Situacao;
  atual: boolean;
  visto: boolean;
}) {
  const c = CAIXA_DA_SITUACAO[s];
  const cx = c.x + c.w / 2;
  return (
    <g>
      {atual && (
        <Box
          component="rect"
          x={c.x}
          y={c.y}
          width={c.w}
          height={ALTURA_DA_SITUACAO}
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
        x={c.x}
        y={c.y}
        width={c.w}
        height={ALTURA_DA_SITUACAO}
        rx={10}
        style={{
          fill: atual ? 'rgba(56,184,152,.14)' : COR.papel,
          stroke: atual ? COR.acento : visto ? COR.primaria : COR.linha,
          strokeWidth: atual ? 3 : visto ? 2 : 1.5,
          transition: 'fill .4s, stroke .4s',
        }}
      />
      <text
        x={cx}
        y={c.y + 22}
        textAnchor="middle"
        style={{ fill: COR.texto, fontSize: 13.5, fontWeight: 700 }}
      >
        {ROTULO_SITUACAO[s]}
      </text>
      <text
        x={cx}
        y={c.y + 40}
        textAnchor="middle"
        style={{ fill: COR.suave, fontSize: 11.5 }}
      >
        vê: {ROTULO_ETAPA[ETAPA_DA_SITUACAO[s]]}
      </text>
    </g>
  );
}

export function Percurso() {
  const [idCenario, setIdCenario] = useState(CENARIOS[0].id);
  const cenario = CENARIOS.find((c) => c.id === idCenario) ?? CENARIOS[0];
  const r = useReproducao(cenario.passos.length, 2800, cenario.id);
  const reduzido = useMovimentoReduzido();
  const atual = cenario.passos[r.passo];
  const percorridas = new Set(
    cenario.passos
      .slice(0, r.passo + 1)
      .map((_, i) => transicaoDoPasso(cenario, i)),
  );
  const vistos = new Set(
    cenario.passos.slice(0, r.passo + 1).map((p) => p.situacao),
  );
  const agora = transicaoDoPasso(cenario, r.passo);

  return (
    <>
      <ToggleButtonGroup
        exclusive
        size="small"
        value={cenario.id}
        onChange={(_, novo: string | null) => novo && setIdCenario(novo)}
        aria-label="Cenário"
        sx={{ flexWrap: 'wrap', mb: 2 }}
      >
        {CENARIOS.map((c) => (
          <ToggleButton
            key={c.id}
            value={c.id}
            sx={{ px: 2, textTransform: 'none' }}
          >
            {c.titulo}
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
            chave={`${cenario.id}-${r.passo}`}
            numero={r.passo + 1}
            quem={`${ROTULO_SITUACAO[atual.situacao]} · ${atual.quem}`}
            texto={atual.texto}
          />
          <Box sx={{ overflowX: 'auto' }}>
            <Box
              component="svg"
              viewBox="0 0 1000 420"
              role="img"
              aria-label={`Máquina de estados do pedido. Agora: ${ROTULO_SITUACAO[atual.situacao]}.`}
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
                  id="pd-seta-e"
                  viewBox="0 0 10 10"
                  refX="9"
                  refY="5"
                  markerWidth="7"
                  markerHeight="7"
                  orient="auto"
                >
                  <path d="M0,0L10,5L0,10z" style={{ fill: COR.suave }} />
                </marker>
                <marker
                  id="pd-seta-e-on"
                  viewBox="0 0 10 10"
                  refX="9"
                  refY="5"
                  markerWidth="6"
                  markerHeight="6"
                  orient="auto"
                >
                  <path d="M0,0L10,5L0,10z" style={{ fill: COR.acento }} />
                </marker>
              </defs>
              {TRANSICOES.map((t) => {
                const d = caminhoSvg(t.pontos);
                const feita = percorridas.has(t);
                const eAgora = t === agora;
                return (
                  <g key={`${t.de}-${t.para}`}>
                    <path
                      d={d}
                      markerEnd="url(#pd-seta-e)"
                      style={{
                        fill: 'none',
                        stroke: COR.suave,
                        strokeWidth: 1.5,
                        opacity: feita ? 0 : 0.45,
                      }}
                    />
                    {feita && (
                      <Box
                        key={eAgora ? `${cenario.id}-${r.passo}` : 'feita'}
                        component="path"
                        d={d}
                        pathLength={1}
                        markerEnd="url(#pd-seta-e-on)"
                        style={{
                          fill: 'none',
                          stroke: COR.acento,
                          strokeWidth: eAgora ? 3.4 : 2.4,
                          strokeDasharray: 1,
                        }}
                        sx={{
                          animation: eAgora
                            ? `${desenhar} .8s ease-out both`
                            : 'none',
                        }}
                      />
                    )}
                    <text
                      x={t.rotuloEm[0]}
                      y={t.rotuloEm[1]}
                      textAnchor={t.ancora ?? 'middle'}
                      style={{
                        fill: feita ? COR.texto : COR.suave,
                        fontSize: 11.5,
                        fontWeight: feita ? 600 : 400,
                        paintOrder: 'stroke',
                        stroke: COR.papel,
                        strokeWidth: 4,
                        strokeLinejoin: 'round',
                      }}
                    >
                      {t.rotulo}
                    </text>
                    {eAgora && !reduzido && (
                      <Corredor
                        key={`corredor-${cenario.id}-${r.passo}`}
                        d={d}
                        duracao={0.8}
                      />
                    )}
                  </g>
                );
              })}
              {SITUACOES.map((s) => (
                <Estado
                  key={s}
                  s={s}
                  atual={s === atual.situacao}
                  visto={vistos.has(s)}
                />
              ))}
            </Box>
          </Box>
          <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
            A tabela de transições é <code>nucleo/estados.py</code>. Embaixo de
            cada situação, a etapa que o cidadão vê em Acompanhar pedido.
          </Typography>
        </Paper>
        <Paper variant="outlined" sx={{ p: 2.5, minWidth: 0 }}>
          <Typography component="h2" sx={{ ...ESCALA_TITULOS.secao }}>
            {cenario.titulo}
          </Typography>
          <Typography variant="body2" color="textSecondary" sx={{ mb: 1.5 }}>
            {cenario.resumo}
          </Typography>
          <ListaDePassos
            passos={cenario.passos.map((p) => ({
              quem: `${ROTULO_SITUACAO[p.situacao]} · ${p.quem}`,
              texto: p.texto,
            }))}
            atual={r.passo}
            ir={r.ir}
          />
          <Box sx={{ mt: 1.5, display: 'flex', alignItems: 'center', gap: 1 }}>
            <Typography variant="body2" color="textSecondary">
              O cidadão vê:
            </Typography>
            <Chip
              key={atual.situacao}
              size="small"
              label={ROTULO_ETAPA[ETAPA_DA_SITUACAO[atual.situacao]]}
              color={atual.situacao === 'respondida' ? 'success' : 'default'}
            />
          </Box>
          <Controles
            passo={r.passo}
            total={cenario.passos.length}
            tocando={r.tocando}
            ir={r.ir}
            alternar={r.alternar}
          />
        </Paper>
      </Box>
      <Paper variant="outlined" sx={{ p: 2.5, mt: 3 }}>
        <Typography component="h2" sx={{ ...ESCALA_TITULOS.secao, mb: 2 }}>
          Regras que valem em qualquer cenário
        </Typography>
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))',
            gap: 3,
          }}
        >
          {REGRAS.map(([titulo, texto]) => (
            <Box key={titulo}>
              <Typography variant="subtitle2" color="primary">
                {titulo}
              </Typography>
              <Typography variant="body2">{texto}</Typography>
            </Box>
          ))}
        </Box>
      </Paper>
    </>
  );
}

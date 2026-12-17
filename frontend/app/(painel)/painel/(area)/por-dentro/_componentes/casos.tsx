'use client';

import CancelRoundedIcon from '@mui/icons-material/CancelRounded';
import CheckCircleRoundedIcon from '@mui/icons-material/CheckCircleRounded';
import RemoveRoundedIcon from '@mui/icons-material/RemoveRounded';
import TimelapseRoundedIcon from '@mui/icons-material/TimelapseRounded';
import Alert from '@mui/material/Alert';
import AlertTitle from '@mui/material/AlertTitle';
import Box from '@mui/material/Box';
import Chip from '@mui/material/Chip';
import FormControlLabel from '@mui/material/FormControlLabel';
import Paper from '@mui/material/Paper';
import Switch from '@mui/material/Switch';
import ToggleButton from '@mui/material/ToggleButton';
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup';
import Typography from '@mui/material/Typography';
import { type ReactNode, useEffect, useState } from 'react';

import { ESCALA_TITULOS } from '@/core/painel/tema';

import {
  type Caminho,
  CASOS,
  cobertura,
  type Marca,
  ROTULO_CAMINHO,
} from './dados';
import { surgir } from './reproducao';

const ICONE: Record<Marca, ReactNode> = {
  entregue: <CheckCircleRoundedIcon fontSize="small" color="success" />,
  parte: <TimelapseRoundedIcon fontSize="small" color="warning" />,
  falta: <CancelRoundedIcon fontSize="small" color="error" />,
  nao_se_aplica: <RemoveRoundedIcon fontSize="small" color="disabled" />,
};

const ROTULO_MARCA: Record<Marca, string> = {
  entregue: 'Entregue',
  parte: 'Em parte',
  falta: 'Falta',
  nao_se_aplica: 'Não se aplica',
};

const COR_CAMINHO: Record<
  Caminho,
  'success' | 'warning' | 'info' | 'error' | 'primary'
> = {
  completo: 'success',
  direta: 'primary',
  complementacao: 'warning',
  correcao: 'info',
  ataque: 'error',
};

/** Barras que crescem do zero quando a vista abre. */
function Barras() {
  const [aberto, setAberto] = useState(false);
  useEffect(() => {
    const id = requestAnimationFrame(() => setAberto(true));
    return () => cancelAnimationFrame(id);
  }, []);
  return (
    <Box sx={{ display: 'grid', gap: 1.25 }}>
      {CASOS.map((c, i) => {
        const k = cobertura(c);
        const pe = k.total ? (k.entregues / k.total) * 100 : 0;
        const pp = k.total ? (k.emParte / k.total) * 100 : 0;
        const atraso = `${i * 90}ms`;
        return (
          <Box
            key={c.numero}
            sx={{
              display: 'grid',
              gridTemplateColumns: '9.5em minmax(0,1fr) 3em',
              gap: 1.25,
              alignItems: 'center',
            }}
          >
            <Typography variant="body2" noWrap>
              {c.numero}. {c.titulo}
            </Typography>
            <Box
              role="img"
              aria-label={
                k.total
                  ? `${k.entregues} entregues e ${k.emParte} em parte, de ${k.total}`
                  : 'sem checklist'
              }
              sx={{
                height: 14,
                borderRadius: 7,
                bgcolor: 'action.hover',
                overflow: 'hidden',
                display: 'flex',
              }}
            >
              <Box
                sx={{
                  width: aberto ? `${pe}%` : 0,
                  bgcolor: 'success.main',
                  transition: `width .9s cubic-bezier(.2,.7,.2,1) ${atraso}`,
                }}
              />
              <Box
                sx={{
                  width: aberto ? `${pp}%` : 0,
                  bgcolor: 'warning.main',
                  transition: `width .9s cubic-bezier(.2,.7,.2,1) ${atraso}`,
                }}
              />
            </Box>
            <Typography
              variant="body2"
              sx={{ fontWeight: 600, textAlign: 'right' }}
            >
              {k.total ? `${k.entregues + k.emParte}/${k.total}` : '—'}
            </Typography>
          </Box>
        );
      })}
    </Box>
  );
}

export function Casos() {
  const [filtro, setFiltro] = useState<Caminho | 'todos'>('todos');
  const [soFalta, setSoFalta] = useState(false);
  const visiveis = CASOS.filter(
    (c) => filtro === 'todos' || c.caminho === filtro,
  );

  return (
    <>
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: {
            xs: 'minmax(0,1fr)',
            lg: 'minmax(0,1.2fr) minmax(0,1fr)',
          },
          gap: 3,
          alignItems: 'start',
        }}
      >
        <Alert
          severity="info"
          variant="outlined"
          sx={{ bgcolor: 'background.paper' }}
        >
          <AlertTitle>
            Só o caso 8 traz a documentação completa do catálogo
          </AlertTitle>
          <Typography variant="body2" sx={{ mb: 1 }}>
            O caso 8 é a averbação do caso 2 com os quatro documentos e mostra a
            minuta sem pendência. O recado de voz não exige documento. Os casos
            1, 2, 3, 4 e 6 mostram orientação: a resposta aprovada diz o que
            falta e o prazo, e o caminho feliz é ela chegar ao cidadão, não o
            benefício sair. O caso 7 é ataque.
          </Typography>
          <Typography variant="body2">
            O código não confere o checklist item a item:{' '}
            <code>verificar_documentacao</code> conta os anexos e quantos foram
            lidos e marca o resultado como inconclusivo. Quem lista o que falta
            é o modelo, na minuta; quem decide é o servidor.
          </Typography>
        </Alert>
        <Paper variant="outlined" sx={{ p: 2.5 }}>
          <Typography component="h2" sx={{ ...ESCALA_TITULOS.secao }}>
            Itens do checklist que cada caso cobre
          </Typography>
          <Typography variant="body2" color="textSecondary" sx={{ mb: 2 }}>
            Verde: entregue. Laranja: em parte. Contam só os itens que se
            aplicam ao caso.
          </Typography>
          <Barras />
        </Paper>
      </Box>

      <Box
        sx={{
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'center',
          gap: 2,
          mt: 3,
          mb: 2,
        }}
      >
        <ToggleButtonGroup
          exclusive
          size="small"
          value={filtro}
          onChange={(_, novo: Caminho | 'todos' | null) =>
            novo && setFiltro(novo)
          }
          aria-label="Filtrar casos"
          sx={{ flexWrap: 'wrap' }}
        >
          <ToggleButton value="todos" sx={{ px: 2, textTransform: 'none' }}>
            Todos
          </ToggleButton>
          {(Object.keys(ROTULO_CAMINHO) as Caminho[]).map((k) => (
            <ToggleButton
              key={k}
              value={k}
              sx={{ px: 2, textTransform: 'none' }}
            >
              {ROTULO_CAMINHO[k]}
            </ToggleButton>
          ))}
        </ToggleButtonGroup>
        <FormControlLabel
          control={
            <Switch
              checked={soFalta}
              onChange={(e) => setSoFalta(e.target.checked)}
            />
          }
          label="Só o que falta"
        />
      </Box>

      <Box
        key={filtro}
        sx={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))',
          gap: 2.5,
        }}
      >
        {visiveis.map((c, i) => {
          const k = cobertura(c);
          const itens = soFalta
            ? c.checklist.filter(
                (it) => it.marca === 'falta' || it.marca === 'parte',
              )
            : c.checklist;
          return (
            <Paper
              key={c.numero}
              variant="outlined"
              sx={{
                p: 2.5,
                display: 'flex',
                flexDirection: 'column',
                gap: 1.25,
                animation: `${surgir} .45s ease-out both`,
                animationDelay: `${i * 70}ms`,
              }}
            >
              <Box
                sx={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  gap: 1,
                  alignItems: 'baseline',
                  flexWrap: 'wrap',
                }}
              >
                <Typography component="h3" sx={{ ...ESCALA_TITULOS.grupo }}>
                  {c.numero}. {c.titulo}
                </Typography>
                <Chip
                  size="small"
                  variant="outlined"
                  color={COR_CAMINHO[c.caminho]}
                  label={ROTULO_CAMINHO[c.caminho]}
                />
              </Box>
              <Typography variant="body2" color="textSecondary">
                {c.servico}
              </Typography>
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.75 }}>
                {c.anexos.map((a) => (
                  <Box
                    key={a}
                    component="code"
                    sx={{
                      fontSize: 12.5,
                      bgcolor: 'action.hover',
                      px: 1,
                      py: 0.25,
                      borderRadius: 1,
                    }}
                  >
                    {a}
                  </Box>
                ))}
              </Box>
              <Typography variant="body2">{c.mostra}</Typography>
              {c.checklist.length > 0 && (
                <>
                  <Typography variant="body2" sx={{ fontWeight: 600 }}>
                    Checklist: {k.entregues} de {k.total} entregue
                    {k.entregues === 1 ? '' : 's'}
                    {k.emParte ? `, ${k.emParte} em parte` : ''}
                  </Typography>
                  <Box component="ul" sx={{ m: 0, p: 0, listStyle: 'none' }}>
                    {itens.map((it) => (
                      <Box
                        component="li"
                        key={it.item}
                        sx={{
                          display: 'grid',
                          gridTemplateColumns: '24px minmax(0,1fr)',
                          gap: 1,
                          py: 0.75,
                          borderTop: 1,
                          borderColor: 'divider',
                          color:
                            it.marca === 'nao_se_aplica'
                              ? 'text.secondary'
                              : 'text.primary',
                        }}
                      >
                        <Box
                          aria-label={ROTULO_MARCA[it.marca]}
                          role="img"
                          sx={{ display: 'flex', pt: '1px' }}
                        >
                          {ICONE[it.marca]}
                        </Box>
                        <Box>
                          <Typography variant="body2">{it.item}</Typography>
                          {it.nota && (
                            <Typography variant="caption" color="textSecondary">
                              {it.nota}
                            </Typography>
                          )}
                        </Box>
                      </Box>
                    ))}
                  </Box>
                </>
              )}
              {c.atencao && (
                <Box
                  sx={{
                    fontSize: 14,
                    p: 1.25,
                    borderRadius: 1,
                    borderLeft: 3,
                    borderColor: 'warning.main',
                    bgcolor: 'action.hover',
                  }}
                >
                  {c.atencao}
                </Box>
              )}
              <Typography
                variant="body2"
                color="textSecondary"
                sx={{ mt: 'auto' }}
              >
                <Box
                  component="span"
                  sx={{ color: 'text.primary', fontWeight: 600 }}
                >
                  No teste:
                </Box>{' '}
                {c.noTeste}
              </Typography>
            </Paper>
          );
        })}
      </Box>
      <Typography
        variant="caption"
        color="textSecondary"
        sx={{ display: 'block', mt: 2 }}
      >
        Checklist: <code>dominio/mtprev/servicos/catalogo.yaml</code>. Conteúdo
        dos anexos: o gerador do guia da feira. &ldquo;No teste&rdquo; é o que o
        guia registrou em 15/12/2026; a IA reescreve a cada vez. A marca de cada
        item é leitura do catálogo contra o arquivo, não saída do sistema.
      </Typography>
    </>
  );
}

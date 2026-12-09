'use client';

import FilterListRoundedIcon from '@mui/icons-material/FilterListRounded';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Card from '@mui/material/Card';
import CardActions from '@mui/material/CardActions';
import CardContent from '@mui/material/CardContent';
import FormControl from '@mui/material/FormControl';
import FormLabel from '@mui/material/FormLabel';
import Skeleton from '@mui/material/Skeleton';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import {
  Children,
  type FormEvent,
  isValidElement,
  type KeyboardEvent,
  type ReactNode,
  useCallback,
  useId,
  useState,
} from 'react';

import {
  colunasDosFiltros,
  estadoDaBarra,
  type ValoresFiltro,
} from './filtros';
import { VISUALMENTE_OCULTO } from './tema';

/** A barra é ferramenta, não formulário: campo pequeno e texto em body2. */
const COMPACTO = { '& .MuiInputBase-root': { fontSize: '0.875rem' } } as const;

/** A altura do campo `small`: os botões acompanham, para tudo alinhar na mesma linha. */
const ALTURA_CONTROLE = 40;

/**
 * Os filtros de uma lista cujo filtro aplicado mora na URL. Mudar um campo só marca o
 * RASCUNHO; a lista muda com "Aplicar filtros" (ou Enter na busca), que leva o rascunho à
 * URL. "Limpar filtros" zera os dois num clique.
 */
export function useFiltros<T extends ValoresFiltro<T>>(
  aplicados: T,
  padrao: T,
  aplicar: (valores: T) => void,
) {
  const [rascunho, setRascunho] = useState<T>(aplicados);
  // O aplicado mudou por fora (voltar do navegador, troca de aba): os campos o acompanham.
  // Ajuste durante o render, o padrão do React para estado derivado de prop.
  const chave = JSON.stringify(aplicados);
  const [chaveVista, setChaveVista] = useState(chave);
  if (chave !== chaveVista) {
    setChaveVista(chave);
    setRascunho(aplicados);
  }
  const definir = useCallback(
    <K extends keyof T>(campo: K) =>
      (valor: T[K]) =>
        setRascunho((v) => (v[campo] === valor ? v : { ...v, [campo]: valor })),
    [],
  );
  const barra = estadoDaBarra(rascunho, aplicados, padrao);
  return {
    rascunho,
    definir,
    barra: {
      ...barra,
      aoAplicar: () => {
        if (barra.pendente) aplicar(rascunho);
      },
      aoLimpar: () => {
        setRascunho(padrao);
        aplicar(padrao);
      },
    },
  };
}

/**
 * A barra de filtros de toda lista do painel, num card. Os campos numa grade de 12 colunas em
 * que toda linha fecha cheia; no rodapé, "Limpar filtros" e "Aplicar filtros" no canto
 * direito. "Limpar" fica sempre ali, desativado quando não há o que limpar: botão que aparece
 * do nada desloca os outros. Marcado e não aplicado, um aviso ao lado dos botões. No celular,
 * a busca fica à vista e o resto recolhe atrás de "Filtros", com o número dos aplicados.
 */
export function CartaoFiltros({
  busca,
  ativos,
  algumAtivo,
  pendente,
  aoAplicar,
  aoLimpar,
  children,
}: {
  busca: ReactNode;
  ativos: number;
  algumAtivo: boolean;
  pendente: boolean;
  aoAplicar: () => void;
  aoLimpar: () => void;
  children?: ReactNode;
}) {
  const [aberto, setAberto] = useState(false);
  const idFiltros = useId();
  const idAviso = useId();
  const idRodape = useId();
  const filtros = Children.toArray(children);
  const temFiltros = filtros.length > 0;
  const visivelNoCelular = aberto || !temFiltros;
  const colunas = colunasDosFiltros(filtros.length);

  const enviar = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    aoAplicar();
  };
  // Enter num campo de texto envia mesmo com o botão recolhido no celular; o select segue
  // abrindo o menu.
  const enterEnvia = (e: KeyboardEvent<HTMLFormElement>) => {
    if (
      e.key === 'Enter' &&
      !e.nativeEvent.isComposing &&
      e.target instanceof HTMLInputElement &&
      (e.target.type === 'search' || e.target.type === 'text')
    ) {
      e.preventDefault();
      e.currentTarget.requestSubmit();
    }
  };

  return (
    <Card variant="outlined">
      <Box
        component="form"
        role="search"
        aria-label="Filtros"
        noValidate
        onSubmit={enviar}
        onKeyDown={enterEnvia}
      >
        <CardContent
          sx={{
            p: { xs: 2, sm: 3 },
            '&:last-child': { pb: { xs: 2, sm: 3 } },
            display: 'grid',
            gridTemplateColumns: 'repeat(12, minmax(0, 1fr))',
            alignItems: 'start',
            columnGap: 2,
            rowGap: 2.5,
          }}
        >
          <Box
            sx={{
              gridColumn: { xs: '1 / -1', lg: `span ${colunas.busca}` },
              display: 'flex',
              alignItems: 'flex-end',
              gap: 1,
              minWidth: 0,
            }}
          >
            <Box sx={{ flex: 1, minWidth: 0 }}>{busca}</Box>
            {temFiltros && (
              <Button
                variant="outlined"
                onClick={() => setAberto((a) => !a)}
                aria-expanded={aberto}
                aria-controls={`${idFiltros} ${idRodape}`}
                startIcon={<FilterListRoundedIcon />}
                sx={{
                  display: { xs: 'inline-flex', sm: 'none' },
                  flexShrink: 0,
                  height: ALTURA_CONTROLE,
                }}
              >
                Filtros
                {ativos > 0 && (
                  <>
                    <Box
                      component="span"
                      aria-hidden
                      sx={{
                        ml: 1,
                        minWidth: 20,
                        height: 20,
                        px: 0.75,
                        borderRadius: 10,
                        bgcolor: 'primary.main',
                        color: 'primary.contrastText',
                        fontSize: '0.75rem',
                        fontWeight: 600,
                        lineHeight: '20px',
                        textAlign: 'center',
                      }}
                    >
                      {ativos}
                    </Box>
                    <Box component="span" sx={VISUALMENTE_OCULTO}>
                      {` (${ativos} ${ativos === 1 ? 'ativo' : 'ativos'})`}
                    </Box>
                  </>
                )}
              </Button>
            )}
          </Box>
          <Box
            id={idFiltros}
            sx={{
              // `contents`: cada filtro entra direto numa célula da grade.
              display: {
                xs: visivelNoCelular ? 'contents' : 'none',
                sm: 'contents',
              },
            }}
          >
            {filtros.map((filtro, i) => (
              <Box
                key={isValidElement(filtro) ? filtro.key : i}
                sx={{
                  minWidth: 0,
                  gridColumn: {
                    xs: '1 / -1',
                    sm: `span ${colunas.tablet.filtros[i]}`,
                    lg: `span ${colunas.filtros[i]}`,
                  },
                }}
              >
                {filtro}
              </Box>
            ))}
          </Box>
        </CardContent>
        <CardActions
          id={idRodape}
          disableSpacing
          sx={{
            px: { xs: 2, sm: 3 },
            pt: { xs: 0.5, sm: 1 },
            pb: { xs: 2, sm: 3 },
            display: { xs: visivelNoCelular ? 'flex' : 'none', sm: 'flex' },
            flexDirection: { xs: 'column-reverse', sm: 'row' },
            alignItems: { xs: 'stretch', sm: 'center' },
            justifyContent: 'flex-end',
            gap: 1,
          }}
        >
          {/* Sempre no DOM: a região viva só anuncia o que muda dentro dela. */}
          <Typography
            id={idAviso}
            role="status"
            variant="caption"
            sx={{
              color: 'text.secondary',
              textAlign: { xs: 'center', sm: 'right' },
              mr: { sm: 1 },
            }}
          >
            {pendente ? 'Filtros não aplicados' : ''}
          </Typography>
          <Button
            variant="outlined"
            onClick={aoLimpar}
            disabled={!algumAtivo}
            sx={{ height: ALTURA_CONTROLE }}
          >
            Limpar filtros
          </Button>
          <Button
            type="submit"
            variant="contained"
            aria-describedby={pendente ? idAviso : undefined}
            sx={{ height: ALTURA_CONTROLE }}
          >
            Aplicar filtros
          </Button>
        </CardActions>
      </Box>
    </Card>
  );
}

/** Filtro de texto: cada tecla só marca; aplica com o botão ou Enter. */
export function FiltroTexto({
  id,
  rotulo,
  valor,
  aoMudar,
  exemplo,
  maximo,
}: {
  id: string;
  rotulo: string;
  valor: string;
  aoMudar: (valor: string) => void;
  /** Placeholder, terminado em "…". */
  exemplo?: string;
  maximo?: number;
}) {
  return (
    <FormControl fullWidth sx={{ minWidth: 0 }}>
      <FormLabel htmlFor={id}>{rotulo}</FormLabel>
      <TextField
        id={id}
        size="small"
        fullWidth
        sx={COMPACTO}
        value={valor}
        placeholder={exemplo}
        onChange={(e) => aoMudar(e.target.value)}
        slotProps={{
          htmlInput: {
            type: 'search',
            autoComplete: 'off',
            enterKeyHint: 'search',
            maxLength: maximo,
          },
        }}
      />
    </FormControl>
  );
}

/** Filtro de escolha: escolher só marca; aplica com o botão. A opção '' ("Todas…") vem primeiro. */
export function FiltroSelect({
  id,
  rotulo,
  valor,
  aoMudar,
  children,
}: {
  id: string;
  rotulo: string;
  valor: string;
  aoMudar: (valor: string) => void;
  children: ReactNode;
}) {
  return (
    <FormControl fullWidth sx={{ minWidth: 0 }}>
      <FormLabel id={`${id}-rotulo`} htmlFor={id}>
        {rotulo}
      </FormLabel>
      <TextField
        id={id}
        select
        size="small"
        fullWidth
        sx={COMPACTO}
        value={valor}
        onChange={(e) => aoMudar(e.target.value)}
        // Sem `displayEmpty` a opção '' fica em branco; sem `labelId` o combobox fica sem nome
        // acessível, porque o `htmlFor` aponta o input oculto.
        slotProps={{ select: { displayEmpty: true, labelId: `${id}-rotulo` } }}
      >
        {children}
      </TextField>
    </FormControl>
  );
}

/** A caixa do campo `small` com o texto em body2 (`COMPACTO`), menor que a dos botões. */
const ALTURA_CAMPO = 37;

/** Um campo da barra: o rótulo e a caixa, nas medidas do campo pronto. */
function CampoCarregando() {
  return (
    <Box>
      <Skeleton variant="text" width={110} sx={{ typography: 'body2' }} />
      <Skeleton variant="rounded" height={ALTURA_CAMPO} sx={{ mt: 0.5 }} />
    </Box>
  );
}

/**
 * A barra de filtros enquanto a lista carrega, na mesma grade e com os mesmos botões: a página
 * não pula quando o dado chega. No celular, como na pronta, só a busca e o botão "Filtros".
 */
export function EsqueletoFiltros({ filtros }: { filtros: number }) {
  const colunas = colunasDosFiltros(filtros);
  return (
    <Card variant="outlined" aria-hidden>
      <CardContent
        sx={{
          p: { xs: 2, sm: 3 },
          '&:last-child': { pb: { xs: 2, sm: 3 } },
          display: 'grid',
          gridTemplateColumns: 'repeat(12, minmax(0, 1fr))',
          alignItems: 'start',
          columnGap: 2,
          rowGap: 2.5,
        }}
      >
        <Box
          sx={{
            gridColumn: { xs: '1 / -1', lg: `span ${colunas.busca}` },
            display: 'flex',
            alignItems: 'flex-end',
            gap: 1,
          }}
        >
          <Box sx={{ flex: 1 }}>
            <CampoCarregando />
          </Box>
          {filtros > 0 && (
            <Skeleton
              variant="rounded"
              width={104}
              height={ALTURA_CONTROLE}
              sx={{ display: { xs: 'block', sm: 'none' }, flexShrink: 0 }}
            />
          )}
        </Box>
        {Array.from({ length: filtros }, (_, i) => (
          <Box
            key={i}
            sx={{
              display: { xs: 'none', sm: 'block' },
              gridColumn: {
                sm: `span ${colunas.tablet.filtros[i]}`,
                lg: `span ${colunas.filtros[i]}`,
              },
            }}
          >
            <CampoCarregando />
          </Box>
        ))}
      </CardContent>
      <CardActions
        disableSpacing
        sx={{
          px: 3,
          pt: 1,
          pb: 3,
          display: { xs: filtros > 0 ? 'none' : 'flex', sm: 'flex' },
          justifyContent: 'flex-end',
          gap: 1,
        }}
      >
        <Skeleton variant="rounded" width={118} height={ALTURA_CONTROLE} />
        <Skeleton variant="rounded" width={118} height={ALTURA_CONTROLE} />
      </CardActions>
    </Card>
  );
}

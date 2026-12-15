'use client';

import Box from '@mui/material/Box';
import FormControl from '@mui/material/FormControl';
import FormControlLabel from '@mui/material/FormControlLabel';
import FormHelperText from '@mui/material/FormHelperText';
import FormLabel from '@mui/material/FormLabel';
import Radio from '@mui/material/Radio';
import RadioGroup from '@mui/material/RadioGroup';
import Typography from '@mui/material/Typography';
import { useId } from 'react';

import {
  DESCRICAO_PERFIL,
  type Perfil,
  PERFIS_DE_CONTA,
  ROTULO_PERFIL,
} from '@/features/autenticacao/tipos';

/** A escolha do perfil, com o que cada um faz embaixo do nome: é ali que a decisão acontece. */
export function OpcoesPerfil({
  valor,
  aoMudar,
  atual,
  erro,
  nome,
}: {
  valor: Perfil | '';
  aoMudar?: (perfil: Perfil) => void;
  /** O perfil que a conta já tem, marcado "(atual)". */
  atual?: Perfil;
  erro?: string;
  /** Com `nome`, o grupo vai no formulário (sem estado controlado). */
  nome?: string;
}) {
  const idRotulo = useId();
  return (
    <FormControl required error={Boolean(erro)}>
      <FormLabel id={idRotulo}>Perfil</FormLabel>
      <RadioGroup
        aria-labelledby={idRotulo}
        name={nome}
        {...(aoMudar
          ? { value: valor, onChange: (_e, v) => aoMudar(v as Perfil) }
          : { defaultValue: valor })}
      >
        {PERFIS_DE_CONTA.map((p) => (
          <FormControlLabel
            key={p}
            value={p}
            control={<Radio />}
            sx={{ alignItems: 'flex-start', mx: 0, mt: 0.5 }}
            label={
              <Box sx={{ pt: 1 }}>
                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                  {ROTULO_PERFIL[p]}
                  {p === atual && (
                    <Typography
                      component="span"
                      variant="body2"
                      color="textSecondary"
                    >
                      {' '}
                      (atual)
                    </Typography>
                  )}
                </Typography>
                <Typography variant="body2" color="textSecondary">
                  {DESCRICAO_PERFIL[p]}
                </Typography>
              </Box>
            }
          />
        ))}
      </RadioGroup>
      {erro && <FormHelperText>{erro}</FormHelperText>}
    </FormControl>
  );
}

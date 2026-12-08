'use client';

import DarkModeIcon from '@mui/icons-material/DarkModeRounded';
import LightModeIcon from '@mui/icons-material/LightModeRounded';
import Box from '@mui/material/Box';
import IconButton from '@mui/material/IconButton';
import Menu from '@mui/material/Menu';
import MenuItem from '@mui/material/MenuItem';
import { useColorScheme } from '@mui/material/styles';
import { useState } from 'react';

/** O ícone é o modo EM USO (no "Sistema", o do sistema); as opções vêm só em texto. */
export function SeletorTema() {
  const { mode, systemMode, setMode } = useColorScheme();
  const [ancora, setAncora] = useState<HTMLElement | null>(null);
  const fechar = () => setAncora(null);
  const escolher = (alvo: 'system' | 'light' | 'dark') => () => {
    setMode(alvo);
    fechar();
  };

  // Antes da hidratação o modo é undefined: reserva o lugar do botão, sem piscar.
  if (!mode)
    return <Box aria-hidden sx={{ width: '2.25rem', height: '2.25rem' }} />;
  const emUso = systemMode ?? mode;

  return (
    <>
      <IconButton
        color="inherit"
        size="small"
        aria-label="Escolher tema"
        aria-controls={ancora ? 'menu-tema' : undefined}
        aria-haspopup="true"
        aria-expanded={ancora ? 'true' : undefined}
        onClick={(e) => setAncora(e.currentTarget)}
      >
        {emUso === 'dark' ? <DarkModeIcon /> : <LightModeIcon />}
      </IconButton>
      <Menu
        id="menu-tema"
        anchorEl={ancora}
        open={Boolean(ancora)}
        onClose={fechar}
        transformOrigin={{ horizontal: 'right', vertical: 'top' }}
        anchorOrigin={{ horizontal: 'right', vertical: 'bottom' }}
      >
        <MenuItem selected={mode === 'system'} onClick={escolher('system')}>
          Sistema
        </MenuItem>
        <MenuItem selected={mode === 'light'} onClick={escolher('light')}>
          Claro
        </MenuItem>
        <MenuItem selected={mode === 'dark'} onClick={escolher('dark')}>
          Escuro
        </MenuItem>
      </Menu>
    </>
  );
}

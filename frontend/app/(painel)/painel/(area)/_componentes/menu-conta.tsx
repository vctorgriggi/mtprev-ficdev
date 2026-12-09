'use client';

import AccountCircleRoundedIcon from '@mui/icons-material/AccountCircleRounded';
import LogoutRoundedIcon from '@mui/icons-material/LogoutRounded';
import Avatar from '@mui/material/Avatar';
import Box from '@mui/material/Box';
import Divider from '@mui/material/Divider';
import IconButton from '@mui/material/IconButton';
import ListItemIcon from '@mui/material/ListItemIcon';
import Menu from '@mui/material/Menu';
import MenuItem from '@mui/material/MenuItem';
import Typography from '@mui/material/Typography';
import Link from 'next/link';
import { useId, useState, useTransition } from 'react';

import { sairDoPainel } from '@/features/autenticacao/acoes';

export function MenuConta({ nome, perfil }: { nome: string; perfil: string }) {
  const [ancora, setAncora] = useState<HTMLElement | null>(null);
  const idMenu = useId();
  const aberto = ancora !== null;
  const [saindo, iniciar] = useTransition();

  return (
    <>
      <IconButton
        aria-label={`Conta de ${nome}`}
        aria-controls={aberto ? idMenu : undefined}
        aria-haspopup="true"
        aria-expanded={aberto}
        onClick={(e) => setAncora(e.currentTarget)}
        size="small"
      >
        {/* Sobre a barra petróleo, a inicial ganha fundo branco (contraste). */}
        <Avatar
          sx={{
            width: 32,
            height: 32,
            fontSize: 15,
            fontWeight: 600,
            bgcolor: '#fff',
            color: 'marca.main',
          }}
        >
          {nome.trim().charAt(0).toUpperCase()}
        </Avatar>
      </IconButton>
      <Menu
        id={idMenu}
        anchorEl={ancora}
        open={aberto}
        onClose={() => setAncora(null)}
        anchorOrigin={{ horizontal: 'right', vertical: 'bottom' }}
        transformOrigin={{ horizontal: 'right', vertical: 'top' }}
      >
        <Box sx={{ px: 2, py: 1, maxWidth: 280 }}>
          <Typography sx={{ fontWeight: 600 }} noWrap>
            {nome}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            {perfil}
          </Typography>
        </Box>
        <Divider sx={{ my: 0.5 }} />
        <MenuItem
          component={Link}
          href="/painel/conta"
          onClick={() => setAncora(null)}
        >
          <ListItemIcon>
            <AccountCircleRoundedIcon fontSize="small" />
          </ListItemIcon>
          Minha conta
        </MenuItem>
        <Divider sx={{ my: 0.5 }} />
        <MenuItem
          disabled={saindo}
          onClick={() => iniciar(() => sairDoPainel())}
        >
          <ListItemIcon>
            <LogoutRoundedIcon fontSize="small" />
          </ListItemIcon>
          {saindo ? 'Saindo…' : 'Sair'}
        </MenuItem>
      </Menu>
    </>
  );
}

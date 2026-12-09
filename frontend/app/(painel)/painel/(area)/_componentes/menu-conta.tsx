'use client';

import AccountCircleRoundedIcon from '@mui/icons-material/AccountCircleRounded';
import LogoutRoundedIcon from '@mui/icons-material/LogoutRounded';
import SwapHorizRoundedIcon from '@mui/icons-material/SwapHorizRounded';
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

import { sairDoPainel, verComoPerfil } from '@/features/autenticacao/acoes';
import { type Perfil, ROTULO_PERFIL } from '@/features/autenticacao/tipos';

export function MenuConta({
  nome,
  perfil,
  trocaPara,
}: {
  nome: string;
  perfil: string;
  /** Conta de demonstração: os outros perfis, um clique cada; nas demais, vazio. */
  trocaPara: readonly Perfil[];
}) {
  const [ancora, setAncora] = useState<HTMLElement | null>(null);
  const idMenu = useId();
  const aberto = ancora !== null;
  const [saindo, iniciar] = useTransition();
  const [trocando, iniciarTroca] = useTransition();
  const [erroTroca, setErroTroca] = useState<string>();

  const trocar = (destino: Perfil) =>
    iniciarTroca(async () => {
      setErroTroca(undefined);
      const r = await verComoPerfil(destino);
      if (r.erro) setErroTroca(r.erro);
    });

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
        {trocaPara.length > 0 && <Divider sx={{ my: 0.5 }} />}
        {trocaPara.length > 0 && (
          <Typography
            variant="overline"
            color="text.secondary"
            sx={{ display: 'block', px: 2, lineHeight: 2 }}
          >
            Trocar de perfil (demonstração)
          </Typography>
        )}
        {trocaPara.map((destino) => (
          <MenuItem
            key={destino}
            disabled={trocando}
            onClick={() => trocar(destino)}
          >
            <ListItemIcon>
              <SwapHorizRoundedIcon fontSize="small" />
            </ListItemIcon>
            {ROTULO_PERFIL[destino]}
          </MenuItem>
        ))}
        {erroTroca && (
          <Typography
            role="alert"
            variant="body2"
            color="error"
            sx={{ px: 2, py: 0.5, maxWidth: 280 }}
          >
            {erroTroca}
          </Typography>
        )}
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

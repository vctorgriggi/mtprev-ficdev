'use client';

import AddRoundedIcon from '@mui/icons-material/AddRounded';
import AdminPanelSettingsRoundedIcon from '@mui/icons-material/AdminPanelSettingsRounded';
import BlockRoundedIcon from '@mui/icons-material/BlockRounded';
import EditRoundedIcon from '@mui/icons-material/EditRounded';
import KeyRoundedIcon from '@mui/icons-material/KeyRounded';
import MoreVertRoundedIcon from '@mui/icons-material/MoreVertRounded';
import RestartAltRoundedIcon from '@mui/icons-material/RestartAltRounded';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Chip from '@mui/material/Chip';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import DialogContentText from '@mui/material/DialogContentText';
import DialogTitle from '@mui/material/DialogTitle';
import IconButton from '@mui/material/IconButton';
import ListItemIcon from '@mui/material/ListItemIcon';
import Menu from '@mui/material/Menu';
import MenuItem from '@mui/material/MenuItem';
import Paper from '@mui/material/Paper';
import TextField from '@mui/material/TextField';
import Tooltip from '@mui/material/Tooltip';
import Typography from '@mui/material/Typography';
import { DataGrid, type GridColDef } from '@mui/x-data-grid';
import { type ReactNode, useState, useTransition } from 'react';

import { dataHora } from '@/core/lib/formatos';
import { COLUNAS, GRADE_PADRAO } from '@/core/painel/grade';
import { CabecalhoPagina } from '@/core/painel/textos';
import {
  DESCRICAO_PERFIL,
  type Perfil,
  ROTULO_PERFIL,
} from '@/features/autenticacao/tipos';
import {
  gerarNovaSenha,
  mudarNome,
  mudarPerfil,
  mudarSituacao,
  type ResultadoAcao,
} from '@/features/contas/acoes';
import type { Conta } from '@/features/contas/tipos';

import { DialogoNovaConta } from './dialogo-nova-conta';
import { OpcoesPerfil } from './opcoes-perfil';
import { SenhaGerada } from './senha-gerada';

type Acao = 'nome' | 'perfil' | 'senha' | 'desativar' | 'reativar';

const ROTULO_ACAO: Record<Acao, string> = {
  nome: 'Editar nome',
  perfil: 'Alterar perfil',
  senha: 'Redefinir senha',
  desativar: 'Desativar acesso',
  reativar: 'Reativar acesso',
};

const ICONE_ACAO: Record<Acao, ReactNode> = {
  nome: <EditRoundedIcon fontSize="small" />,
  perfil: <AdminPanelSettingsRoundedIcon fontSize="small" />,
  senha: <KeyRoundedIcon fontSize="small" />,
  desativar: <BlockRoundedIcon fontSize="small" />,
  reativar: <RestartAltRoundedIcon fontSize="small" />,
};

const acoesDa = (conta: Conta): Acao[] =>
  conta.ativo ? ['nome', 'perfil', 'senha', 'desativar'] : ['nome', 'reativar'];

function situacao(conta: Conta): {
  rotulo: string;
  cor: 'success' | 'info' | 'default';
} {
  if (!conta.ativo) return { rotulo: 'Desativada', cor: 'default' };
  if (conta.trocaSenhaPendente)
    return { rotulo: 'Aguardando nova senha', cor: 'info' };
  return { rotulo: 'Ativa', cor: 'success' };
}

const CONFIRMACAO: Record<
  Exclude<Acao, 'nome' | 'perfil'>,
  { titulo: string; texto: (nome: string) => string; cor: 'primary' | 'error' }
> = {
  senha: {
    titulo: 'Redefinir senha?',
    texto: (nome) =>
      `${nome} sai de todas as sessões e recebe uma senha temporária, que você vai ver a seguir. No próximo acesso, a pessoa cria uma senha nova.`,
    cor: 'primary',
  },
  desativar: {
    titulo: 'Desativar acesso?',
    texto: (nome) =>
      `${nome} sai do painel agora e não entra mais. O histórico do que fez continua registrado, e o acesso pode ser reativado.`,
    cor: 'error',
  },
  reativar: {
    titulo: 'Reativar acesso?',
    texto: (nome) =>
      `${nome} volta a entrar no painel, com o perfil e a senha que tinha.`,
    cor: 'primary',
  },
};

function MenuAcoes({
  conta,
  aoEscolher,
}: {
  conta: Conta;
  aoEscolher: (acao: Acao) => void;
}) {
  const [ancora, setAncora] = useState<HTMLElement | null>(null);
  return (
    <>
      <IconButton
        size="small"
        aria-label={`Ações da conta de ${conta.nome}`}
        aria-haspopup="true"
        onClick={(e) => setAncora(e.currentTarget)}
      >
        <MoreVertRoundedIcon fontSize="small" />
      </IconButton>
      <Menu
        anchorEl={ancora}
        open={ancora !== null}
        onClose={() => setAncora(null)}
        anchorOrigin={{ horizontal: 'right', vertical: 'bottom' }}
        transformOrigin={{ horizontal: 'right', vertical: 'top' }}
      >
        {acoesDa(conta).map((acao) => (
          <MenuItem
            key={acao}
            onClick={() => {
              setAncora(null);
              aoEscolher(acao);
            }}
            sx={acao === 'desativar' ? { color: 'error.main' } : undefined}
          >
            <ListItemIcon sx={{ color: 'inherit' }}>
              {ICONE_ACAO[acao]}
            </ListItemIcon>
            {ROTULO_ACAO[acao]}
          </MenuItem>
        ))}
      </Menu>
    </>
  );
}

export function GestaoContas({
  contas,
  meuLogin,
}: {
  contas: Conta[];
  meuLogin: string;
}) {
  const [novaAberta, setNovaAberta] = useState(false);
  // Cada abertura monta o diálogo de novo, sem o estado da ação anterior.
  const [chaveNova, setChaveNova] = useState(0);
  const [pendente, setPendente] = useState<{ conta: Conta; acao: Acao } | null>(
    null,
  );
  const [novoPerfil, setNovoPerfil] = useState<Perfil | ''>('');
  const [senha, setSenha] = useState<{ login: string; senha: string } | null>(
    null,
  );
  const [novoNome, setNovoNome] = useState('');
  const [erro, setErro] = useState<string | null>(null);
  const [executando, iniciar] = useTransition();

  const escolher = (conta: Conta, acao: Acao) => {
    setErro(null);
    setNovoPerfil(conta.perfil);
    setNovoNome(conta.nome);
    setPendente({ conta, acao });
  };

  const confirmar = () => {
    if (!pendente) return;
    const { conta, acao } = pendente;
    iniciar(async () => {
      let r: ResultadoAcao;
      if (acao === 'nome') {
        if (!novoNome.trim() || novoNome.trim() === conta.nome) return;
        r = await mudarNome(conta.login, novoNome);
      } else if (acao === 'perfil') {
        if (!novoPerfil || novoPerfil === conta.perfil) return;
        r = await mudarPerfil(conta.login, novoPerfil);
      } else if (acao === 'senha') r = await gerarNovaSenha(conta.login);
      else r = await mudarSituacao(conta.login, acao === 'reativar');
      // Nome e perfil recusados ficam no diálogo, com o que foi digitado ou escolhido.
      const editava = acao === 'nome' || acao === 'perfil';
      if (r.ok || !editava) setPendente(null);
      if (!r.ok) setErro(r.erro);
      else if (r.senha) setSenha({ login: conta.login, senha: r.senha });
    });
  };

  const fecharEdicao = () => {
    setPendente(null);
    setErro(null);
  };

  const erroNaEdicao = erro && (
    <Alert severity="error" role="alert" sx={{ mb: 2 }}>
      {erro}
    </Alert>
  );

  const colunas: GridColDef<Conta>[] = [
    {
      field: 'nome',
      headerName: 'Nome',
      ...COLUNAS.nome,
      renderCell: ({ row }) => (
        <Box
          sx={{
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            height: '100%',
            lineHeight: 1.35,
          }}
        >
          <Typography variant="body2" sx={{ fontWeight: 600 }} noWrap>
            {row.login === meuLogin ? `${row.nome} (você)` : row.nome}
          </Typography>
          <Typography variant="body2" color="text.secondary" noWrap>
            {row.login}
          </Typography>
        </Box>
      ),
    },
    {
      field: 'perfil',
      headerName: 'Perfil',
      ...COLUNAS.tipo,
      valueGetter: (_v, row) => ROTULO_PERFIL[row.perfil],
      renderCell: ({ row, value }) => (
        <Tooltip title={DESCRICAO_PERFIL[row.perfil]}>
          <Chip size="small" variant="outlined" label={value} />
        </Tooltip>
      ),
    },
    {
      field: 'situacao',
      headerName: 'Situação',
      ...COLUNAS.situacao,
      valueGetter: (_v, row) => situacao(row).rotulo,
      renderCell: ({ row }) => {
        const s = situacao(row);
        return (
          <Chip
            size="small"
            variant="outlined"
            color={s.cor}
            label={s.rotulo}
          />
        );
      },
    },
    {
      field: 'ultimoAcessoEm',
      headerName: 'Último acesso',
      ...COLUNAS.dataHora,
      valueFormatter: (v: string | null) => (v ? dataHora(v) : '—'),
    },
    {
      field: 'acoes',
      headerName: 'Ações',
      width: 110,
      sortable: false,
      align: 'center',
      headerAlign: 'center',
      renderCell: ({ row }) =>
        row.login === meuLogin ? (
          <Typography variant="body2" color="text.secondary">
            Sua conta
          </Typography>
        ) : (
          <MenuAcoes conta={row} aoEscolher={(a) => escolher(row, a)} />
        ),
    },
  ];

  const confirmacao =
    pendente && pendente.acao !== 'perfil' && pendente.acao !== 'nome'
      ? CONFIRMACAO[pendente.acao]
      : null;

  return (
    <>
      <CabecalhoPagina
        titulo="Contas do painel"
        descricao="Quem entra no painel e com que perfil. Ninguém altera a própria conta por aqui."
        acao={
          <Button
            variant="contained"
            startIcon={<AddRoundedIcon />}
            onClick={() => {
              setChaveNova((k) => k + 1);
              setNovaAberta(true);
            }}
          >
            Nova conta
          </Button>
        }
      />
      {erro && !pendente && (
        <Alert severity="error" onClose={() => setErro(null)}>
          {erro}
        </Alert>
      )}
      <Paper variant="outlined">
        <DataGrid
          {...GRADE_PADRAO}
          rows={contas}
          columns={colunas}
          getRowId={(c) => c.login}
          autoHeight
          initialState={{ pagination: { paginationModel: { pageSize: 25 } } }}
          pageSizeOptions={[25, 50, 100]}
          localeText={{
            ...GRADE_PADRAO.localeText,
            noRowsLabel: 'Nenhuma conta.',
          }}
        />
      </Paper>

      <DialogoNovaConta
        key={chaveNova}
        aberto={novaAberta}
        aoFechar={() => setNovaAberta(false)}
      />

      <Dialog
        open={pendente?.acao === 'nome'}
        onClose={fecharEdicao}
        maxWidth="xs"
        fullWidth
      >
        <DialogTitle>Editar nome</DialogTitle>
        <DialogContent>
          {erroNaEdicao}
          <DialogContentText sx={{ mb: 2 }}>
            Para corrigir o nome de quem não consegue entrar. Cada pessoa também
            muda o próprio nome em Minha conta.
          </DialogContentText>
          <TextField
            label="Nome"
            value={novoNome}
            onChange={(e) => setNovoNome(e.target.value)}
            required
            fullWidth
            autoFocus
            slotProps={{ htmlInput: { maxLength: 120 } }}
          />
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={fecharEdicao}>Cancelar</Button>
          <Button
            variant="contained"
            onClick={confirmar}
            disabled={
              executando ||
              novoNome.trim().length < 3 ||
              novoNome.trim() === pendente?.conta.nome
            }
          >
            Salvar
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={pendente?.acao === 'perfil'}
        onClose={fecharEdicao}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Alterar perfil</DialogTitle>
        <DialogContent>
          {erroNaEdicao}
          <DialogContentText sx={{ mb: 2 }}>
            O novo perfil vale na próxima ação de {pendente?.conta.nome}, sem
            precisar entrar de novo.
          </DialogContentText>
          {pendente && (
            <OpcoesPerfil
              valor={novoPerfil}
              aoMudar={setNovoPerfil}
              atual={pendente.conta.perfil}
            />
          )}
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={fecharEdicao}>Cancelar</Button>
          <Button
            variant="contained"
            onClick={confirmar}
            disabled={
              executando || !novoPerfil || novoPerfil === pendente?.conta.perfil
            }
          >
            Alterar perfil
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={confirmacao !== null}
        onClose={() => setPendente(null)}
        maxWidth="xs"
        fullWidth
      >
        <DialogTitle>{confirmacao?.titulo}</DialogTitle>
        <DialogContent>
          <DialogContentText>
            {pendente && confirmacao?.texto(pendente.conta.nome)}
          </DialogContentText>
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => setPendente(null)}>Cancelar</Button>
          <Button
            variant="contained"
            color={confirmacao?.cor}
            onClick={confirmar}
            disabled={executando}
          >
            {pendente ? ROTULO_ACAO[pendente.acao] : ''}
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={senha !== null}
        onClose={() => setSenha(null)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Senha redefinida</DialogTitle>
        <DialogContent>
          {senha && <SenhaGerada login={senha.login} senha={senha.senha} />}
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button variant="contained" onClick={() => setSenha(null)}>
            Concluir
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}

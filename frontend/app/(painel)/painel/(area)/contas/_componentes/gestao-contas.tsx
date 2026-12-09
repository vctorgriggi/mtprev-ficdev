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
import { avisarErro, avisarSucesso } from '@/core/painel/avisos';
import { DialogoFormulario } from '@/core/painel/dialogo-formulario';
import { COLUNAS, GRADE_PADRAO } from '@/core/painel/grade';
import { CabecalhoPagina } from '@/core/painel/textos';
import {
  DESCRICAO_PERFIL,
  type Perfil,
  ROTULO_PERFIL,
} from '@/features/autenticacao/tipos';
import {
  type ContaCriada,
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
  {
    titulo: string;
    texto: (nome: string) => string;
    cor: 'primary' | 'error';
    /** Sem aviso quando o resultado já aparece num diálogo (a senha nova). */
    feito?: (nome: string) => string;
  }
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
    feito: (nome) => `Acesso de ${nome} desativado.`,
  },
  reativar: {
    titulo: 'Reativar acesso?',
    texto: (nome) =>
      `${nome} volta a entrar no painel, com o perfil e a senha que tinha.`,
    cor: 'primary',
    feito: (nome) => `Acesso de ${nome} reativado.`,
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
  // A última escolhida segue desenhada enquanto o diálogo fecha, sem esvaziar na animação.
  const [mostrada, setMostrada] = useState<{ conta: Conta; acao: Acao } | null>(
    null,
  );
  const [novoPerfil, setNovoPerfil] = useState<Perfil | ''>('');
  const [senha, setSenha] = useState<(ContaCriada & { titulo: string }) | null>(
    null,
  );
  const [senhaAberta, setSenhaAberta] = useState(false);
  const mostrarSenha = (titulo: string, criada: ContaCriada) => {
    setSenha({ titulo, ...criada });
    setSenhaAberta(true);
  };
  const [novoNome, setNovoNome] = useState('');
  const [erro, setErro] = useState<string | null>(null);
  const [executando, iniciar] = useTransition();

  const escolher = (conta: Conta, acao: Acao) => {
    setErro(null);
    setNovoPerfil(conta.perfil);
    setNovoNome(conta.nome);
    setPendente({ conta, acao });
    setMostrada({ conta, acao });
  };

  const confirmar = () => {
    if (!pendente) return;
    const { conta, acao } = pendente;
    iniciar(async () => {
      let r: ResultadoAcao;
      let feito: string | undefined;
      if (acao === 'nome') {
        if (!novoNome.trim() || novoNome.trim() === conta.nome) return;
        r = await mudarNome(conta.login, novoNome);
        feito = `Nome de ${novoNome.trim()} atualizado.`;
      } else if (acao === 'perfil') {
        if (!novoPerfil || novoPerfil === conta.perfil) return;
        r = await mudarPerfil(conta.login, novoPerfil);
        feito = `${conta.nome} agora é ${ROTULO_PERFIL[novoPerfil]}.`;
      } else {
        r =
          acao === 'senha'
            ? await gerarNovaSenha(conta.login)
            : await mudarSituacao(conta.login, acao === 'reativar');
        feito = CONFIRMACAO[acao].feito?.(conta.nome);
      }
      // Nome e perfil recusados ficam no diálogo, com o que foi digitado ou escolhido; as
      // confirmações fecham e avisam.
      const editava = acao === 'nome' || acao === 'perfil';
      if (!r.ok) {
        if (editava) setErro(r.erro);
        else {
          setPendente(null);
          avisarErro(r.erro);
        }
        return;
      }
      setPendente(null);
      if (r.senha)
        mostrarSenha('Senha redefinida', {
          login: conta.login,
          senha: r.senha,
        });
      if (feito) avisarSucesso(feito);
    });
  };

  const fechar = () => setPendente(null);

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
    mostrada && mostrada.acao !== 'perfil' && mostrada.acao !== 'nome'
      ? CONFIRMACAO[mostrada.acao]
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
        aoCriar={(criada) => {
          setNovaAberta(false);
          mostrarSenha('Conta criada', criada);
        }}
      />

      <DialogoFormulario
        aberto={pendente?.acao === 'nome'}
        titulo="Editar nome"
        enviando={executando}
        sujo={novoNome.trim() !== mostrada?.conta.nome}
        aoFechar={fechar}
        maxWidth="xs"
        botao={
          <Button
            variant="contained"
            onClick={confirmar}
            loading={executando}
            disabled={
              novoNome.trim().length < 3 ||
              novoNome.trim() === mostrada?.conta.nome
            }
          >
            Salvar
          </Button>
        }
      >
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
      </DialogoFormulario>

      <DialogoFormulario
        aberto={pendente?.acao === 'perfil'}
        titulo="Alterar perfil"
        enviando={executando}
        aoFechar={fechar}
        botao={
          <Button
            variant="contained"
            onClick={confirmar}
            loading={executando}
            disabled={!novoPerfil || novoPerfil === mostrada?.conta.perfil}
          >
            Alterar perfil
          </Button>
        }
      >
        {erroNaEdicao}
        <DialogContentText sx={{ mb: 2 }}>
          O novo perfil vale na próxima ação de {mostrada?.conta.nome}, sem
          precisar entrar de novo.
        </DialogContentText>
        {mostrada && (
          <OpcoesPerfil
            valor={novoPerfil}
            aoMudar={setNovoPerfil}
            atual={mostrada.conta.perfil}
          />
        )}
      </DialogoFormulario>

      <DialogoFormulario
        aberto={pendente !== null && confirmacao !== null}
        titulo={confirmacao?.titulo ?? ''}
        enviando={executando}
        focoNoCancelar
        aoFechar={fechar}
        maxWidth="xs"
        botao={
          <Button
            variant="contained"
            color={confirmacao?.cor}
            onClick={confirmar}
            loading={executando}
          >
            {mostrada ? ROTULO_ACAO[mostrada.acao] : ''}
          </Button>
        }
      >
        <DialogContentText>
          {mostrada && confirmacao?.texto(mostrada.conta.nome)}
        </DialogContentText>
      </DialogoFormulario>

      <Dialog
        open={senhaAberta}
        onClose={() => setSenhaAberta(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>{senha?.titulo}</DialogTitle>
        <DialogContent>
          {senha && <SenhaGerada login={senha.login} senha={senha.senha} />}
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button variant="contained" onClick={() => setSenhaAberta(false)}>
            Concluir
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}

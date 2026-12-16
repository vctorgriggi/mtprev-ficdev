'use client';

import CheckIcon from '@mui/icons-material/CheckRounded';
import CloseIcon from '@mui/icons-material/CloseRounded';
import EditIcon from '@mui/icons-material/EditRounded';
import ForwardToInboxIcon from '@mui/icons-material/ForwardToInboxRounded';
import UndoIcon from '@mui/icons-material/UndoRounded';
import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import DialogContentText from '@mui/material/DialogContentText';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import { type ReactNode, useState, useTransition } from 'react';

import { avisarSucesso } from '@/core/painel/avisos';
import { DialogoFormulario } from '@/core/painel/dialogo-formulario';
import { BarraDoRodape } from '@/core/painel/rodape-da-pagina';
import { revisarMinuta, salvarMinuta } from '@/features/solicitacoes/acoes';
import { type Decisao, ROTULO_DECISAO } from '@/features/solicitacoes/tipos';
import {
  erroNaJustificativa,
  erroNaMinuta,
  erroNasPendencias,
  pendenciasDoTexto,
} from '@/features/solicitacoes/validacao';

const ICONE: Record<Decisao, ReactNode> = {
  aprovada: <CheckIcon />,
  em_correcao: <UndoIcon />,
  aguardando_complementacao: <ForwardToInboxIcon />,
  reprovada: <CloseIcon />,
};

// "Aprovar e enviar" na ponta direita, como a ação principal de toda barra; "Reprovar" na ponta
// esquerda, longe dele, para não ser clicado no lugar de outra.
const DEVOLVEM: readonly Decisao[] = [
  'em_correcao',
  'aguardando_complementacao',
];

const EXPLICACAO: Record<Decisao, string> = {
  aprovada:
    'A minuta vai para o solicitante como está, com as fontes citadas. A aprovação fica registrada em seu nome.',
  em_correcao:
    'A minuta volta ao agente de IA, que a refaz seguindo o seu pedido. Nada vai para o solicitante até nova aprovação.',
  aguardando_complementacao:
    'O solicitante vê, no acompanhamento do pedido, só a lista do que falta. O motivo fica no histórico interno.',
  reprovada:
    'A minuta do agente é descartada e nada vai para o solicitante. O pedido volta para a revisão sem minuta, para um analista escrever a resposta.',
};

const FEITO: Record<Decisao, string> = {
  aprovada: 'Resposta aprovada e enviada ao solicitante.',
  em_correcao: 'Minuta devolvida ao agente para correção.',
  aguardando_complementacao: 'Pedido de complementação enviado ao solicitante.',
  reprovada:
    'Minuta reprovada. O pedido aguarda uma resposta escrita por um analista.',
};

const ROTULO_MOTIVO: Record<Exclude<Decisao, 'aprovada'>, string> = {
  em_correcao: 'O que o agente deve corrigir',
  aguardando_complementacao: 'Motivo (interno)',
  reprovada: 'Motivo da reprovação (interno)',
};

export function RevisaoMinuta({
  protocolo,
  versao,
  texto,
  podeEditar,
  decisoes,
  escreveu,
  pendenciasPropostas,
}: {
  protocolo: string;
  /** A versão do dicionário mostrada na ficha: toda decisão e edição se refere a ela. */
  versao: number;
  texto: string | null;
  podeEditar: boolean;
  decisoes: readonly Decisao[];
  /** Quem escreveu a minuta vê, no lugar de "Aprovar", por que não a aprova. */
  escreveu: boolean;
  /** As do agente: o revisor confere, corrige e completa antes de o solicitante ver. */
  pendenciasPropostas: string[];
}) {
  const [editando, setEditando] = useState(false);
  const [rascunho, setRascunho] = useState('');
  const [escolhida, setEscolhida] = useState<Decisao | null>(null);
  // A última escolhida segue desenhada enquanto o diálogo fecha, sem esvaziar na animação.
  const [mostrada, setMostrada] = useState<Decisao>('aprovada');
  const [justificativa, setJustificativa] = useState('');
  const [pendencias, setPendencias] = useState('');
  const [erroCampo, setErroCampo] = useState<string | null>(null);
  const [erroLista, setErroLista] = useState<string | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [executando, iniciar] = useTransition();

  const abrir = (decisao: Decisao) => {
    setErro(null);
    setErroCampo(null);
    setErroLista(null);
    setJustificativa('');
    setPendencias(pendenciasPropostas.join('\n'));
    setEscolhida(decisao);
    setMostrada(decisao);
  };

  const abrirEdicao = () => {
    setErro(null);
    setErroCampo(null);
    setRascunho(texto ?? '');
    setEditando(true);
  };

  const salvar = () => {
    const invalida = erroNaMinuta(rascunho);
    if (invalida) {
      setErroCampo(invalida);
      return;
    }
    iniciar(async () => {
      const r = await salvarMinuta(protocolo, versao, rascunho);
      // Recusado, o diálogo fica aberto: o texto escrito não se perde.
      if (r.ok) {
        setEditando(false);
        avisarSucesso(`Versão ${versao + 1} da minuta salva.`);
      } else setErro(r.erro);
    });
  };

  const confirmar = () => {
    if (!escolhida) return;
    const lista =
      escolhida === 'aguardando_complementacao'
        ? pendenciasDoTexto(pendencias)
        : [];
    const naLista =
      escolhida === 'aguardando_complementacao'
        ? erroNasPendencias(lista)
        : null;
    const noMotivo = erroNaJustificativa(escolhida, justificativa);
    setErroLista(naLista);
    setErroCampo(noMotivo);
    if (naLista || noMotivo) return;
    iniciar(async () => {
      const r = await revisarMinuta(
        protocolo,
        versao,
        escolhida,
        justificativa,
        lista,
      );
      if (r.ok) {
        setEscolhida(null);
        avisarSucesso(FEITO[escolhida]);
      } else setErro(r.erro);
    });
  };

  const botao = (decisao: Decisao, variante: 'outlined' | 'contained') =>
    decisoes.includes(decisao) && (
      <Button
        key={decisao}
        variant={variante}
        color={decisao === 'reprovada' ? 'error' : 'primary'}
        startIcon={ICONE[decisao]}
        onClick={() => abrir(decisao)}
        sx={decisao === 'reprovada' ? { mr: 'auto' } : undefined}
      >
        {ROTULO_DECISAO[decisao]}
      </Button>
    );

  // No cartão da resposta fica só "Escrever minuta", que muda o texto; a decisão vai para a
  // barra do rodapé, à vista enquanto se lê a minuta inteira.
  return (
    <>
      {podeEditar && (
        <Button
          size="small"
          variant="outlined"
          startIcon={<EditIcon />}
          onClick={abrirEdicao}
        >
          {texto ? 'Editar minuta' : 'Escrever minuta'}
        </Button>
      )}
      <BarraDoRodape>
        {botao('reprovada', 'outlined')}
        {DEVOLVEM.map((d) => botao(d, 'outlined'))}
        {escreveu ? (
          <Typography variant="body2" color="textSecondary">
            Você escreveu esta minuta: outra pessoa aprova.
          </Typography>
        ) : (
          botao('aprovada', 'contained')
        )}
      </BarraDoRodape>
      <DialogoFormulario
        aberto={editando}
        titulo={texto ? 'Editar minuta' : 'Escrever minuta'}
        enviando={executando}
        sujo={rascunho !== (texto ?? '')}
        aoFechar={() => setEditando(false)}
        maxWidth="md"
        botao={
          <Button variant="contained" onClick={salvar} loading={executando}>
            Salvar nova versão
          </Button>
        }
      >
        <DialogContentText>
          Salvar cria a versão {versao + 1} da resposta, em seu nome. Ela
          precisa ser aprovada por outra pessoa antes de ir para o solicitante.
        </DialogContentText>
        {erro && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {erro}
          </Alert>
        )}
        <TextField
          autoFocus
          required
          fullWidth
          multiline
          minRows={8}
          label="Resposta ao solicitante"
          value={rascunho}
          onChange={(e) => {
            setRascunho(e.target.value);
            setErroCampo(null);
          }}
          error={erroCampo !== null}
          helperText={
            erroCampo ?? `${rascunho.trim().length} de 5.000 caracteres`
          }
          slotProps={{ htmlInput: { maxLength: 5000 } }}
          sx={{ mt: 2 }}
        />
      </DialogoFormulario>
      <DialogoFormulario
        aberto={escolhida !== null}
        titulo={`${ROTULO_DECISAO[mostrada]}?`}
        enviando={executando}
        sujo={
          justificativa.trim() !== '' ||
          pendencias !== pendenciasPropostas.join('\n')
        }
        // Aprovar não tem campo: o foco começa no Cancelar, e enviar ao solicitante pede um clique.
        focoNoCancelar={mostrada === 'aprovada'}
        aoFechar={() => setEscolhida(null)}
        botao={
          <Button
            variant="contained"
            color={mostrada === 'reprovada' ? 'error' : 'primary'}
            onClick={confirmar}
            loading={executando}
          >
            {ROTULO_DECISAO[mostrada]}
          </Button>
        }
      >
        <DialogContentText>
          {`Sobre a versão ${versao} da minuta. ${EXPLICACAO[mostrada]}`}
        </DialogContentText>
        {erro && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {erro}
          </Alert>
        )}
        {mostrada === 'aguardando_complementacao' && (
          <TextField
            autoFocus
            required
            fullWidth
            multiline
            minRows={4}
            label="O que falta (o solicitante vê)"
            value={pendencias}
            onChange={(e) => {
              setPendencias(e.target.value);
              setErroLista(null);
            }}
            error={erroLista !== null}
            helperText={
              erroLista ??
              (pendenciasPropostas.length > 0
                ? 'Um item por linha. Veio com o que o agente propôs: confira, corrija e complete.'
                : 'Um item por linha. O agente não propôs pendências.')
            }
            sx={{ mt: 2 }}
          />
        )}
        {mostrada !== 'aprovada' && (
          <TextField
            autoFocus={mostrada !== 'aguardando_complementacao'}
            required
            fullWidth
            multiline
            minRows={3}
            label={ROTULO_MOTIVO[mostrada]}
            value={justificativa}
            onChange={(e) => {
              setJustificativa(e.target.value);
              setErroCampo(null);
            }}
            error={erroCampo !== null}
            helperText={erroCampo ?? ' '}
            slotProps={{ htmlInput: { maxLength: 2000 } }}
            sx={{ mt: 2 }}
          />
        )}
      </DialogoFormulario>
    </>
  );
}

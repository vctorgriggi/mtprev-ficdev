'use client';

import AutorenewRoundedIcon from '@mui/icons-material/AutorenewRounded';
import CheckIcon from '@mui/icons-material/CheckRounded';
import CloseIcon from '@mui/icons-material/CloseRounded';
import EditIcon from '@mui/icons-material/EditRounded';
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
import { GERACAO_COMECANDO } from '@/features/auditoria/agente';
import { decidir, regerar, salvarTexto } from '@/features/relatorios/acoes';
import {
  DECIDE_EM,
  type Decisao,
  EDITA_EM,
  novaGeracao,
  REGERA_EM,
  ROTULO_DECISAO,
  type SituacaoRelatorio,
} from '@/features/relatorios/tipos';
import {
  erroNaJustificativa,
  erroNoTexto,
  TEXTO_MAXIMO,
} from '@/features/relatorios/validacao';

import { AgenteTrabalhando } from '../../../_componentes/agente-trabalhando';

const ICONE: Record<Decisao, ReactNode> = {
  aprovar: <CheckIcon />,
  solicitar_correcao: <UndoIcon />,
  reprovar: <CloseIcon />,
};

const EXPLICACAO: Record<Decisao, string> = {
  aprovar:
    'O relatório fica visível ao gestor, com os indicadores que usou. Aprovado não se edita: corrigir depois é gerar outro. A aprovação fica registrada em seu nome.',
  solicitar_correcao:
    'O relatório não é publicado. Depois você regera a minuta, e o modelo recebe o que você escrever aqui, com os mesmos números; ou edita o texto você mesmo.',
  reprovar:
    'O relatório não é publicado. Regerar depois recalcula os indicadores com o mesmo recorte e escreve uma minuta nova.',
};

const FEITO: Record<Decisao, string> = {
  aprovar: 'Relatório aprovado. O gestor já pode lê-lo.',
  solicitar_correcao: 'Correção pedida. Regere a minuta ou edite o texto.',
  reprovar: 'Relatório reprovado. Ele não será publicado.',
};

const ROTULO_MOTIVO: Record<Exclude<Decisao, 'aprovar'>, string> = {
  solicitar_correcao: 'O que corrigir (o modelo recebe este texto)',
  reprovar: 'Motivo da reprovação',
};

export function RevisaoRelatorio({
  id,
  versao,
  texto,
  situacao,
  ehAutor,
}: {
  id: number;
  /** A versão mostrada: toda decisão se refere a ela. */
  versao: number;
  texto: string;
  situacao: SituacaoRelatorio;
  /** Quem gerou ou editou vê, no lugar de "Aprovar", por que não o aprova. */
  ehAutor: boolean;
}) {
  const [editando, setEditando] = useState(false);
  const [rascunho, setRascunho] = useState('');
  const [regerando, setRegerando] = useState(false);
  // A geração pedida no diálogo de regerar, para acompanhar os passos.
  const [geracao, setGeracao] = useState<string | null>(null);
  const [falhou, setFalhou] = useState(false);
  const [escolhida, setEscolhida] = useState<Decisao | null>(null);
  // A última escolhida segue desenhada enquanto o diálogo fecha, sem esvaziar na animação.
  const [mostrada, setMostrada] = useState<Decisao>('aprovar');
  const [justificativa, setJustificativa] = useState('');
  const [erroCampo, setErroCampo] = useState<string | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [executando, iniciar] = useTransition();

  const limpar = () => {
    setErro(null);
    setErroCampo(null);
  };

  const abrir = (decisao: Decisao) => {
    limpar();
    setJustificativa('');
    setEscolhida(decisao);
    setMostrada(decisao);
  };

  const salvar = () => {
    const invalido = erroNoTexto(rascunho);
    if (invalido) return setErroCampo(invalido);
    iniciar(async () => {
      const r = await salvarTexto(id, rascunho);
      // Recusado, o diálogo fica aberto: o texto escrito não se perde.
      if (r.ok) {
        setEditando(false);
        avisarSucesso(`Versão ${versao + 1} do relatório salva.`);
      } else setErro(r.erro);
    });
  };

  const confirmarRegerar = () => {
    const g = novaGeracao();
    setGeracao(g);
    setFalhou(false);
    setErro(null);
    iniciar(async () => {
      const r = await regerar(id, g);
      if (r.ok) {
        setRegerando(false);
        avisarSucesso(`Versão ${versao + 1} gerada. Revise a minuta nova.`);
      } else {
        setErro(r.erro);
        setFalhou(true);
      }
    });
  };

  const confirmar = () => {
    if (!escolhida) return;
    const invalida = erroNaJustificativa(escolhida, justificativa);
    if (invalida) return setErroCampo(invalida);
    iniciar(async () => {
      const r = await decidir(id, escolhida, justificativa);
      if (r.ok) {
        setEscolhida(null);
        avisarSucesso(FEITO[escolhida]);
      } else setErro(r.erro);
    });
  };

  const decide = DECIDE_EM.includes(situacao);
  const botao = (decisao: Decisao, variante: 'outlined' | 'contained') => (
    <Button
      key={decisao}
      variant={variante}
      color={decisao === 'reprovar' ? 'error' : 'primary'}
      startIcon={ICONE[decisao]}
      onClick={() => abrir(decisao)}
      sx={decisao === 'reprovar' ? { mr: 'auto' } : undefined}
    >
      {ROTULO_DECISAO[decisao]}
    </Button>
  );

  // No cabeçalho, o que muda o texto; a decisão vai para a barra do rodapé, à vista enquanto se
  // lê o relatório inteiro. "Aprovar" na ponta direita; "Reprovar" na esquerda, longe dele.
  return (
    <>
      {REGERA_EM.includes(situacao) && (
        <Button
          size="small"
          variant={situacao === 'reprovado' ? 'contained' : 'outlined'}
          startIcon={<AutorenewRoundedIcon />}
          onClick={() => {
            limpar();
            setGeracao(null);
            setRegerando(true);
          }}
        >
          Regerar minuta
        </Button>
      )}
      {EDITA_EM.includes(situacao) && (
        <Button
          size="small"
          variant="outlined"
          startIcon={<EditIcon />}
          onClick={() => {
            limpar();
            setRascunho(texto);
            setEditando(true);
          }}
        >
          Editar texto
        </Button>
      )}
      {decide && (
        <BarraDoRodape>
          {botao('reprovar', 'outlined')}
          {botao('solicitar_correcao', 'outlined')}
          {ehAutor ? (
            <Typography variant="body2" color="textSecondary">
              Você gerou ou editou este relatório: outra pessoa aprova.
            </Typography>
          ) : (
            botao('aprovar', 'contained')
          )}
        </BarraDoRodape>
      )}
      <DialogoFormulario
        aberto={editando}
        titulo="Editar texto do relatório"
        enviando={executando}
        sujo={rascunho !== texto}
        aoFechar={() => setEditando(false)}
        maxWidth="md"
        botao={
          <Button variant="contained" onClick={salvar} loading={executando}>
            Salvar nova versão
          </Button>
        }
      >
        <DialogContentText>
          Salvar cria a versão {versao + 1}, em seu nome, e o relatório volta à
          revisão, para outra pessoa aprovar. Número que não estiver nos
          indicadores e afirmação de causa não bloqueiam o seu texto: viram
          alerta na versão.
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
          minRows={12}
          label="Texto do relatório"
          value={rascunho}
          onChange={(e) => {
            setRascunho(e.target.value);
            setErroCampo(null);
          }}
          error={erroCampo !== null}
          helperText={
            erroCampo ??
            `Seções com "## ". ${rascunho.trim().length} de 8.000 caracteres.`
          }
          slotProps={{ htmlInput: { maxLength: TEXTO_MAXIMO } }}
          sx={{ mt: 2 }}
        />
      </DialogoFormulario>
      <DialogoFormulario
        aberto={regerando}
        titulo="Regerar minuta?"
        enviando={executando}
        focoNoCancelar
        aoFechar={() => setRegerando(false)}
        botao={
          <Button
            variant="contained"
            onClick={confirmarRegerar}
            loading={executando}
          >
            Regerar
          </Button>
        }
      >
        <DialogContentText>
          {situacao === 'reprovado'
            ? 'Os indicadores são recalculados com o mesmo recorte, porque os dados podem ter mudado, e o modelo escreve uma minuta nova.'
            : 'O modelo refaz a minuta com os mesmos números e o que você pediu na correção.'}{' '}
          A versão atual fica no histórico. A geração pode levar até dois
          minutos.
        </DialogContentText>
        {erro && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {erro}
          </Alert>
        )}
        {executando && geracao && (
          <Alert severity="info" sx={{ mt: 2 }}>
            Gerando a minuta. Não feche esta janela.
          </Alert>
        )}
        {regerando && geracao && (
          <AgenteTrabalhando
            key={geracao}
            endereco={`/painel/relatorios/geracoes/${geracao}/agente`}
            inicial={GERACAO_COMECANDO}
            parado={falhou}
            semCartao
          />
        )}
      </DialogoFormulario>
      <DialogoFormulario
        aberto={escolhida !== null}
        titulo={`${ROTULO_DECISAO[mostrada]}?`}
        enviando={executando}
        sujo={justificativa.trim() !== ''}
        // Aprovar não tem campo: o foco começa no Cancelar, e publicar pede um clique.
        focoNoCancelar={mostrada === 'aprovar'}
        aoFechar={() => setEscolhida(null)}
        botao={
          <Button
            variant="contained"
            color={mostrada === 'reprovar' ? 'error' : 'primary'}
            onClick={confirmar}
            loading={executando}
          >
            {ROTULO_DECISAO[mostrada]}
          </Button>
        }
      >
        <DialogContentText>
          {`Sobre a versão ${versao} do relatório. ${EXPLICACAO[mostrada]}`}
        </DialogContentText>
        {erro && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {erro}
          </Alert>
        )}
        {mostrada !== 'aprovar' && (
          <TextField
            autoFocus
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

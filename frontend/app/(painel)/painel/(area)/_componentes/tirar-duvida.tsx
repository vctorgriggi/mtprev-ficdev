'use client';

import QuestionAnswerRoundedIcon from '@mui/icons-material/QuestionAnswerRounded';
import Button from '@mui/material/Button';

import { useAjuda } from '@/core/painel/ajuda';

/** Na tela do pedido, onde a dúvida de regra aparece: abre a conversa com o serviço já escrito. */
export function TirarDuvida({ servico }: { servico: string }) {
  const ajuda = useAjuda();
  if (!ajuda) return null;
  return (
    <Button
      size="small"
      variant="outlined"
      startIcon={<QuestionAnswerRoundedIcon />}
      aria-controls={ajuda.idPainel}
      aria-expanded={ajuda.aberto}
      onClick={(e) => ajuda.abrir(e.currentTarget, `Sobre ${servico}: `)}
    >
      Tirar dúvida sobre a regra
    </Button>
  );
}

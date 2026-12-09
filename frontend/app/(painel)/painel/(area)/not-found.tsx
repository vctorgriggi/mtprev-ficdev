import { BotaoLink } from '@/core/painel/links';
import { CabecalhoPagina } from '@/core/painel/textos';

export default function NaoEncontrado() {
  return (
    <>
      <CabecalhoPagina
        titulo="Não encontrado"
        descricao="Confira o protocolo. Ele tem o formato MTP-2026-000001."
      />
      <BotaoLink
        href="/painel/solicitacoes"
        variant="contained"
        sx={{ mt: 3, alignSelf: 'flex-start' }}
      >
        Voltar às solicitações
      </BotaoLink>
    </>
  );
}

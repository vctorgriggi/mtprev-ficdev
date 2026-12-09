import 'server-only';

import { chamarApiDoPainel, falhaPorStatus } from '@/core/api/cliente';
import { falha, type Resultado, sucesso } from '@/core/lib/resultado';

import {
  type DocumentoNoAcervoCru,
  type FichaDoAcervoCru,
  paraDocumentoNoAcervo,
  paraFichaDoAcervo,
  type PedidoDeAtualizacaoCru,
  type SuspensaoCru,
} from './mapper';
import {
  type DocumentoNoAcervo,
  type FichaDoAcervo,
  IDENTIFICADOR,
} from './tipos';

// A tela só oferece o que cabe no estado; o 409 é o estado que mudou entre a leitura e o clique.
const MUDOU = 'O documento mudou de estado. Atualize a página e confira.';

function naFicha(r: Resultado<FichaDoAcervoCru>): Resultado<FichaDoAcervo> {
  if (r.ok) return sucesso(paraFichaDoAcervo(r.dados));
  return r.falha.tipo === 'conflito'
    ? falha({ tipo: 'conflito', mensagem: MUDOU })
    : r;
}

const fora = () => falha(falhaPorStatus(404));

export async function listarAcervo(): Promise<Resultado<DocumentoNoAcervo[]>> {
  const r = await chamarApiDoPainel<DocumentoNoAcervoCru[]>('/acervo');
  return r.ok ? sucesso(r.dados.map(paraDocumentoNoAcervo)) : r;
}

export async function obterDocumento(
  identificador: string,
): Promise<Resultado<FichaDoAcervo>> {
  if (!IDENTIFICADOR.test(identificador)) return fora();
  return naFicha(
    await chamarApiDoPainel<FichaDoAcervoCru>(`/acervo/${identificador}`),
  );
}

export async function suspenderDocumento(
  identificador: string,
  motivo: string,
): Promise<Resultado<FichaDoAcervo>> {
  if (!IDENTIFICADOR.test(identificador)) return fora();
  const corpo: SuspensaoCru = { motivo };
  return naFicha(
    await chamarApiDoPainel<FichaDoAcervoCru>(
      `/acervo/${identificador}/suspensao`,
      { method: 'POST', body: JSON.stringify(corpo) },
    ),
  );
}

export async function autorizarDocumento(
  identificador: string,
): Promise<Resultado<FichaDoAcervo>> {
  if (!IDENTIFICADOR.test(identificador)) return fora();
  return naFicha(
    await chamarApiDoPainel<FichaDoAcervoCru>(
      `/acervo/${identificador}/suspensao`,
      { method: 'DELETE' },
    ),
  );
}

export async function pedirAtualizacao(
  identificador: string,
  coletar: boolean,
): Promise<Resultado<FichaDoAcervo>> {
  if (!IDENTIFICADOR.test(identificador)) return fora();
  const corpo: PedidoDeAtualizacaoCru = { coletar };
  return naFicha(
    await chamarApiDoPainel<FichaDoAcervoCru>(
      `/acervo/${identificador}/atualizacao`,
      { method: 'POST', body: JSON.stringify(corpo) },
    ),
  );
}

export async function enviarArquivoDoAcervo(
  identificador: string,
  arquivo: File,
): Promise<Resultado<FichaDoAcervo>> {
  if (!IDENTIFICADOR.test(identificador)) return fora();
  const corpo = new FormData();
  corpo.append('arquivo', arquivo, arquivo.name);
  const r = await chamarApiDoPainel<FichaDoAcervoCru>(
    `/acervo/${identificador}/arquivo`,
    { method: 'POST', body: corpo },
  );
  if (!r.ok && r.falha.tipo === 'invalido')
    return falha({
      tipo: 'invalido',
      mensagem:
        'O arquivo não parece ser o documento, ou não tem texto que dê para ler (PDF digitalizado). Confira se baixou o arquivo certo, e não a página de verificação do site.',
    });
  return naFicha(r);
}

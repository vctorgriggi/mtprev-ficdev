import { selosDaSessao } from '../_componentes/selos';

/** Os números do menu, que o navegador confere de minuto em minuto. */
export async function GET() {
  return Response.json(await selosDaSessao());
}

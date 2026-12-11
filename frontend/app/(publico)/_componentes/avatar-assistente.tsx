import { Icone } from '@/core/publico/icone';

const TAMANHO = {
  p: 'size-7 [&_svg]:size-4',
  m: 'size-10 [&_svg]:size-5',
  g: 'size-12 [&_svg]:size-6',
};

/**
 * A marca do assistente virtual, a mesma no topo da home, no chat flutuante e em cada resposta:
 * quem lê sabe que fala com o programa, não com um servidor. O verde da logo só no anel, porque
 * como fundo de ícone branco não dá contraste.
 */
export function AvatarAssistente({
  tamanho = 'm',
}: {
  tamanho?: keyof typeof TAMANHO;
}) {
  return (
    <span
      aria-hidden="true"
      className={`grid shrink-0 place-items-center rounded-full bg-primary text-primary-fg ring-2 ring-accent ring-offset-2 ring-offset-surface ${TAMANHO[tamanho]}`}
    >
      <Icone nome="conversa" />
    </span>
  );
}

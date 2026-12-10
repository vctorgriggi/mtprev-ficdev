import 'server-only';

/**
 * Onde o dashboard (Streamlit) atende. Em produção o Caddy manda `/painel/dashboard` para ele; em
 * desenvolvimento não há Caddy e ele tem porta própria (`URL_DASHBOARD` no `compose.yaml`).
 */
export const enderecoDoDashboard = (): string =>
  process.env.URL_DASHBOARD ?? '/painel/dashboard';

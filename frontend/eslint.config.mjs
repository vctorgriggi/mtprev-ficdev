import { defineConfig, globalIgnores } from 'eslint/config';
import nextVitals from 'eslint-config-next/core-web-vitals';
import nextTs from 'eslint-config-next/typescript';
import simpleImportSort from 'eslint-plugin-simple-import-sort';

// Regra de ouro: o formato cru da API só aparece no api.ts e no mapper.ts de cada feature.
const ESQUEMA_CRU = {
  group: ['@/core/api/esquema'],
  message:
    'Formato cru da API só em features/*/api.ts e mapper.ts: a tela recebe o tipo de domínio.',
};
// core é infraestrutura: não conhece as features.
const FEATURES_EM_CORE = {
  group: ['@/features/*', '@/features/**'],
  message: 'core não importa de features.',
};
// Cada lado tem o seu sistema visual: Tailwind no público, MUI no painel.
const MUI_NO_PUBLICO = {
  group: ['@mui/*', '@/core/painel/*', '@/core/painel/**'],
  message: 'O site público usa Tailwind (core/publico); MUI é só do painel.',
};

export default defineConfig([
  ...nextVitals,
  ...nextTs,
  globalIgnores([
    '.next/**',
    'out/**',
    'build/**',
    'next-env.d.ts',
    'core/api/esquema.d.ts',
  ]),
  {
    plugins: { 'simple-import-sort': simpleImportSort },
    rules: {
      'simple-import-sort/imports': [
        'error',
        {
          groups: [
            ['^\\u0000'],
            ['^node:'],
            ['^@?\\w'],
            ['^@/'],
            ['^\\.\\.'],
            ['^\\.'],
            ['\\.css$'],
          ],
        },
      ],
      'simple-import-sort/exports': 'error',
      // O Typography do MUI 9 descarta em silêncio a cor que não está nas suas chaves.
      'no-restricted-syntax': [
        'error',
        {
          selector: 'JSXAttribute[name.name="color"][value.value=/^text\\./]',
          message:
            'O Typography ignora color="text.*": use textPrimary, textSecondary ou textDisabled.',
        },
      ],
      '@typescript-eslint/no-unused-vars': [
        'error',
        {
          argsIgnorePattern: '^_',
          varsIgnorePattern: '^_',
          caughtErrorsIgnorePattern: '^_',
        },
      ],
    },
  },
  {
    files: ['app/**', 'features/**'],
    ignores: [
      'features/*/api.ts',
      'features/*/mapper.ts',
      'features/*/mapper.test.ts',
    ],
    rules: { 'no-restricted-imports': ['error', { patterns: [ESQUEMA_CRU] }] },
  },
  {
    files: ['app/(publico)/**', 'core/publico/**'],
    rules: {
      'no-restricted-imports': [
        'error',
        { patterns: [ESQUEMA_CRU, MUI_NO_PUBLICO] },
      ],
    },
  },
  {
    files: ['core/**'],
    ignores: ['core/publico/**'],
    rules: {
      'no-restricted-imports': [
        'error',
        { patterns: [ESQUEMA_CRU, FEATURES_EM_CORE] },
      ],
    },
  },
  // A mesma regra substitui a anterior em vez de somar: core/publico leva as duas proibições.
  {
    files: ['core/publico/**'],
    rules: {
      'no-restricted-imports': [
        'error',
        { patterns: [ESQUEMA_CRU, MUI_NO_PUBLICO, FEATURES_EM_CORE] },
      ],
    },
  },
]);

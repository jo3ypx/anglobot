/**
 * frontend/eslint.config.js
 *
 * Configuração do ESLint: as regras recomendadas do JavaScript e do
 * TypeScript sobre os `.ts` e `.tsx`, mais as dos hooks do React e do Fast
 * Refresh. O `eslint-config-prettier` entra em último para desligar as regras
 * de formatação que colidem com o Prettier.
 */
import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import tseslint from 'typescript-eslint'
import eslintConfigPrettier from 'eslint-config-prettier'

export default tseslint.config(
  // `coverage` é o relatório gerado pelo @vitest/coverage-v8. Os ficheiros do
  // lcov-report trazem um `/* eslint-disable */` no topo e, como aqui não há
  // regras ligadas para `.js`, o ESLint acusava-os de terem uma directiva
  // inútil: três avisos que não são do código deste projecto.
  { ignores: ['dist', 'node_modules', 'coverage'] },
  
  // Regras aplicadas ao código-fonte em TypeScript e React.
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      js.configs.recommended,
      ...tseslint.configs.recommended,
      eslintConfigPrettier,
    ],
    languageOptions: {
      ecmaVersion: 2020,
      globals: {
        ...globals.browser,
        ...globals.es2020,
      },
    },
    plugins: {
      'react-hooks': reactHooks,
      'react-refresh': reactRefresh,
    },
    rules: {
      ...reactHooks.configs.recommended.rules,
      'react-refresh/only-export-components': [
        'warn',
        { allowConstantExport: true },
      ],
      'no-unused-vars': 'off',
      // Um nome começado por "_" marca uma variável ou um parâmetro
      // intencionalmente não usado, como no tsconfig (noUnusedLocals e
      // noUnusedParameters).
      '@typescript-eslint/no-unused-vars': [
        'warn',
        {
          argsIgnorePattern: '^_',
          varsIgnorePattern: '^_',
          destructuredArrayIgnorePattern: '^_',
          caughtErrorsIgnorePattern: '^_',
        },
      ],
    },
  }
)

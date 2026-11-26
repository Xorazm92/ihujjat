// iHujjat frontend ESLint (flat config). Ishga tushirish: `npm run lint` (frontend papkasidan).
// Loyiha tekshiruvi (typecheck) TypeScript 7 bilan; linter parseri TypeScript 5.7 bilan (tools/lint).
import js from '@eslint/js';
import reactHooks from 'eslint-plugin-react-hooks';
import globals from 'globals';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  { ignores: ['dist/**', 'node_modules/**', 'tools/**'] },
  {
    files: ['src/**/*.{ts,tsx}', 'vite.config.ts'],
    extends: [js.configs.recommended, ...tseslint.configs.recommended],
    languageOptions: { ecmaVersion: 2022, sourceType: 'module', globals: { ...globals.browser, ...globals.node } },
    plugins: { 'react-hooks': reactHooks },
    rules: {
      // React: hooks qoidalari — haqiqiy xatolarni (shartli hook, eskirgan bog‘liqlik) ushlaydi
      ...reactHooks.configs.recommended.rules,
      // Ishlatilmagan kod (`_` bilan boshlanganlar ataylab)
      '@typescript-eslint/no-unused-vars': ['error', { argsIgnorePattern: '^_', varsIgnorePattern: '^_', ignoreRestSiblings: true }],
      // Izchillik
      '@typescript-eslint/consistent-type-imports': ['error', { prefer: 'type-imports', fixStyle: 'inline-type-imports', disallowTypeAnnotations: false }],
      eqeqeq: ['error', 'always', { null: 'ignore' }],
      'no-console': ['error', { allow: ['warn', 'error'] }],
      'prefer-const': 'error',
      'no-restricted-imports': ['error', {
        paths: [{ name: 'motion/react', message: 'Animatsiyalarni @/shared/ui/motion orqali import qiling (yengil LazyMotion rejimi).' }],
      }],
    },
  },
  {
    // Animatsiya moduli — yagona ruxsat etilgan joy
    files: ['src/shared/ui/motion.tsx', 'src/shared/ui/motion-features.ts'],
    rules: { 'no-restricted-imports': 'off' },
  },
  {
    files: ['**/*.test.ts'],
    rules: { 'no-console': 'off' },
  },
);

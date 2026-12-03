# `hooks/i18n/`

Hooks relacionados com internacionalização da UI.

## Ficheiros

- **`useTranslation.ts`** — Devolve `t()` (resolve a chave na língua/variante activa, com fallback para `en-GB`) e `lang`. Estado de língua/variante em si (não é um hook) vive em `i18n/language.ts`, importado por este ficheiro.

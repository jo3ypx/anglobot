# `hooks/dashboard/shared/`

- **`useProfileSync.ts`** — avisos entre partes da app que não partilham
  estado, por eventos do window: perfil actualizado, nível alterado, unidade
  concluída e variante trocada. Quem muda o dado chama a função `notify…`; quem
  o mostra subscreve com o hook `use…` correspondente.

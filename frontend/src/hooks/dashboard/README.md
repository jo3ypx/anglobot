# `hooks/dashboard/`

Hooks de dados do dashboard, organizados pelas secções da barra lateral, com
as mesmas pastas de `components/dashboard/`. Cada hook é importado do ficheiro
onde está definido; não há ficheiros de reexportação.

## `roadmap/` — Lessons

- **`useRoadmap.ts`** — Roadmap do utilizador (`GET /api/roadmap/`) e variante activa. Recarrega quando o nível muda, quando uma unidade é concluída e quando a variante muda na barra lateral.
- **`useAssessmentAvailability.ts`** — Se uma avaliação (exame de nível ou Progress Check) pode começar e, durante o período de espera, a contagem decrescente actualizada a cada segundo.
- **`useMicrophoneCheck.ts`** — Verificação do microfone antes de uma avaliação com Speaking: suporte do browser (getUserMedia e MediaRecorder), permissão e libertação imediata do microfone.

## `practice/` — Practice

- **`useLearnerSettings.ts`** — Variante activa e nível CEFR da conta (`GET /api/auth/me/`) para as páginas dos cartões, com `ready`: nenhum pedido de dados sai antes de a variante ser conhecida, por isso um cartão nunca mostra conteúdo da outra variante. Acompanha a troca de variante feita na barra lateral.
- **`usePracticePageExit.ts`** — Saída de uma página do Practice: o modal de saída e só depois a mudança de página.
- **`useSavedSections.ts`** — As secções das fichas guardadas numa edição: uma leitura por página, guardar e retirar com o estado a voltar atrás em erro. Partilhado pelo `savedSectionsContext.ts` com o botão *Guardar* (`components/common/reference/SaveSectionButton.tsx`) na lição, no modal do step, no *Material de estudo* e no cartão *Guardados*.

## `profile/` — Profile

- **`useProfile.ts`** — Perfil da página de perfil: `GET /api/auth/me/`, voz do bot da variante activa (`GET /api/progress/`) e interesses disponíveis (`GET /api/interests/`); acompanha as mudanças de nível.
- **`profileTypes.ts`** — Tipos do perfil partilhados pelos hooks desta pasta e de `settings/`.
- **`useAvatarUpload.ts`** — Envio do avatar e aviso às outras partes da app.
- **`useInterests.ts`** — Edição e gravação dos interesses (`PATCH /api/auth/me/`), com os estados de gravado e de falha.
- **`useMetrics.ts`** — Indicadores da variante activa (`GET /api/profile/metrics/`): tempo de estudo, taxa de acerto, tempo até subir de nível e marcos factuais, sem pontos nem recompensas.
- **`useExamHistory.ts`** — Histórico de exames de nível e de Progress Checks, pedidos em paralelo.

### `profile/settings/` — secções do modal de definições

- **`useNameSettings.ts`** — Nome e apelido, com validação por campo (`PATCH /api/auth/me/`).
- **`useLanguageSettings.ts`** — Língua da interface, gravada ao escolher (`PATCH /api/auth/me/`).
- **`useVoiceSettings.ts`** — Amostra de cada voz (`POST /api/tts/`) e voz do bot da variante activa (`PATCH /api/progress/update/`).
- **`usePasswordChange.ts`** — Mudança de password (`POST /api/auth/change-password/`).
- **`useTwoFactor.ts`** — Activação e desactivação da autenticação em dois passos. Os códigos de recuperação só existem em memória; com eles no ecrã, sair da página pede confirmação. Usado também no passo de 2FA do onboarding.
- **`useLogoutAllDevices.ts`** — Terminar a sessão em todos os dispositivos, incluindo este (segue para o login).
- **`useDataExport.ts`** — Descarga dos dados da conta (`GET /api/auth/export-data/`), como blob autenticado.
- **`useAccountDeletion.ts`** — Apagar a conta, com a password actual e a confirmação escrita.

## `sidebar/` — barra lateral

- **`useSidebarData.ts`** — Perfil, variante activa e estado de cada variante para a barra lateral; recarrega quando o perfil ou o nível mudam.
- **`useVariantSwitch.ts`** — Troca de variante (UK/US): modal com a escolha de voz, amostras e gravação; avisa o resto da app.
- **`useBugReport.ts`** — Formulário de reporte de erro, com a rota e o User-Agent juntos automaticamente.
- **`sidebarTypes.ts`** — Tipos partilhados pelos dois primeiros.

## `shared/` — usado por várias secções e pelo chat

- **`useProfileSync.ts`** — Avisos por eventos do window entre partes que não partilham estado: perfil actualizado, nível alterado, unidade concluída e variante trocada (`notify…` para emitir, `use…` para subscrever).

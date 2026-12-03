# `i18n/`

Internacionalização da interface. Não é o idioma que o AngloBot ensina: é o
idioma em que a app fala com o aluno. São cinco variantes — `en-GB`, `en-US`,
`pt-PT`, `pt-BR` e `es` — e `en-GB` é o recurso quando falta uma entrada.

## Os três módulos de topo

| Ficheiro | O que faz | Importado de fora de `i18n/` |
|---|---|---|
| `translations.ts` | Importa cada área abaixo e junta-as num único objecto `translations`. | 3 ficheiros |
| `language.ts` | A língua activa: funções de módulo (não um hook) e o evento `anglobot:lang-change`, que o `useTranslation` escuta para voltar a renderizar. Define `SupportedLanguage`. | 22 ficheiros |
| `translate.ts` | Consulta de chaves fora do render: `translate` na língua activa, `translateTo` numa língua dada. Os hooks usam-no dentro de callbacks assíncronos, para não dependerem do `t`, que muda de identidade a cada mudança de língua. | 11 ficheiros |

O hook `useTranslation()` não vive aqui: está em `hooks/i18n/useTranslation.ts`,
porque é um hook React a sério (usa `useState` e `useEffect`). Em `i18n/` ficam
só o estado e os dados.

## As áreas

Cada chave vive na pasta de quem a mostra, a espelhar `components/` e `pages/`:

- **`common/`** — o que mais do que uma área mostra: `common.ts` (botões e
  avisos de toda a app), `page_titles.ts` (títulos de página e *Saltar para o
  conteúdo*), `cefr_levels.ts`, `skills.ts` (nomes das competências e dos steps,
  usados pelo roadmap, pelo Practice, pelo cabeçalho do chat e por `lib/`),
  `exercise_ui.ts` (rótulos das peças de um exercício, iguais no exame, no
  Progress Check e no banco do Practice), `text_tools.ts` (ler em voz alta, ler
  devagar, traduzir), `recordings.ts` (tabela das gravações, aberta da lição, do
  Practice e do roadmap), `two_factor.ts` (verificação em dois passos:
  onboarding, perfil e login), `password.ts` (campos e regras de password:
  registo, recuperação e perfil), `writing_feedback.ts` (critérios e feedback de
  uma tarefa de escrita: Practice e conteúdo de step no roadmap),
  `reference_sheet.ts` (marcas da ficha de estudo e botão de guardar uma secção:
  lição no chat, Practice e roadmap), `interests.ts` (nomes dos interesses:
  escolhem-se no onboarding e voltam no perfil) e `voices.ts` (nomes das vozes
  do bot: onboarding, perfil, troca de variante e roleplay do Practice).
- **`auth/`** — um ficheiro por ecrã de `pages/auth/` (login, registo, termos,
  recuperação de password, verificação e reenvio de email), mais `shared.ts` e
  `validation.ts` para o que se repete entre ecrãs.
- **`onboarding/`** — os passos do onboarding, um ficheiro cada, mais
  `layout.ts` e `progress_bar.ts`.
- **`dashboard/lessons/`, `dashboard/practice/`, `dashboard/profile/`,
  `dashboard/sidebar/`** — as quatro áreas do dashboard.
  `dashboard/profile/settings/` tem um ficheiro por secção das definições.
- **`chat/`** — `chat.ts` (a conversa), `header.ts`, `ready_options.ts`,
  `exit_modals.ts`, `lesson/` (a lição e o guião) e `free_talk/`.
- **`chat/assessment/`** — o exame e o Progress Check: `placement.ts`,
  `exercises.ts`, `assessment_ui.ts`, `assessment_modals.ts`,
  `exam_results.ts` e `progress_check_results.ts`.

## en-GB e en-US

A interface segue a ortografia da variante de inglês que o aluno está a
aprender, e não uma escolha de língua separada. Cada chave tem sempre as duas
entradas: na maioria dos casos são o mesmo texto, e só divergem onde há mesmo
diferença ortográfica (*colour/color*, *organise/organize*, *centre/center*).

`language.ts:setLearningVariant()` é chamado de quatro sítios, sempre que a
variante fica conhecida ou muda: `context/OnboardingContext.tsx`,
`context/AuthContext.tsx`, `hooks/dashboard/profile/useProfile.ts` e
`hooks/dashboard/sidebar/useVariantSwitch.ts`.

Durante uma avaliação com o guard activo (`setAssessmentEnglishLock`), a
interface fica em inglês da variante de aprendizagem, seja qual for a língua
escolhida.

## Acrescentar uma chave

1. Escolher a área pela pasta de quem a vai mostrar, e não pelo tipo de texto.
   Uma chave mostrada por **mais do que uma área** vive em `common/`; mostrada
   por vários ficheiros da **mesma** área, vive no `shared.ts` dessa área.
2. Escrever as cinco entradas — `"en-GB"`, `"en-US"`, `"pt-PT"`, `"pt-BR"` e
   `es`. Todas obrigatórias: `tests/kpis_and_i18n.test.ts` falha se faltar uma.
3. `en-GB` e `en-US` só divergem com diferença ortográfica real; caso
   contrário, o mesmo texto nas duas.

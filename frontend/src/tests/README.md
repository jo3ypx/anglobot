# `tests/`

Suite de testes (Vitest + Testing Library). Correr com `npm run test:run`.

`setup.ts` corre antes de cada ficheiro de testes.

## Funções puras de `lib/`

- **`apiErrors.test.ts`** — escolha do texto dos erros da API: códigos com chave própria, mensagem genérica para os restantes, códigos de validação por campo.
- **`audioBus.test.ts`** — um só áudio a tocar de cada vez: começar um pára o anterior, quem pára larga o registo sem calar mais nada.
- **`countdown.test.ts`** — o formato de `formatCountdown`.
- **`imageAlt.test.ts`** — o texto alternativo das imagens do exame e do Progress Check: a descrição das fixtures quando existe, com o rótulo antes dela.
- **`inProgressRoute.test.ts`** — o aviso do browser antes de sair, só nas rotas com trabalho em curso.
- **`lessonScript.test.ts`** — funções puras dos steps com guião: reconhecer um step com guião, sílaba acentuada das fichas, juntar eventos sem repetir.
- **`noticeStore.test.ts`** — os avisos do chat que não interrompem: ordem, substituição pelo mesmo id, `dismissNotice` sem `onClose`, `closeNotice` com `onClose`.
- **`onboardingLock.test.ts`** — a marca de "onboarding a decorrer neste browser": dono, validade e o que conta como conflito.
- **`practiceBank.test.tsx`** — funções puras do banco e o fluxo do `PracticeExerciseBlock` (1.ª correcção com pontuação e só as erradas editáveis, nova tentativa com a resposta certa, caixa de palavras, listening com duas reproduções antes do fim e sem limite depois), mais a aula de exercícios no `ChatInterface`.
- **`readingRecorder.test.ts`** — a gravação do aluno a ler, com microfone, gravador, API e leitor falsos: cliques repetidos, parar à espera da permissão, microfone libertado, gravação vazia, falhas ao guardar e ao apagar.
- **`speechText.test.ts`** — o que a leitura em voz alta tira do texto das bolhas.
- **`studyClock.test.ts`** — tempo confirmado entre interacções, pausas longas que não contam, o áudio que conta sozinho.
- **`suggestionReason.test.ts`** — o texto dos motivos do *Suggested for you*, com as traduções reais.
- **`tabSync.test.ts`** — o aviso de mudança de sessão entre separadores.
- **`userInitials.test.ts`** — as iniciais mostradas quando não há avatar.
- **`utils.test.ts`** — utilitários puros: `roadmapUtils` e os auxiliares do `usePWA`.

## Funções puras de `hooks/`

- **`blockedShortcuts.test.ts`** — os atalhos bloqueados durante uma avaliação, em Windows/Linux e em Mac.
- **`chatHeaderState.test.ts`** — título, barra de progresso, botão de saída e temporizador do cabeçalho do chat.
- **`examFlowHelpers.test.ts`** — módulo seguinte, contexto de lição e prompt das mensagens do exame.
- **`lessonSteps.test.ts`** — ordem dos steps e progresso da unidade.
- **`progressCheckMessages.test.ts`** — módulo seguinte e mensagens do Progress Check.

## i18n e língua

- **`kpis_and_i18n.test.ts`** — duração do exame, escala Cambridge, formatação do tempo de estudo e completude das traduções (cinco línguas por chave).
- **`documentLanguage.test.ts`** — o `<html lang>` segue a língua activa, incluindo o inglês forçado das avaliações e a variante.
- **`logoutLanguage.test.ts`** — sair limpa o localStorage menos a língua das páginas de autenticação.
- **`flagCodes.test.ts`** — todas as bandeiras que a app mostra existem no pacote `flag-icons`.

## Acessibilidade

- **`dialogFocus.test.tsx`** — `useDialogFocus`: leva o foco para dentro, dá a volta com Tab, fecha com Esc e devolve o foco a quem o tinha.
- **`liveAnnouncer.test.tsx`** — as falas do primeiro render não se anunciam; cada fala nova anuncia-se uma vez.
- **`scriptFocus.test.tsx`** — o foco acompanha a conversa numa lição: ao abrir não mexe, depois de uma acção um cartão novo recebe-o.
- **`settingsFields.test.tsx`** — os erros das definições ligados aos campos (`aria-invalid`, `aria-describedby`).
- **`metricInfo.test.tsx`** — o ⓘ dos indicadores do perfil: o nome do botão diz de que indicador é.

## Autenticação, onboarding e perfil

- **`auth.test.tsx`** — fluxos de autenticação e registo.
- **`fieldRules.test.tsx`** — regras dos campos de formulário e a lista de requisitos que os campos mostram.
- **`profileRules.test.ts`** — as regras do perfil conferidas no browser: ficheiro do avatar e mínimo de interesses.
- **`onboardingCompletion.test.tsx`** — o fim do onboarding confere cada pedido: com uma falha não navega e fica `persistFailed`.
- **`placementQuestion.test.tsx`** — o cartão da pergunta do teste de nivelamento.
- **`completedLessons.test.tsx`** — lições concluídas no perfil: uma linha por lição, com a data e o relatório do fim.
- **`variantSwitch.test.tsx`** — a troca de edição confere cada pedido; com uma falha o modal volta ao passo em que estava.

## Practice

- **`practiceCards.test.tsx`** — páginas dos skills: a variante e o nível da conta, e a garantia de que nenhum exercício de lição aparece.
- **`practicePages.test.tsx`** — modal de entrada e de saída com o nome do cartão, X sempre no mesmo sítio.
- **`saved.test.tsx`** — o cartão *Guardados*: filtros com contagens e `aria-pressed`, e a palavra vista num modal.
- **`wordOfTheDay.test.tsx`** — o `WordEntry` com todas as marcas num só contentor, o Guardar, o modal *Ver* e o Retirar com confirmação.
- **`instructionHints.test.tsx`** — as ajudas de como se responde fazem parte do enunciado.

## Exercícios e avaliações

- **`exerciseLayout.test.tsx`** — as peças que mantêm à vista o material de referência: `ReferenceSplit`, `GapSelect`, `MultipleChoiceCloze` e `ReadingGappedTextOptions`.
- **`assessmentAudioPath.test.tsx`** — a pasta de media do leitor de áudio: o exame serve de `/exam-media/` e o Progress Check de `/roadmap-media/progress-check/`.
- **`assessmentInstructionHints.test.tsx`** — nos exames e Progress Checks, a regra de que uma letra já usada fica bloqueada também tem de estar no enunciado.
- **`scriptStepStart.test.tsx`** — arranque de um step com guião: o aluno lê as falas de abertura, vê o que vai aprender e diz quando está pronto.
- **`stepSummaryFormatting.test.tsx`** — formatação do resumo de um step, com markdown encaixado, e o modal de conclusão.

## Componentes gerais

- **`components.test.tsx`** — componentes do roadmap, cabeçalho do chat, `AlertModal` e `Modal`.
- **`hooks.test.tsx`** — hooks críticos.
- **`modalSizes.test.tsx`** — as quatro larguras de modal da app inteira.

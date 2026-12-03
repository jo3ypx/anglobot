# `lib/`

Módulos sem estado de ecrã: tipos, tabelas, funções puras e os controladores
que não desenham nada. A maioria não toca no React — as três excepções estão
assinaladas no fim. O estado de ecrã vive em `hooks/`, e o que se vê em
`components/` e `pages/`.

## Rede e erros

- **`api.ts`** — a base da comunicação com o backend: o URL base, o header de
  autenticação, o wrapper `apiFetch` e os prefixos da media (exames, lições,
  progress checks e banco do Practice). Devolve a resposta como veio: não a lê
  nem lança por códigos de erro.
- **`apiErrors.ts`** — lê o corpo `{ message, code, extra }` de uma resposta de
  erro e escolhe a chave de tradução. A `message` do servidor nunca é mostrada.
- **`authRequestError.ts`** — o erro dos pedidos de login, que leva o código da
  API em vez do texto do backend.

## Regras espelhadas do servidor

Cada um destes tem um par no backend, e as duas cópias têm de coincidir.

- **`avatarFile.ts`** — tipos de imagem aceites e tamanho máximo do avatar.
- **`passwordRules.ts`** — o requisito da password (comprimento mínimo), a sua
  força e as regras do username. As passwords só de algarismos, as mais usadas,
  as parecidas com os dados da conta e as que têm palavras do contexto só o
  servidor as recusa, e chegam como erro do pedido.
- **`interestsRule.ts`** — o mínimo de interesses a escolher.
- **`examDurations.ts`** — minutos de cada módulo do exame, por nível, mais a
  ordem dos módulos e a duração total.
- **`progressCheckDurations.ts`** — o mesmo para o Progress Check.

## Textos e rótulos

- **`cefrLabels.ts`** — chave do nome de cada nível CEFR.
- **`assessmentModules.ts`** — chave do nome de cada módulo de avaliação.
- **`skillGender.ts`** — género gramatical do nome de cada competência, para
  as frases que concordam com ele escolherem a forma certa.
- **`interestLabels.ts`** — chave do nome de cada interesse, pelo slug.
- **`languageMeta.ts`** — nome, bandeira, país e códigos de tradução e de voz
  de cada língua da interface.
- **`botVoices.ts`** — as quatro vozes Piper de cada variante, e os seus nomes.
- **`pageTitle.ts`** — o título do separador de cada rota.
- **`imageAlt.ts`** — o texto alternativo de uma imagem, das fixtures ou
  genérico.
- **`userInitials.ts`** — as iniciais mostradas quando não há avatar.
- **`countdown.ts`** — "2d 3h 15m" até à próxima tentativa.
- **`timeRemainingLabel.ts`** — o texto acessível dos temporizadores.
- **`recordingDuration.ts`** — a duração de uma gravação do aluno em "m:ss".
- **`suggestionReason.ts`** — a frase do motivo de cada sugestão do
  *Suggested for you*.
- **`savedFilters.ts`** — os filtros do cartão *Guardados* e a contagem de cada
  um.
- **`savedWord.ts`** — a forma de uma palavra guardada e o tema do free talk
  sobre ela.
- **`hcaptchaLanguage.ts`** — a língua do desafio do hCaptcha.

## Lições, exercícios e correcção

- **`lessonScript.ts`** — tipos e funções puras dos steps com guião e das
  fichas de conteúdo: eventos, estado, sílabas acentuadas, junção de eventos e
  as linhas do resumo do fim do step.
- **`practiceBank.ts`** — tipos e funções puras dos exercícios do banco: a
  forma do conteúdo que chega do backend (sem respostas) e do resultado da
  correcção, os tipos suportados, as lacunas, os contadores de palavras e
  frases, e o relógio do long turn.
- **`practiceLesson.ts`** — tipos e funções puras da aula de exercícios: a
  conversa à volta de cada exercício, o histórico que vai para o servidor e a
  fala de recurso quando o pedido falha. O exercício e a correcção são do
  código; o bot só conduz a conversa.
- **`practiceInstructions.ts`** — as frases de ajuda que são juntas ao
  enunciado, para serem lidas no princípio e não depois de o aluno já estar a
  responder.

## Áudio e voz

- **`tts.ts`** — leitura em voz alta: pede o áudio ao Piper por `/api/tts/` e,
  se falhar, usa a voz do browser.
- **`speechText.ts`** — prepara o texto de uma bolha para ser lido: tira
  emojis, rótulos e formatação sem mudar as palavras.
- **`readingRecorder.ts`** — o controlador da gravação do aluno a ler:
  microfone, gravar, ouvir, guardar e apagar. Tudo o que toca no microfone, na
  rede ou no áudio chega pelas `deps`, o que o torna testável sem hardware.

## Estado de módulo

Guardam estado fora do React e avisam quem os ouve.

- **`noticeStore.ts`** — os avisos do chat que não interrompem: mostrar,
  substituir pelo mesmo id, retirar e fechar.
- **`studyClock.ts`** — a contagem do tempo de estudo confirmado, sem browser
  nem rede.
- **`tabSync.ts`** — avisa os outros separadores quando a sessão muda aqui.
- **`onboardingLock.ts`** — a marca de "onboarding a decorrer neste browser",
  com dono e batimento, para dois separadores não o fazerem em paralelo.
- **`intentionalLogout.ts`** — a marca que impede o aviso do browser quando a
  saída parte do aluno.
- **`loginTransition.ts`** — a marca da janela entre um login aceite e a
  navegação que se lhe segue, para a guarda das rotas públicas não
  redireccionar por cima da página de autenticação.
- **`chatModeration.ts`** — o histórico enviado ao modelo, sem o que ficou fora
  de registo, e o evento do bloqueio do free talk.

## Browser

- **`scrollInContainer.ts`** — leva um elemento à vista mexendo só no contentor
  com scroll mais próximo, e nunca com `scrollIntoView`.
- **`urlChange.ts`** — o evento que avisa de uma mudança de URL feita fora do
  React Router, para o título do separador a acompanhar.
- **`inProgressRoute.ts`** — as rotas onde o browser avisa antes de sair.

## Os três que usam React

Apesar do resto da pasta, estes três importam de `react`:

- **`audioBus.ts`** — garante um só áudio a tocar de cada vez na app; expõe
  `useExclusiveAudio`.
- **`historyBuffer.ts`** — enche o histórico do browser para o botão back não
  sair da página; expõe `useBackBlocked`.
- **`speechVoice.ts`** — o contexto (`createContext`) com a voz que as fichas
  de conteúdo usam para ler palavras em voz alta.

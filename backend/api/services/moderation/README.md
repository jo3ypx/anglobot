# services/moderation

Linguagem ofensiva e outra língua nas conversas (free talk, lições, aula do
Practice). Decide o código, nunca o modelo; a mensagem ofensiva não chega ao
modelo.

- `wordlists.py` — listas em inglês, português e espanhol: palavrões,
  falta de respeito, insultos (só contam dirigidos a alguém), marcas de quem é
  o alvo e palavras inofensivas parecidas. Para acrescentar uma palavra: pô-la
  na lista, na forma normalizada, e juntar um caso a `tests/services/test_moderation.py`.
- `offensive.py` — `find_offence(text)`: `Offence(kind, match)` ou None;
  tipos `profanity`, `disrespect`, `insult`, `meaning_question`.
- `strikes.py` — `moderate_chat` (avisos por conta nas últimas 24 horas,
  bloqueio de 1 hora à 3.ª, em `FreeTalkModeration`), `chat_blocked_until` e
  `assert_chat_not_blocked`.

  A contagem é **da conta e não da conversa**: uma ofensa escrita num step do
  roadmap, outra numa aula do Practice e outra no free talk são três ofensas, e
  a terceira bloqueia. O bloqueio fecha as conversas todas — quem conta e quem
  trava é sempre a camada que tem o utilizador (`services/chat/chat.py`,
  `services/lesson/script/service.py`, `services/practice/practice_bank.py`),
  porque o motor das lições corre sem base de dados e recebe o aviso já
  decidido.

  Um step perdido assim não se apaga: um step por concluir recomeça do
  princípio na abertura seguinte (a acção `begin`).
- `language.py` — `detect_language(text)`: "pt", "es" ou "en" (conservador).
- `hints.py` — `language_hint(text)`: a pista "Podes dizer: …" com a versão
  inglesa (`services/translation/translation.py:translate_to_english`).

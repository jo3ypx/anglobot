# `api/services/practice/`

Serviços do Practice: o banco de exercícios do workbook (correcção, aula com o bot, writing e parte oral).

- **`bank_grading.py`** — Correcção determinística de um exercício do banco, sem LLM: letra da opção (também no `matching`), resto da palavra depois das letras fixas (`hint` do `gap_verb_form`), palavra da caixa (também nas partes de caixa de um listening), frase montada (com as ordens alternativas), letras, frase corrigida (maiúsculas e pontuação contam), posição do excerto e texto escrito (com as formas aceites: também na key word transformation, na formação de palavras, nos gapped sentences e na parte de escrita de um listening). Duas fases: a 1.ª dá a pista sem a resposta nas perguntas que podem ser tentadas outra vez; a nova tentativa mostra tudo. Definições, transcrição, verbos de cada item e falantes de uma conversa só vêm quando nada fica por tentar.
- **`practice_bank.py`** — Os pedidos do banco: correcção com o registo da 1.ª tentativa (`LearningAttempt`), feedback do writing, turnos e fim da parte oral e do long turn (os mesmos endpoints, escolhidos pelo tipo do exercício), e a fala do bot na aula.
- **`saved_sections.py`** — As secções das fichas guardadas: guardar (idempotente; 404 se a secção não existir), listar (o conteúdo lido da ficha no momento, pela ordem da ficha) e retirar.
- **`lesson_turn.py`** — A fala do bot na aula de exercícios (abrir, responder a uma mensagem, fechar depois da correcção), montada só com o que o aluno já vê; nunca respostas, pistas nem transcrições.
- **`writing_feedback.py`** — Feedback formativo do `guided_writing`: o código mede palavras (e frases, quando o comprimento pedido é em frases), tópicos referidos e campos da ficha dada que aparecem no texto; o modelo só comenta os critérios, com citações confirmadas no texto do aluno.
- **`spoken_roleplay.py`** — Parte oral: a fala do bot em cada fase e o resumo do fim, contado pelo código a partir da transcrição.
- **`spoken_long_turn.py`** — Long turn do C2 (`spoken_long_turn`): a fala do bot como o outro candidato, em cada fase, a partir do que a fixture diz que ele faz (`BOT:`); e o resumo do fim, contado pelo código — tempo falado contra o pedido, ideias do cartão referidas no long turn (`idea_mentioned`), fases feitas, inteligibilidade — com a resposta possível do livro, que só chega aqui.

O formato das fixtures e a validação estão em `management/commands/load_practice_exercises.py`; o que chega ao browser, em `selectors/practice/practice_bank.py` (`content_for_learner`).

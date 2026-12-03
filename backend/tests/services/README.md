Testes de `api/services/`: as regras de negócio e a lógica de cálculo. Correm sem base de dados, excepto os assinalados com **(BD)**.

## Motor das lições

- `test_lesson_script.py` — o motor dos guiões (`services/lesson/script/`): países e nacionalidades, verificações dos momentos abertos, validação das fichas e dos guiões, a máquina de estados (avançar, corrigir, responder, perguntar, acções fora do momento, imagem, ouvir primeiro, parte oral e texto), o que o modal do fim do step lê, e os guiões reais do A1 nas duas edições.
- `test_lesson_dead_end.py` — nenhum step prende o aluno: percorre todos os guiões a responder sempre errado e exige que cada um chegue ao resumo.
- `test_step_completion.py` — a conclusão de um step decidida pelo servidor: os steps da unidade pela ordem das tabs e qual é o seguinte.
- `test_above_level.py` — a tabela de expressões acima do nível e o que ela muda num momento aberto.
- `test_intro_only_unit.py` — a unidade só com a Introduction, as fixtures que a marcam e as duas feature flags de demonstração.
- `test_lesson_attempts.py` — **(BD)** as tentativas gravadas quando um step de lição é concluído.

## Conteúdo das lições, por nível

- `test_lesson_vocabulary_b1_b2.py`, `test_lesson_grammar_b1_b2.py`, `test_lesson_reading_b1_b2.py`, `test_lesson_listening_b1_b2.py`, `test_lesson_speaking_b1_b2.py`, `test_lesson_writing_b1_b2.py` — um ficheiro por step da Unit 1 do B1 e do B2: as decisões de conteúdo de cada step e os erros já encontrados nas fixtures. Lêem os ficheiros directamente.

## Vistoria das fixtures

- `test_fixture_review_a1_a2.py`, `test_fixture_review_b1_b2.py`, `test_fixture_review_c1_c2.py` — cada teste fixa um erro já encontrado no Practice, no Progress Check ou no exame desses níveis, e falha se ele voltar.
- `test_fixture_review_a1_b2_content.py` — vistoria de conteúdo das lições e do Practice do A1 ao B2: enunciados que dizem a verdade, pistas que pertencem à sua lacuna, respostas certas aceites pelo corrector e nada à volta do item que entregue a resposta.
- `test_image_alts.py` — as descrições das imagens das tarefas do exame e do Progress Check: o ficheiro de cada pasta de opção, validado, e a cobertura de todas as imagens de Speaking e de Writing.

## Banco de exercícios do Practice

- `test_practice_exercise_loader.py` — o formato `.txt` do banco: a leitura de cada tipo, a recusa de cada desvio ao formato, os campos de feedback obrigatórios por skill e a leitura dos ficheiros reais das duas edições.
- `test_practice_exercise_c1_formats.py` — os formatos acrescentados para o C1.
- `test_practice_exercise_c2_formats.py` — os formatos acrescentados para o C2.
- `test_practice_exercise_layouts.py` — o que reproduz a apresentação do livro: balões de fala, imagens, letras na lacuna, verbo do enunciado, ordens alternativas, falantes escondidos, cartas com parágrafos numerados, fichas pessoais e formatação do texto.
- `test_practice_bank_answer.py` — a correcção das respostas com os ficheiros reais de cada tipo, a correcção em duas fases e o serviço que a expõe.
- `test_practice_lesson_turn.py` — a fala do bot na aula de um exercício do banco: os factos do exercício no prompt, a proibição de corrigir, as fases da aula, o resultado contado pelo servidor e o modelo em baixo a não travar a aula.
- `test_practice_spoken_roleplay.py` — a parte oral do My Speaking: expressões-alvo encontradas na transcrição, fala do bot por fase e resumo do fim contado pelo código.
- `test_practice_writing_feedback.py` — o feedback do writing do Practice: contagem de palavras, tópicos referidos, critérios do nível, citações verificadas contra o texto do aluno, limite de pontos e falha do modelo.

## Avaliações

- `test_pronunciation.py` — o motor de pronúncia (`services/ai/engines/pronunciation.py`): a banda 0-5 derivada da confiança do Whisper, o recurso neutro quando a análise não corre, o porteiro sim/não da parte oral do Practice, e a leitura das gravações encriptadas para ficheiros temporários.
- `test_exam_scoring_helpers.py` — as funções puras da correcção do exame: variantes de resposta, leitura do JSON dos avaliadores, recurso do Long Turn, respostas do cliente em texto seguro e remoção das respostas certas do conteúdo enviado ao browser.
- `test_progress_check_eligibility.py` — quando é que o Progress Check de uma unidade pode começar.
- `test_progress_check_sentence_scoring.py` — o Writing exercício 1 do Progress Check: respostas alternativas na pontuação exacta e avaliação da reescrita de frases pelo modelo.
- `test_exam_speaking_parts.py` — os nomes das partes do Speaking que entram no prompt da avaliação, contra os `exercise_type` que o importador atribui a cada nível.
- `test_placement_engine.py` — o motor adaptativo do teste de nivelamento, e o que a resposta a meio do teste não leva.
- `test_irt_model.py` — o modelo psicométrico 3PL.
- `test_irt_to_cefr_mapping.py` — a conversão do resultado do modelo para um nível CEFR.
- `test_placement_privacy_and_cleanup.py` — **(BD)** a anonimização do registo de nivelamento e o comando de retenção de dados pessoais.

## Conversa, moderação e modelo

- `test_moderation.py` — o filtro de linguagem ofensiva, a detecção de língua e os avisos dentro de uma lição.
- `test_free_talk_moderation.py` — **(BD)** os avisos e o bloqueio de uma hora no free talk, por conta.
- `test_free_talk_suggestions.py` — as sugestões de resposta do free talk: validação da lista, coerência do prompt e chamada ao modelo.
- `test_reply_guards.py` — o modelo não escreve o exercício: as frases da fala que copiam o enunciado, as opções, a caixa ou o texto são retiradas.
- `test_ollama_client.py` — o cliente do modelo e a forma como a conversa e o diálogo do Speaking montam as mensagens, com o cliente simulado.

## Conta e segurança

- `test_password_validation.py` — o validador de carácter especial da password.
- `test_totp.py` — a geração e validação de códigos TOTP, com os vectores oficiais da RFC 6238.

## Progresso e perfil

- `test_progress_update.py` — **(BD)** o avanço pelo Progress Check e a gravação da voz do bot.
- `test_user_progress_kpis.py` — **(BD)** a sequência de dias, o relógio de estudo gravado e a sequência mostrada.
- `test_study_time.py` — as regras puras do relógio de estudo: fuso válido, dia local e segundos a somar por envio.
- `test_profile_kpis.py` — as contas dos KPIs do perfil que não precisam de base de dados.

## Palavra do dia

- `test_word_of_the_day.py` — **(BD)** a palavra do dia (`services/curriculum/dictionary.py`): a escolha no word bank por nível e variante, as duas APIs de dicionário conforme a variante, o recurso ao modelo quando a API não devolve nada, e a entrada única por (data, nível, variante).

## Traduções

- `test_translation.py` — as substituições para português europeu, a tradução para a língua do aluno, as frases feitas (incluindo as que mudam com a edição) e o filtro da tradução automática.

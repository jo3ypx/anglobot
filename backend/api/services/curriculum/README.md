# `api/services/curriculum/`

`dictionary.py` — o dicionário e a palavra do dia.

`us_spelling.py` — a lista de grafia britânica → americana, por palavra e nunca
por regras, que deixa o Free Dictionary servir de segunda fonte numa conta US.

`get_word_of_the_day(level, variant)` consulta primeiro `WordOfTheDayEntry` e
só escolhe uma palavra nova se ainda não houver entrada para o dia: todos os
alunos do mesmo nível e variante veem a mesma palavra, e recarregar a página
não a muda. O dia é o dia local do aluno (`UserProfile.timezone`).

`regenerate_word_of_the_day` substitui a entrada do dia. Só é chamado com a
feature flag `word_of_the_day_manual_refresh` ligada.

A palavra é escolhida do banco (`WordBankEntry`) para o nível e a variante. As
definições vêm dos dicionários externos — em US o Merriam-Webster e depois o
Free Dictionary passado à grafia americana, em UK o Free Dictionary — e só
quando nenhum responde é que o modelo as escreve. As frases de exemplo vêm do
modelo, menos a primeira, que é a do dicionário quando ele a traz.

Sem fonte nenhuma, a entrada sai marcada com origem `error` e **não é
guardada**: a leitura seguinte volta a tentar, em vez de prender a falha ao dia
inteiro. `WordOfTheDayEntry.failed_attempts` conta essas falhas e fica na linha
mesmo depois de uma tentativa correr bem, para se poderem ver no admin.

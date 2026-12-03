# `api/selectors/chat/`

`chat.py` — `user_interests_get(user=)`: os interesses do aluno, usados para
escolher os temas do free talk.

A conversa em si não é lida daqui: o free talk só existe no browser e a conversa
de uma lição está em `LessonStepSession.state`.

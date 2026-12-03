Testes dos endpoints, de ponta a ponta (pedido e resposta) pelo `APIClient`. Todos com base de dados real.

- `test_assessment_start.py` — o início do exame de nível e do Progress Check: uma falha a meio desfaz a sessão criada, um início repetido logo a seguir reaproveita a sessão e o exame em vez de aplicar o período de espera, e fora dessa janela o período de espera é imposto.
- `test_auth.py` — o fluxo de autenticação completo: registo, verificação de email, login, tokens, reposição de password e bloqueio por tentativas; e as regras do perfil no `PATCH /me/`, `/check-username/` e `/set-username/` — username ocupado ou com caracteres inválidos recusado pelo código, gravado em minúsculas, o próprio não conta como ocupação, variante e língua da interface fora da lista recusadas.
- `test_error_codes.py` — o formato das respostas de erro (`{message, code, extra}`) e os códigos que o browser usa para escolher o texto a mostrar, incluindo os códigos de validação por campo.
- `test_lesson_script_api.py` — `POST /api/lesson/script/`: abrir, retomar, avançar, perguntar ao bot, a acção fora do momento (409), a gravação optimista (409 sem escrever por cima) e o step sem guião (404).
- `test_lesson_script_progress_api.py` — um step concluído não se altera, concluir um step desbloqueia o Practice da unidade e o tema do *Suggested for you*, a exportação de dados leva a conversa de cada step, o Progress Check de uma unidade em construção não começa, o exame de um nível sem exercícios não começa, e as palavras guardadas da Word of the Day.
- `test_moderation_and_content_access_api.py` — o bloqueio do free talk visto pelo endpoint da conversa, e o acesso ao conteúdo de um step e à lista do Practice só depois de a unidade estar disponível.
- `test_personal_data.py` — apagar a conta (incluindo os ficheiros em storage, não só as linhas da base de dados) e exportar os dados.
- `test_reading_recording.py` — a gravação do aluno a ler o texto do Reading: gravar, gravar de novo (substitui o ficheiro e mantém o id), ouvir, apagar (linha e ficheiro) e a resposta JSON 500 de uma excepção não tratada.
- `test_saved_sections_and_study_time_api.py` — as secções guardadas (`/api/practice/saved-sections/`) e o relógio de estudo (`/api/progress/study-ping/`).
- `test_two_factor.py` — o 2FA por TOTP: activação, desactivação, códigos de recuperação e o login em dois passos.

# `api/selectors/account/`

`auth.py` — leitura da conta e do perfil.

| Função | O que devolve |
|---|---|
| `user_get_by_email(email=)` | A conta com este email, ignorando maiúsculas; `None` se não existir. |
| `user_get_by_id(user_id=)` | A conta com esta chave primária; `None` se não existir. |
| `username_is_taken(username=, exclude_user_id=)` | Se o username já está ocupado, ignorando maiúsculas. `exclude_user_id` deixa o aluno manter o seu. |
| `profile_response_build(profile=, request=)` | O perfil devolvido pelos endpoints de conta. |

`profile_response_build` junta aos campos de `UserProfileSerializer` o URL
absoluto do avatar, a variante activa e, a partir do `UserProgress` dessa
variante, o nível actual, as lições concluídas (em lista e em detalhe por
step), a sequência de dias e o total de palavras. Sem progresso criado, devolve
os mesmos campos com os valores por omissão.

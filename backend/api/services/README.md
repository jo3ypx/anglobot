# `api/services/`

Escrita e regras de negócio, uma pasta por domínio. As views chamam daqui; os
selectors só lêem.

| Pasta | O que contém |
|---|---|
| `account/` | Registo, verificação de email, password, tokens e cookies de sessão, 2FA, perfil, hCaptcha, email, RGPD e relatos de problema. |
| `ai/` | Tudo o que fala com o modelo: `config/` (prompts e parâmetros por tipo de chamada), `engines/` (Ollama, Whisper, pronúncia, avaliação de escrita e de fala, feedback por padrão) e `reply_guards.py`. |
| `chat/` | A conversa: resposta do bot, sugestões de resposta e temas do free talk, transcrição de voz. |
| `curriculum/` | Dicionário e palavra do dia. |
| `exam/` | Exame de nível: início, correcção por módulo, Speaking, abandono e resultado final. |
| `lesson/` | O motor das lições (`script/`) e o contexto de um step. |
| `moderation/` | Linguagem ofensiva e mudança de língua nas conversas. |
| `placement/` | Teste de nivelamento: sessão em cache, motor adaptativo e modelo IRT. |
| `practice/` | Banco de exercícios: correcção, aula com o bot, feedback de escrita e partes orais. |
| `progress_check/` | Progress Check, com a mesma forma do exame de nível. |
| `translation/`, `tts/` | Tradução offline e síntese de fala. |
| `user/` | Progresso, tempo de estudo, gravações, palavras guardadas e tentativas. |

## Convenções

- Argumentos só por nome (`*`), como no resto do projecto.
- As falhas de negócio são `ApplicationError` com um código estável; as views
  não as apanham.
- **O código decide, o modelo fala.** A correcção de exercícios, a moderação, a
  contagem de palavras e a conclusão de um step são deterministas; o modelo
  produz texto e nunca decide se uma resposta está certa nem se um step
  terminou.
- Uma falha do modelo não deve parar o aluno: as funções que lhe pedem texto
  devolvem vazio ou um valor de recurso, e registam o erro.

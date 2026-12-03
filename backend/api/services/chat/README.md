# `api/services/chat/`

`chat.py` — a conversa do aluno com o bot.

| Função | O que faz |
|---|---|
| `chat_respond` | A resposta do bot a uma mensagem: modera, monta o contexto e chama o modelo. |
| `free_talk_suggested_replies_generate` | Três sugestões de resposta para o aluno. |
| `free_talk_topics_generate` | Temas de conversa, a partir dos interesses do aluno. |
| `chat_transcribe_audio` | Transcrição do áudio da caixa de mensagem. |

As lições não passam por aqui: o turno de uma lição é
`services/lesson/script/`.

## Moderação primeiro

Uma mensagem ofensiva é detectada pelo código (`services/moderation/`) e
**não chega ao modelo**. No free talk bloqueado, o pedido é recusado com 403
`free_talk_blocked`, também na abertura da conversa.

## Sugestões de resposta

A especificação vive toda no prompt de sistema
(`ai/config/llm_config.py`); a instrução enviada leva apenas os dados. A última
fala do bot vai citada como string JSON — vem do modelo, mas quem a provoca é o
aluno, por isso é uma porta para o pedido, e o JSON escapa aspas e mudanças de
linha.

O histórico vai cortado às últimas `SUGGESTIONS_HISTORY_TURNS` (6) mensagens.
O que volta é validado e há uma segunda tentativa; falhando as duas, a lista vem
**vazia**. Não há frases de recurso: uma sugestão que serve para qualquer
conversa não serve para nenhuma.

# `api/services/ai/`

Tudo o que fala com o modelo de linguagem. Nenhuma decisão de correcção vive
aqui: o modelo produz texto, o código é que decide.

## `config/`

| Ficheiro | O que define |
|---|---|
| `llm_config.py` | Parâmetros e prompt de sistema por tipo de chamada (`resolve_ai_config`). É a fonte única de cada especificação: uma regra escrita aqui não deve ser repetida na instrução enviada. |
| `free_talk_prompts.py` | Prompt de sistema do free talk, com a persona e a ortografia da variante. |
| `assessment_prompts.py` | Mensagens de abertura, regras e transição do exame e do Progress Check. O Progress Check usa um step próprio, com tom formativo, e nunca fala de certificação. |
| `cefr_topics.py` | Temas e conteúdos por nível CEFR. |
| `variant_helpers.py` | Nome da variante e instrução de ortografia para os prompts. |

## `engines/`

| Ficheiro | O que faz |
|---|---|
| `ollama_client.py` | Cliente do Ollama, com o despacho por tipo de chamada. |
| `speech_to_text.py` | Transcrição com Whisper; o modelo é carregado uma vez e partilhado. |
| `pronunciation.py` | Inteligibilidade da fala, a partir da confiança do Whisper. **Não é análise fonética**, e os limiares não estão calibrados contra avaliações humanas. |
| `speaking_generation.py`, `speaking_scoring.py` | Geração e avaliação das tarefas de Speaking. |
| `writing_scoring.py`, `sentence_rewrite_scoring.py` | Avaliação de escrita e de reescrita de frases. |
| `pattern_feedback.py` | Feedback por padrão temático de erro, usado nos módulos do exame e do Progress Check. Nunca devolve a correcção pergunta a pergunta. |

## `reply_guards.py`

Impede que uma resposta do modelo devolva ao aluno aquilo que ele tem de
produzir: compara grupos de palavras seguidas com o texto do exercício e com os
enunciados das perguntas.

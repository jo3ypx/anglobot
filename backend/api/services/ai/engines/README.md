# `api/services/ai/engines/`

Os motores propriamente ditos: o que corre modelos e devolve texto ou notas.

| Ficheiro | O que faz |
|---|---|
| `ollama_client.py` | Fala com o Ollama local. Despacha o prompt de sistema e os parâmetros por tipo de chamada (`ai/config/llm_config.py`). |
| `speech_to_text.py` | Transcrição com Whisper. O modelo é carregado uma vez e guardado em cache ao nível do módulo, e a análise de pronúncia usa a mesma instância. |
| `pronunciation.py` | Inteligibilidade da fala. |
| `speaking_generation.py` | Fala do bot nas tarefas de Speaking. |
| `speaking_scoring.py` | Avaliação do Speaking, por critérios e por nível. |
| `writing_scoring.py` | Avaliação da escrita, por critérios e por nível. |
| `sentence_rewrite_scoring.py` | Avaliação frase a frase da reescrita do Progress Check. |
| `pattern_feedback.py` | Feedback por padrão temático de erro. |

## Sobre `pronunciation.py`

Não faz análise fonética. Usa como indicador a confiança do Whisper na
transcrição (`avg_logprob` e a taxa de não-fala por segmento), que sobe com
fala clara e desce com articulação pouco clara — mas também com ruído e com
sotaque.

Os limiares das bandas são os valores típicos usados pela comunidade do
Whisper e **não estão calibrados** contra gravações reais com notas de
avaliador humano.

As gravações estão encriptadas em repouso e o Whisper precisa de um caminho de
ficheiro: cada uma é decifrada para um ficheiro temporário, analisada, e o
temporário é apagado a seguir. O áudio em claro nunca é escrito na pasta de
armazenamento.

O argumento `recordings_root` separa as raízes do exame
("exam_recordings") e do Progress Check ("progress_check_recordings"): as duas
tabelas de sessão têm chaves primárias independentes, e com uma raiz só um id
podia coincidir e ir buscar o áudio da sessão errada.

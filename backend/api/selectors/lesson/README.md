# `api/selectors/lesson/`

`step_content.py` — o conteúdo que o modal de um step concluído mostra
(`GET /api/lesson/step-content/`), em três zonas:

| Zona | Conteúdo |
|---|---|
| `sections` | **Material de estudo**: cartões, regras, tabelas, o texto do reading e as transcrições do listening, pela ordem da lição (`services/lesson/script/derived.py:step_content_sections`). Sem imagens de contexto. |
| `writing` | **O que escreveste**: o texto entregue no `guided_writing` e o feedback, lidos da sessão do step. |
| — | **As tuas gravações** não vêm daqui: o modal pede-as ao endpoint das gravações. |

O conteúdo só é devolvido depois de o step estar concluído, e nunca leva
respostas.

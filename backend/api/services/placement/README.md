# `api/services/placement/`

Teste de nivelamento adaptativo.

| Ficheiro | O que faz |
|---|---|
| `irt_model.py` | Modelo de resposta ao item de três parâmetros: probabilidade de acerto, informação do item, estimativa da capacidade (θ) e erro-padrão (SEM). |
| `irt_to_cefr_mapping.py` | A ponte entre a escala do modelo e os níveis CEFR: as fronteiras da escala e o nível que corresponde a uma capacidade estimada. |
| `placement_engine.py` | O motor: escolhe a pergunta seguinte pela informação que ela dá em θ, decide quando parar e converte θ em nível CEFR. Também monta o que é enviado ao browser (`serialise_question`). |
| `placement_session.py` | A sessão: guardar, ler e apagar da cache, começar, responder, tempo esgotado e abandonar. |

## A sessão vive em cache

Não há modelo de sessão: o estado é guardado em cache com um UUID próprio e um
prazo de duas horas. Por isso `session_id` é aqui **uma string**, ao contrário
do exame e do Progress Check.

Abandonar é idempotente: uma sessão já expirada ou já terminada não é erro.

## Anonimato

Só o resultado final é persistido, em `PlacementAttempt`, e esse modelo **não
tem campo de utilizador**. Uma tentativa abandonada não deixa registo nenhum. É
também por isso que o teste de nivelamento não entra na exportação de dados
pessoais.

O cálculo é sempre feito no servidor; os parâmetros IRT enviados ao browser são
só informativos.

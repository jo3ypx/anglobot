# `api/views/curriculum/`

`roadmap.py`:

| Rota | O que devolve |
|---|---|
| `GET /api/roadmap/` | Os níveis até ao desbloqueado, com as unidades, o estado de cada uma, a posição actual do aluno e os recursos já vistos. Nível inexistente: 404 `level_not_found`. |
| `GET /api/roadmap/unit/<unit_id>/` | Detalhe de uma unidade. Unidade inexistente: 404 `unit_not_found`. |
| `GET /api/roadmap/unit/<unit_id>/step/<step>/` | Conteúdo de um step da unidade. |

O estado de cada unidade (`current`, `completed`, `locked`) é calculado pelo
selector e passado aos serializers no contexto. Uma unidade que não conste desse
contexto fica **fechada**, nunca aberta.

# `api/selectors/curriculum/`

`curriculum.py` — leitura do roadmap e das unidades.

- `roadmap_get` monta o roadmap até ao nível desbloqueado
  (`UserProgress.current_roadmap_level`), com o estado de cada unidade
  (`current`, `completed`, `locked`) passado aos serializers pelo contexto.
- `unit_get_first_for_level` e `unit_get_detail` procuram a unidade.
- `unit_under_construction` diz se a unidade ainda não tem conteúdo carregado
  para a variante pedida; aceita a lista de unidades com Progress Check, para
  não fazer uma consulta por unidade.
- `unit_is_intro_only` reconhece a marca `"intro_only"` do `_unit.json`: a
  unidade tem só o step de introdução, não tem Progress Check e fica concluída
  quando esse step é concluído.

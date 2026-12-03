"""
config/settings/feature_flags.py

Trinco mestre para o feature flag "exam_guard_disabled" (ver
api/models/system/feature_flag.py e a conversa "configuração
dev/produção" para o raciocínio completo).

EXAM_GUARD_TOGGLE_ALLOWED=False por omissão — segredo por omissão,
como o resto do projecto (env_bool com default False). NUNCA definir
esta variável no ambiente de produção real (onde alunos a sério fazem
exames a sério) — só em staging/demo, onde precisas de tirar
screenshots de debug. Isto é intencionalmente uma variável de ambiente
(exige acesso à plataforma de hosting para mudar), não um valor na base
de dados (que só exigiria login de Admin) — a proteção real está em
esta ficar sempre False num ambiente que ninguém se lembrou de "voltar
a apertar".

Mesmo com EXAM_GUARD_TOGGLE_ALLOWED=True, o flag em si (na BD, via
Django Admin) continua desligado por omissão — são duas condições
independentes, as DUAS têm de ser verdadeiras para o guard ficar
desligado. Ver api/selectors/system/feature_flags.py:get_feature_flags,
que combina os dois.
"""
from __future__ import annotations

from ..env import env_bool

# O trinco mestre. Desligado por omissão; com ele desligado, a flag na base
# de dados não tem efeito nenhum.
EXAM_GUARD_TOGGLE_ALLOWED = env_bool("EXAM_GUARD_TOGGLE_ALLOWED", False)

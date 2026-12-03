"""
api/core/option_rotation.py

A escolha da opção de um exercício com rotação garantida, usada pelo exame de
nível (models/exam/level_exam.py) e pelo Progress Check
(models/progress_check/progress_check_exam.py). Sem BD nem Django, testada à
parte em tests/core/test_option_rotation.py.

A garantia é esta: dentro de cada ciclo, cada opção da parte sai **uma vez**
antes de qualquer uma sair outra vez, e a opção da tentativa anterior nunca
sai duas vezes seguidas.

O ciclo é lido do histórico, da tentativa mais recente para a mais antiga: as
opções vistas desde o último ciclo completo são as que já saíram no ciclo
actual, e as restantes são as candidatas. Fechado o ciclo — todas vistas —,
começa um ciclo novo com todas as opções outra vez.

Uma parte com uma opção só repete-a sempre: não há por onde rodar.
"""
from __future__ import annotations

import random


def options_left_in_cycle(*, numbers: list[int], history: list[int]) -> list[int]:
    """
    As opções que ainda não saíram no ciclo actual.

    Args:
        numbers: as opções que a parte tem hoje.
        history: as opções já mostradas nesta parte, da **mais recente para a
            mais antiga**. Opções que já não existem em `numbers` são ignoradas:
            uma opção desactivada não gasta lugar no ciclo.

    Returns:
        As opções por sair no ciclo actual; todas elas quando o ciclo anterior
        fechou ou quando não há histórico.
    """
    pool = list(numbers)
    if not pool:
        return []

    # O histórico é percorrido do mais antigo para o mais recente, fechando um
    # ciclo sempre que todas as opções tiverem saído. O que fica em `seen` no
    # fim é o ciclo actual, ainda a meio.
    seen: set[int] = set()
    for number in reversed(history):
        if number not in pool:
            continue
        seen.add(number)
        if len(seen) == len(pool):
            seen = set()

    return [number for number in pool if number not in seen] or pool


def pick_option(*, numbers: list[int], history: list[int]) -> int | None:
    """
    A opção a mostrar a seguir, sorteada entre as que faltam no ciclo actual.

    A opção da tentativa anterior é descartada sempre que sobre outra, o que
    impede duas tentativas seguidas com a mesma opção mesmo no primeiro sorteio
    de um ciclo novo.

    Args:
        numbers: as opções que a parte tem hoje.
        history: as opções já mostradas nesta parte, da mais recente para a
            mais antiga.

    Returns:
        O número da opção, ou None se a parte não tiver opções.
    """
    available = options_left_in_cycle(numbers=numbers, history=history)
    if not available:
        return None

    last_seen = next((number for number in history if number in numbers), None)
    if last_seen is not None and len(available) > 1:
        without_last = [number for number in available if number != last_seen]
        if without_last:
            available = without_last

    return random.choice(available)

"""
Comando de gestão: simulate_placement

Simula o teste de nivelamento com candidatos sintéticos para verificar se o
algoritmo adaptativo (services/placement/placement_engine.py) classifica
cada perfil no nível esperado.

Cada perfil de SIMULATED_PROFILES é a probabilidade de o candidato acertar
uma pergunta de cada nível. Em cada simulação, o candidato responde às
perguntas escolhidas pelo motor até ao fim do teste; o resultado é a
distribuição dos níveis finais e a percentagem classificada no nível do
perfil.

Usa só perguntas activas da BD (load_placement_questions).

Uso:
    python manage.py simulate_placement
    python manage.py simulate_placement --profile B1 --runs 500
"""
from __future__ import annotations

import random
from collections import Counter

from django.core.management.base import BaseCommand, CommandError

# Níveis CEFR, por ordem.
CEFR_ORDER = ["A1", "A2", "B1", "B2", "C1", "C2"]

# Perfil → nível da pergunta → probabilidade de resposta certa.
SIMULATED_PROFILES: dict[str, dict[str, float]] = {
    "A1": {"A1": 0.80, "A2": 0.45, "B1": 0.20, "B2": 0.10, "C1": 0.05, "C2": 0.02},
    "A2": {"A1": 0.90, "A2": 0.75, "B1": 0.45, "B2": 0.20, "C1": 0.08, "C2": 0.03},
    "B1": {"A1": 0.92, "A2": 0.78, "B1": 0.60, "B2": 0.25, "C1": 0.05, "C2": 0.01},
    "B2": {"A1": 0.98, "A2": 0.95, "B1": 0.85, "B2": 0.70, "C1": 0.45, "C2": 0.20},
    "C1": {"A1": 0.99, "A2": 0.97, "B1": 0.92, "B2": 0.82, "C1": 0.70, "C2": 0.45},
    "C2": {"A1": 0.99, "A2": 0.98, "B1": 0.95, "B2": 0.90, "C1": 0.85, "C2": 0.75},
}

# Largura, em caracteres, da barra de distribuição de cada nível.
BAR_WIDTH = 40


def _correct_answer_for(question) -> str:
    """Primeira resposta aceite de correct_answer (as respostas vêm separadas por "|")."""
    return str(question.correct_answer).split("|")[0].strip()


def _wrong_answer_for(question) -> str:
    """
    Letra de uma opção errada.

    Uma opção é certa se a letra ou o texto coincidir com alguma das respostas
    aceites. Se todas forem certas, devolve um valor que não é opção nenhuma.
    """
    accepted = {a.strip().upper() for a in str(question.correct_answer).split("|") if a.strip()}
    for letter, text in question.options_as_dict().items():
        if letter.upper() not in accepted and str(text).strip().upper() not in accepted:
            return letter
    return "__wrong__"


def _run_once(questions: list, profile: dict[str, float]) -> str | None:
    """
    Um teste completo de um candidato do perfil dado.

    Returns:
        O nível estimado no fim, ou None se o motor não devolver pergunta.
    """
    from api.services.placement.placement_engine import start_placement, submit_placement_answer

    state, question_data = start_placement(questions)
    if not question_data:
        return None
    by_id = {q.id: q for q in questions}
    current = by_id[question_data["id"]]

    while not state.completed:
        answer = _correct_answer_for(current) if random.random() < profile.get(current.level, 0.0) else _wrong_answer_for(current)
        result = submit_placement_answer(state, current, answer, questions)
        if result.get("completed"):
            return result.get("estimated_level")
        next_question = result.get("next_question")
        if not next_question:
            return None
        current = by_id[next_question["id"]]
    return state.estimated_level


class Command(BaseCommand):
    """
    Corre o algoritmo adaptativo do teste de nivelamento contra perfis de
    candidato sintéticos e compara o nível obtido com o esperado.
    """
    help = "Simula o teste de nivelamento com perfis sintéticos para validar o algoritmo"

    def add_arguments(self, parser):
        """--profile (um perfil; por omissão todos) e --runs."""
        parser.add_argument("--profile", choices=list(SIMULATED_PROFILES), default=None, help="Simular só este perfil")
        parser.add_argument("--runs", type=int, default=200, help="Simulações por perfil (default: 200)")

    def handle(self, *args, **options):
        """Corre as simulações e imprime, por perfil, a precisão e a distribuição de níveis."""
        from api.models import PlacementQuestion

        if options["runs"] < 1:
            raise CommandError("--runs tem de ser pelo menos 1")
        questions = list(PlacementQuestion.objects.filter(active=True))
        if not questions:
            raise CommandError("Nenhuma pergunta de placement activa — corre load_placement_questions.")
        self.stdout.write(f"{len(questions)} pergunta(s) activas.")

        for profile_name in [options["profile"]] if options["profile"] else list(SIMULATED_PROFILES):
            results = Counter(
                level for _ in range(options["runs"])
                if (level := _run_once(questions, SIMULATED_PROFILES[profile_name])) is not None
            )
            completed = sum(results.values())
            accuracy = results.get(profile_name, 0) / completed * 100 if completed else 0
            self.stdout.write(f"\nPerfil {profile_name} ({completed}/{options['runs']} concluídas) — precisão {accuracy:.1f}%")
            for level in CEFR_ORDER:
                count = results.get(level, 0)
                marker = " ← alvo" if level == profile_name else ""
                self.stdout.write(f"  {level}  {'█' * int(count / max(completed, 1) * BAR_WIDTH)} {count}{marker}")

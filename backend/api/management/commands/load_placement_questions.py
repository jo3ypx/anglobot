"""
Comando de gestão: load_placement_questions

Importa o banco de perguntas do teste de nivelamento (PlacementQuestion) a
partir de ficheiros placement_<nível>.json. O formato de cada ficheiro está
descrito em api/fixtures/onboarding/placement/PLACEMENT_JSON_SCHEMA.md.

Identidade de cada pergunta entre importações: (level, pk do ficheiro),
gravado em PlacementQuestion.level/source_pk. O pk só é único dentro de um
nível — ficheiros de níveis diferentes podem usar os mesmos números.
Perguntas sem pk são identificadas por (level, prompt).

Uma pergunta que já exista na BD com o mesmo nível e prompt mas sem
source_pk (importada antes de o campo existir) é reaproveitada e passa a
ter o source_pk do ficheiro, em vez de ser duplicada.

Todos os ficheiros são validados antes de gravar. Se houver qualquer erro,
nada é importado e o comando lista os erros. A gravação corre numa única
transacção.

Uso:
    python manage.py load_placement_questions
    python manage.py load_placement_questions api/fixtures/onboarding/placement/placement_b1.json
    python manage.py load_placement_questions --deactivate-missing
    python manage.py load_placement_questions --dry-run

--deactivate-missing marca active=False nas perguntas dos níveis
importados que não constam dos ficheiros. Perguntas de outros níveis não
são tocadas.
"""
from __future__ import annotations

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

# Pasta usada quando o comando é chamado sem caminho.
DEFAULT_PATH = Path(settings.BASE_DIR) / "api" / "fixtures" / "onboarding" / "placement"

# Valores válidos de "level".
LEVELS = {"A1", "A2", "B1", "B2", "C1", "C2"}

# Campos obrigatórios em cada pergunta.
REQUIRED_FIELDS = ("level", "skill", "prompt", "correct_answer", "difficulty")


class Command(BaseCommand):
    """
    Carrega as PlacementQuestion dos ficheiros JSON por nível, criando ou
    actualizando cada pergunta pela sua identidade.
    """
    help = "Importa o banco de perguntas do teste de nivelamento a partir de ficheiros JSON"

    def add_arguments(self, parser):
        """Caminho opcional (ficheiro ou pasta) e opções --deactivate-missing/--dry-run."""
        parser.add_argument(
            "path", nargs="?", default=str(DEFAULT_PATH),
            help=f"Ficheiro JSON ou pasta com vários (default: {DEFAULT_PATH})",
        )
        parser.add_argument(
            "--deactivate-missing", action="store_true",
            help="Desactiva as perguntas dos níveis importados que não estão nos ficheiros",
        )
        parser.add_argument("--dry-run", action="store_true", help="Valida e mostra totais, sem gravar")

    def handle(self, *args, **options):
        """
        Lê e valida todos os ficheiros, e só depois grava tudo numa
        transacção. Qualquer erro de validação cancela a importação.
        """
        from api.models import PlacementQuestion

        path = Path(options["path"])
        if not path.exists():
            raise CommandError(f"Caminho não encontrado: {path}")
        json_files = sorted(path.glob("*.json")) if path.is_dir() else [path]
        if not json_files:
            raise CommandError(f"Nenhum ficheiro .json em {path}")

        valid_skills = {key for key, _ in PlacementQuestion.SKILL_CHOICES}
        valid_types = {key for key, _ in PlacementQuestion.QUESTION_TYPE_CHOICES}

        items: list[dict] = []
        problems: list[str] = []
        seen_keys: set[tuple] = set()
        for json_file in json_files:
            file_items, file_problems = self._read_file(json_file, valid_skills, valid_types)
            problems += file_problems
            for item in file_items:
                key = (item["level"], item["source_pk"]) if item["source_pk"] is not None else (item["level"], item["prompt"])
                if key in seen_keys:
                    problems.append(f"{json_file.name}: pergunta duplicada {key}")
                seen_keys.add(key)
                items.append(item)

        if problems:
            for problem in problems:
                self.stderr.write(self.style.ERROR(f"  {problem}"))
            raise CommandError(f"{len(problems)} erro(s) de validação — nada foi importado.")

        levels = sorted({item["level"] for item in items})
        if options["dry_run"]:
            self.stdout.write(self.style.SUCCESS(
                f"[dry-run] {len(items)} pergunta(s) válidas em {len(json_files)} ficheiro(s), níveis: {', '.join(levels)}"
            ))
            return

        created = updated = deactivated = 0
        imported_ids: list[int] = []
        with transaction.atomic():
            for item in items:
                question = self._find_existing(PlacementQuestion, item)
                if question is None:
                    question = PlacementQuestion.objects.create(**item)
                    created += 1
                else:
                    for field, value in item.items():
                        setattr(question, field, value)
                    question.save()
                    updated += 1
                imported_ids.append(question.id)

            if options["deactivate_missing"]:
                deactivated = (
                    PlacementQuestion.objects.filter(level__in=levels, active=True)
                    .exclude(id__in=imported_ids)
                    .update(active=False)
                )

        self.stdout.write(self.style.SUCCESS(
            f"Perguntas de placement: {created} criadas, {updated} actualizadas, {deactivated} desactivadas "
            f"({', '.join(levels)})."
        ))

    @staticmethod
    def _find_existing(model, item: dict):
        """
        Pergunta da BD que corresponde a um item do ficheiro, ou None.

        Com pk: procura (level, source_pk); sem resultado, reaproveita uma
        pergunta do mesmo nível e prompt ainda sem source_pk. Sem pk:
        procura (level, prompt) entre as perguntas sem source_pk.
        """
        if item["source_pk"] is not None:
            match = model.objects.filter(level=item["level"], source_pk=item["source_pk"]).first()
            if match:
                return match
        return model.objects.filter(level=item["level"], prompt=item["prompt"], source_pk__isnull=True).first()

    def _read_file(self, json_file: Path, valid_skills: set[str], valid_types: set[str]) -> tuple[list[dict], list[str]]:
        """
        Lê um ficheiro e converte cada pergunta nos campos de PlacementQuestion.

        Args:
            json_file:    ficheiro a ler.
            valid_skills: valores aceites em "skill".
            valid_types:  valores aceites em "question_type".

        Returns:
            (itens prontos a gravar, mensagens de erro). Um item com erros
            não é incluído.
        """
        try:
            raw = json.loads(json_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return [], [f"{json_file.name}: erro a ler: {exc}"]
        if not isinstance(raw, dict) or not isinstance(raw.get("questions"), list):
            return [], [f'{json_file.name}: tem de ser um objecto com a lista "questions"']

        version = str(raw.get("version") or "")
        items: list[dict] = []
        problems: list[str] = []
        for index, question in enumerate(raw["questions"], start=1):
            label = f"{json_file.name} pergunta {question.get('pk', f'#{index}') if isinstance(question, dict) else f'#{index}'}"
            item, item_problems = self._convert_question(question, version, valid_skills, valid_types)
            problems += [f"{label}: {p}" for p in item_problems]
            if item is not None:
                items.append(item)
        return items, problems

    @staticmethod
    def _convert_question(question, version: str, valid_skills: set[str], valid_types: set[str]) -> tuple[dict | None, list[str]]:
        """
        Valida uma pergunta e devolve os campos de PlacementQuestion.

        Regras: campos de REQUIRED_FIELDS presentes; level, skill e
        question_type válidos; difficulty, irt.discrimination e irt.guessing
        numéricos; pk inteiro não negativo quando existe; em
        multiple_choice, options não vazias e cada resposta de
        correct_answer (separadas por "|") igual a uma letra ou ao texto de
        uma opção.

        Returns:
            (campos, []) se for válida, ou (None, erros).
        """
        if not isinstance(question, dict):
            return None, ["tem de ser um objecto"]
        problems = [f'campo "{f}" em falta' for f in REQUIRED_FIELDS if question.get(f) in (None, "")]
        if problems:
            return None, problems

        level = str(question["level"]).upper()
        question_type = question.get("question_type", "multiple_choice")
        irt = question.get("irt") or {}
        adaptive = question.get("adaptive_metadata") or {}
        pk = question.get("pk")

        if level not in LEVELS:
            problems.append(f"level inválido: {question['level']!r}")
        if question["skill"] not in valid_skills:
            problems.append(f"skill inválida: {question['skill']!r}")
        if question_type not in valid_types:
            problems.append(f"question_type inválido: {question_type!r}")
        if pk is not None and (not isinstance(pk, int) or isinstance(pk, bool) or pk < 0):
            problems.append(f"pk tem de ser um inteiro não negativo: {pk!r}")

        numbers = {}
        for name, value in (
            ("difficulty", question["difficulty"]),
            ("discrimination", irt.get("discrimination", 1.0)),
            ("guessing", irt.get("guessing", 0.25)),
        ):
            try:
                numbers[name] = float(value)
            except (TypeError, ValueError):
                problems.append(f"{name} não é numérico: {value!r}")

        options = question.get("options", [])
        if question_type == "multiple_choice":
            option_map = (
                options if isinstance(options, dict)
                else {chr(ord("A") + i): text for i, text in enumerate(options)} if isinstance(options, list)
                else {}
            )
            if not option_map:
                problems.append("options vazias ou com formato inválido")
            else:
                accepted = [a.strip() for a in str(question["correct_answer"]).split("|") if a.strip()]
                valid_answers = {key.upper() for key in option_map} | {str(text).strip() for text in option_map.values()}
                invalid = [a for a in accepted if a.upper() not in valid_answers and a not in valid_answers]
                if not accepted or invalid:
                    problems.append(f"correct_answer não corresponde a nenhuma opção: {question['correct_answer']!r}")

        if problems:
            return None, problems

        return {
            "level": level,
            "skill": question["skill"],
            "question_type": question_type,
            "prompt": question["prompt"],
            "options": options,
            "correct_answer": question["correct_answer"],
            "explanation": question.get("explanation", ""),
            "difficulty": numbers["difficulty"],
            "discrimination": numbers["discrimination"],
            "guessing": numbers["guessing"],
            "anchor_item": bool(adaptive.get("anchor_item", False)),
            "overlap_band": adaptive.get("overlap_band", ""),
            "active": bool(question.get("active", True)),
            "content_group": question.get("content_group") or f"{level.lower()}_{question['skill']}_{pk if pk is not None else ''}",
            "topic": question.get("topic") or question["skill"],
            "source_version": version,
            "source_pk": pk,
        }, []

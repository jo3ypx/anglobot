"""
Comando de gestão: load_lessons

Importa o conteúdo das lições (LessonStepContent) a partir dos ficheiros
JSON em api/fixtures/dashboard/roadmap/lesson/, e cria as CurriculumLevel e
CurriculumUnit que ainda não existam.

Estrutura de pastas:

    lesson/<NÍVEL>/<variante>/unit_<N>/_unit.json          metadados da unidade
    lesson/<NÍVEL>/<variante>/unit_<N>/<step>.json         conteúdo de um step
    lesson/<NÍVEL>/<variante>/unit_<N>/<step>/<media>      media desse step
    lesson/<NÍVEL>/<variante>/unit_<N>/_sheets/<skill>.json fichas de conteúdo

_unit.json:
    {
      "unit": "A1_U1",          obrigatório — CurriculumUnit.code
      "unitTitle": "Hello!",    título ao criar a unidade (default: o código)
      "intro_only": true,       opcional: unidade só com a Introduction
      "topic": "...",           tópico ao criar a unidade
      "cefr": "A1",             opcional; se existir tem de coincidir com a pasta
      "variant": "UK"           opcional; se existir tem de coincidir com a pasta
    }

Cada <step>.json é um guião do motor das lições ("engine": 2,
services/lesson/script/script_format.py): é validado, os cartões recebem a
secção da ficha que mostram e os exercícios (ficheiros .txt do Practice na
pasta do step, lidos pelo mesmo parser, load_practice_exercises) ficam
dentro do conteúdo. Um erro no guião conta como erro do step e o step não é
gravado. Depois, os valores das chaves de MEDIA_KEYS, em qualquer
profundidade, passam a ter o prefixo "<NÍVEL>/<variante>/unit_<N>/<step>/", o
caminho relativo a settings.ROADMAP_MEDIA_ROOTS["lesson"], e o guião é gravado
em LessonStepContent.content.

Um <step>.json sem "engine": 2 não é um guião do motor: é recusado (aviso,
contado à parte) e não entra na lista de steps da unidade.

As fichas (_sheets/<skill>.json, services/lesson/script/sheets.py) são
gravadas em ReferenceSheet, uma por unidade, variante e skill, antes dos
steps (os guiões usam-nas). Seguem as mesmas regras de --overwrite e --flush.

Uma unidade pode ter só alguns steps, ou nenhum. A lista dos guiões que
existem para a unidade, somando todas as variantes em disco, é gravada em
CurriculumUnit.data["steps"] pela ordem de CANONICAL_STEP_ORDER (vazia quando
não há nenhum); o roadmap usa-a para desenhar os cards. As restantes chaves de
CurriculumUnit.data são preservadas.

Uma unidade nova é criada com o nível da pasta e com order = N. Se já
existir uma unidade com o mesmo código noutro nível ou com outro order, ou
se o order já estiver ocupado por outra unidade, a pasta é reportada como
erro e não é importada.

Uso:
    python manage.py load_lessons
    python manage.py load_lessons --level A1 --variant us
    python manage.py load_lessons --level A1 --unit unit_1 --dry-run
    python manage.py load_lessons --overwrite
    python manage.py load_lessons --level B1 --unit unit_2 --flush

Por omissão, steps que já existem são saltados; --overwrite actualiza-os.
--flush apaga primeiro, sem confirmação, os LessonStepContent abrangidos
por --level/--variant/--unit (com confirmação: flush_lessons).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from api.models.lesson.lesson_content import LESSON_STEP_ORDER

# Raiz das fixtures das lições. Coincide com settings.ROADMAP_MEDIA_ROOTS["lesson"].
FIXTURES_DIR = Path(settings.BASE_DIR) / "api" / "fixtures" / "dashboard" / "roadmap" / "lesson"

# Nome do ficheiro de metadados em cada pasta de unidade.
UNIT_METADATA_FILENAME = "_unit.json"

# Pasta das fichas de conteúdo em cada pasta de unidade.
SHEETS_DIRNAME = "_sheets"

# Chaves cujo valor é um nome de ficheiro de media (string ou lista de
# strings) relativo à pasta do step.
MEDIA_KEYS = {"audioFile", "audioFiles", "introImageFile", "image", "images"}

# Posição de cada nível na progressão CEFR (CurriculumLevel.cefr_order).
CEFR_ORDER_MAP: dict[str, int] = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C1": 5, "C2": 6}

# Título de cada CurriculumLevel criado por este comando: o nome do nível
# nos manuais Empower (C2: Upstream Proficiency).
CEFR_LABEL_MAP: dict[str, str] = {
    "A1": "Starter",
    "A2": "Elementary",
    "B1": "Pre-intermediate",
    "B2": "Upper Intermediate",
    "C1": "Advanced",
    "C2": "Proficiency",
}

# Ordem pedagógica dos steps: a ordem canónica do servidor, importada e não
# copiada (api/models/lesson/lesson_content.py:LESSON_STEP_ORDER). Steps fora
# desta lista vão para o fim, por ordem alfabética.
CANONICAL_STEP_ORDER = LESSON_STEP_ORDER


def _order_steps(step_names: list[str] | set[str]) -> list[str]:
    """Ordena nomes de steps por CANONICAL_STEP_ORDER, com os desconhecidos no fim por ordem alfabética."""
    known = [step for step in CANONICAL_STEP_ORDER if step in step_names]
    unknown = sorted(step for step in step_names if step not in CANONICAL_STEP_ORDER)
    return known + unknown


def _prefix_media_paths(value: Any, media_base: str) -> Any:
    """
    Prefixa com "<media_base>/" os valores das chaves de MEDIA_KEYS.

    Percorre dicionários e listas a qualquer profundidade. Um valor string
    não vazio é prefixado; numa lista são prefixadas as strings não vazias
    e os restantes elementos ficam iguais; outros tipos ficam iguais.

    Returns:
        Uma cópia com os caminhos prefixados. `value` não é alterado.
    """
    if isinstance(value, dict):
        result = {}
        for key, child in value.items():
            if key not in MEDIA_KEYS:
                result[key] = _prefix_media_paths(child, media_base)
            elif isinstance(child, str) and child:
                result[key] = f"{media_base}/{child}"
            elif isinstance(child, list):
                result[key] = [f"{media_base}/{v}" if isinstance(v, str) and v else v for v in child]
            else:
                result[key] = child
        return result
    if isinstance(value, list):
        return [_prefix_media_paths(item, media_base) for item in value]
    return value


def _prefix_sheet_audio(value: Any, media_base: str) -> Any:
    """
    Prefixa com "<media_base>/" os valores das chaves "audio" e "image" de uma
    ficha (clips das palavras, em _sheets/audio/, e imagens). À parte de _prefix_media_paths
    porque as secções das fichas são copiadas para os guiões dos steps, que
    têm outra pasta de media: o caminho tem de vir já completo da ficha.
    """
    if isinstance(value, dict):
        return {
            key: (f"{media_base}/{child}" if key in ("audio", "image") and isinstance(child, str) and child
                  else _prefix_sheet_audio(child, media_base))
            for key, child in value.items()
        }
    if isinstance(value, list):
        return [_prefix_sheet_audio(item, media_base) for item in value]
    return value


def _is_script_file(step_file: Path) -> bool:
    """True se o ficheiro é um guião do motor das lições ("engine": 2)."""
    from api.services.lesson.script.script_format import is_script

    try:
        return is_script(json.loads(step_file.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return False


def _steps_on_disk(level_dir: Path, unit_dir_name: str) -> list[str]:
    """
    Steps com guião do motor das lições para uma unidade, somando todas as
    variantes. Os ficheiros do fluxo antigo (sem "engine": 2) não contam.

    Args:
        level_dir:     pasta do nível (lesson/<NÍVEL>).
        unit_dir_name: nome da pasta da unidade (ex: "unit_1").

    Returns:
        Nomes dos steps, ordenados por _order_steps (lista vazia sem nenhum).
    """
    names = {
        step_file.stem
        for variant_dir in level_dir.iterdir() if variant_dir.is_dir()
        for step_file in (variant_dir / unit_dir_name).glob("*.json")
        if step_file.name != UNIT_METADATA_FILENAME and _is_script_file(step_file)
    }
    return _order_steps(names)


class Command(BaseCommand):
    """
    Percorre as pastas de fixtures das lições, cria as CurriculumLevel e
    CurriculumUnit em falta e grava o LessonStepContent de cada step.
    """
    help = "Importa conteúdo de lições (LessonStepContent) da estrutura de fixtures por step"

    def add_arguments(self, parser):
        """Filtros de âmbito (--level/--variant/--unit) e modos --dry-run/--overwrite/--flush."""
        parser.add_argument("--level", default=None, help="Filtrar por nível (ex: A1)")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--unit", default=None, help="Filtrar por pasta de unidade (ex: unit_1)")
        parser.add_argument(
            "--dry-run", action="store_true",
            help="Valida e mostra o que seria importado, sem gravar nada",
        )
        parser.add_argument(
            "--overwrite", action="store_true",
            help="Actualiza steps que já existem (por omissão são saltados)",
        )
        parser.add_argument(
            "--flush", action="store_true",
            help="Apaga, sem confirmação, os steps abrangidos pelos filtros antes de importar",
        )

    def handle(self, *args, **options):
        """
        Percorre FIXTURES_DIR unidade a unidade: valida os metadados,
        resolve ou cria a CurriculumUnit, actualiza data["steps"] e grava
        cada step. Erros de uma unidade ou de um ficheiro são reportados em
        stderr, contados, e o comando continua. No fim mostra os totais.
        """
        from api.models import CurriculumUnit, PracticeExercise, ReferenceSheet
        from api.models.lesson.lesson_content import LessonStepContent
        from api.services.lesson.script.script_format import ScriptError, is_script, validate_and_resolve
        from api.services.lesson.script.sheets import SHEET_SKILLS, SheetError, validate_sheet
        from api.services.practice.bank_grading import GRADABLE_TYPES
        from .load_practice_exercises import PracticeFileError, read_exercise_file

        valid_types = {choice for choice, _ in PracticeExercise.EXERCISE_TYPE_CHOICES}

        def read_exercise(path):
            """Lê um ficheiro de exercício do Practice, convertendo o erro do parser em ScriptError."""
            try:
                return read_exercise_file(path, valid_types)
            except PracticeFileError as exc:
                raise ScriptError(str(exc)) from exc

        dry_run = options["dry_run"]
        overwrite = options["overwrite"]
        do_flush = options["flush"]
        filter_level = options["level"].upper() if options["level"] else None
        filter_variant = options["variant"].lower() if options["variant"] else None
        filter_unit = options["unit"].lower() if options["unit"] else None

        if filter_unit and not re.fullmatch(r"unit_\d+", filter_unit):
            raise CommandError(f"--unit tem de ter a forma unit_<N> (recebido: {options['unit']})")
        if not FIXTURES_DIR.exists():
            raise CommandError(f"Pasta de fixtures não encontrada: {FIXTURES_DIR}")

        if do_flush and not dry_run:
            qs = LessonStepContent.objects.all()
            if filter_level:
                qs = qs.filter(unit__level__code=filter_level)
            if filter_variant:
                qs = qs.filter(variant=filter_variant.upper())
            if filter_unit:
                qs = qs.filter(unit__order=int(filter_unit.split("_")[1]))
            deleted_count, _ = qs.delete()
            self.stdout.write(self.style.WARNING(f"FLUSH — {deleted_count} step(s) eliminado(s)"))
            sheets_qs = ReferenceSheet.objects.all()
            if filter_level:
                sheets_qs = sheets_qs.filter(unit__level__code=filter_level)
            if filter_variant:
                sheets_qs = sheets_qs.filter(variant=filter_variant.upper())
            if filter_unit:
                sheets_qs = sheets_qs.filter(unit__order=int(filter_unit.split("_")[1]))
            deleted_sheets, _ = sheets_qs.delete()
            self.stdout.write(self.style.WARNING(f"FLUSH — {deleted_sheets} ficha(s) eliminada(s)"))

        created_units = created = updated = skipped = errors = refused = 0
        sheets_written = 0
        steps_written_for: set[int] = set()  # pks das unidades cujo data["steps"] já foi actualizado

        for level_dir in sorted(p for p in FIXTURES_DIR.iterdir() if p.is_dir()):
            level = level_dir.name.upper()
            if filter_level and level != filter_level:
                continue

            for variant_dir in sorted(p for p in level_dir.iterdir() if p.is_dir()):
                variant = variant_dir.name.lower()
                if filter_variant and variant != filter_variant:
                    continue

                for unit_dir in sorted(p for p in variant_dir.iterdir() if p.is_dir()):
                    unit_name = unit_dir.name.lower()
                    if filter_unit and unit_name != filter_unit:
                        continue
                    unit_match = re.match(r"unit_(\d+)$", unit_name)
                    if not unit_match:
                        self.stderr.write(self.style.WARNING(f"Pasta '{unit_dir}' não segue 'unit_<N>' — ignorada"))
                        continue
                    unit_order = int(unit_match.group(1))

                    try:
                        metadata = self._read_unit_metadata(unit_dir, level, variant)
                        curriculum_unit, was_created = self._resolve_unit(
                            metadata, level, unit_order, dry_run=dry_run,
                        )
                    except CommandError as exc:
                        self.stderr.write(self.style.ERROR(f"{unit_dir}: {exc}"))
                        errors += 1
                        continue

                    if was_created:
                        created_units += 1
                        self.stdout.write(self.style.WARNING(
                            f"CurriculumUnit {metadata['unit']} {'seria criada' if dry_run else 'criada'}"
                        ))

                    step_names = _steps_on_disk(level_dir, unit_dir.name)

                    if dry_run:
                        self.stdout.write(f"[dry-run] {metadata['unit']}: data['steps'] = {step_names}")
                    elif curriculum_unit.pk not in steps_written_for:
                        unit_data = dict(curriculum_unit.data or {})
                        # "intro_only": unidade que por desenho só tem a
                        # Introduction — não fica "em construção" e conclui-se
                        # com a Introduction (selectors/curriculum/
                        # curriculum.py:unit_is_intro_only).
                        intro_only = bool(metadata.get("intro_only"))
                        changed = unit_data.get("steps") != step_names or unit_data.get("intro_only") != intro_only
                        if changed:
                            unit_data["steps"] = step_names
                            unit_data["intro_only"] = intro_only
                            CurriculumUnit.objects.filter(pk=curriculum_unit.pk).update(data=unit_data)
                        steps_written_for.add(curriculum_unit.pk)

                    # Fichas primeiro: os guiões dos steps mostram secções delas.
                    sheets: dict[str, dict] = {}
                    sheets_dir = unit_dir / SHEETS_DIRNAME
                    for sheet_file in sorted(sheets_dir.glob("*.json")) if sheets_dir.is_dir() else []:
                        skill = sheet_file.stem
                        try:
                            if skill not in SHEET_SKILLS:
                                raise SheetError(f"skill desconhecida {skill!r}")
                            sheet = validate_sheet(json.loads(sheet_file.read_text(encoding="utf-8")))
                            sheet = _prefix_sheet_audio(sheet, f"{level}/{variant}/{unit_dir.name}/{SHEETS_DIRNAME}")
                        except (OSError, json.JSONDecodeError, SheetError) as exc:
                            self.stderr.write(self.style.ERROR(f"{sheet_file}: {exc}"))
                            errors += 1
                            continue
                        sheets[skill] = sheet
                        if dry_run or curriculum_unit is None:
                            continue
                        sheet_lookup = {"unit": curriculum_unit, "variant": variant.upper(), "skill": skill}
                        if not overwrite and not do_flush and ReferenceSheet.objects.filter(**sheet_lookup).exists():
                            continue
                        ReferenceSheet.objects.update_or_create(**sheet_lookup, defaults={"content": sheet, "active": True})
                        sheets_written += 1

                    for step_file in sorted(p for p in unit_dir.glob("*.json") if p.name != UNIT_METADATA_FILENAME):
                        step = step_file.stem
                        try:
                            raw_content = json.loads(step_file.read_text(encoding="utf-8"))
                        except (OSError, json.JSONDecodeError) as exc:
                            self.stderr.write(self.style.ERROR(f"Erro a ler {step_file}: {exc}"))
                            errors += 1
                            continue
                        if not isinstance(raw_content, dict):
                            self.stderr.write(self.style.ERROR(f"{step_file}: o conteúdo tem de ser um objecto JSON"))
                            errors += 1
                            continue

                        if not is_script(raw_content):
                            # Ficheiro que não é um guião do motor: fica nas
                            # fixtures, mas não é gravado.
                            self.stderr.write(self.style.WARNING(
                                f"{step_file}: step do fluxo antigo (sem \"engine\": 2) — recusado"
                            ))
                            refused += 1
                            continue
                        try:
                            raw_content = validate_and_resolve(
                                raw_content,
                                step_dir=unit_dir / step,
                                sheets=sheets,
                                read_exercise=read_exercise,
                                gradable_types=GRADABLE_TYPES,
                            )
                        except ScriptError as exc:
                            self.stderr.write(self.style.ERROR(f"{step_file}: {exc}"))
                            errors += 1
                            continue

                        media_base = f"{level}/{variant}/{unit_dir.name}/{step}"
                        content = _prefix_media_paths(raw_content, media_base)
                        lookup = {"unit": curriculum_unit, "variant": variant.upper(), "step": step}
                        exists = (
                            curriculum_unit is not None and not do_flush
                            and LessonStepContent.objects.filter(**lookup).exists()
                        )

                        if exists and not overwrite:
                            skipped += 1
                            continue

                        if dry_run:
                            self.stdout.write(
                                f"[dry-run] {'actualizaria' if exists else 'criaria'}: "
                                f"{metadata['unit']}/{variant.upper()}/{step} (media_base={media_base})"
                            )
                            updated += exists
                            created += not exists
                            continue

                        _, was_created_step = LessonStepContent.objects.update_or_create(
                            **lookup, defaults={"content": content, "active": True},
                        )
                        if was_created_step:
                            created += 1
                        else:
                            updated += 1

        prefix = "[dry-run] " if dry_run else ""
        self.stdout.write(self.style.SUCCESS(
            f"{prefix}Lessons — unidades criadas: {created_units}, steps criados: {created}, "
            f"actualizados: {updated}, saltados (já existiam): {skipped}, fichas gravadas: {sheets_written}, "
            f"recusados (fluxo antigo): {refused}, erros: {errors}"
        ))

    def _read_unit_metadata(self, unit_dir: Path, level: str, variant: str) -> dict:
        """
        Lê e valida o _unit.json de uma pasta de unidade.

        Args:
            unit_dir: pasta da unidade.
            level:    nível da pasta, em maiúsculas.
            variant:  variante da pasta, em minúsculas.

        Returns:
            O objecto de metadados.

        Raises:
            CommandError: ficheiro em falta ou inválido, "unit" em falta, ou
            "cefr"/"variant" diferentes da pasta.
        """
        metadata_file = unit_dir / UNIT_METADATA_FILENAME
        if not metadata_file.exists():
            raise CommandError(f"{UNIT_METADATA_FILENAME} em falta")
        try:
            metadata = json.loads(metadata_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise CommandError(f"erro a ler {UNIT_METADATA_FILENAME}: {exc}") from exc
        if not isinstance(metadata, dict) or not metadata.get("unit"):
            raise CommandError(f'campo "unit" em falta em {UNIT_METADATA_FILENAME}')

        cefr = str(metadata.get("cefr") or level).upper()
        if cefr != level:
            raise CommandError(f'"cefr": "{cefr}" não coincide com a pasta do nível {level}')
        declared_variant = str(metadata.get("variant") or variant).lower()
        if declared_variant != variant:
            raise CommandError(f'"variant": "{declared_variant}" não coincide com a pasta {variant}')
        return metadata

    def _resolve_unit(self, metadata: dict, level: str, unit_order: int, *, dry_run: bool):
        """
        CurriculumUnit correspondente a uma pasta de unidade, criando-a se necessário.

        Uma unidade existente com o mesmo código tem de estar no mesmo
        nível e ter order igual ao número da pasta. Para criar uma unidade
        nova, o order não pode estar ocupado por outra unidade do nível; o
        CurriculumLevel é criado se ainda não existir.

        Args:
            metadata:   metadados validados por _read_unit_metadata.
            level:      nível da pasta.
            unit_order: N da pasta unit_<N>.
            dry_run:    se True, não cria nada.

        Returns:
            (unidade, criada). Em dry-run, uma unidade que seria criada é
            devolvida como None com criada=True.

        Raises:
            CommandError: conflito de nível ou de order, ou erro de integridade ao criar.
        """
        from api.models import CurriculumLevel, CurriculumUnit

        unit_code = metadata["unit"]
        existing = CurriculumUnit.objects.filter(code=unit_code).select_related("level").first()
        if existing:
            if existing.level.code != level or existing.order != unit_order:
                raise CommandError(
                    f"a CurriculumUnit {unit_code} já existe com nível {existing.level.code} e "
                    f"order {existing.order}, mas a pasta é {level}/unit_{unit_order}"
                )
            return existing, False

        occupied = CurriculumUnit.objects.filter(level__code=level, order=unit_order).first()
        if occupied:
            raise CommandError(
                f"o order {unit_order} do nível {level} já pertence à CurriculumUnit {occupied.code}, "
                f"não é possível criar {unit_code}"
            )
        if dry_run:
            return None, True

        try:
            with transaction.atomic():
                level_obj, _ = CurriculumLevel.objects.get_or_create(
                    code=level,
                    defaults={
                        "title": CEFR_LABEL_MAP.get(level, f"{level} Roadmap"),
                        "cefr_order": CEFR_ORDER_MAP.get(level, 1),
                        "active": True,
                    },
                )
                unit = CurriculumUnit.objects.create(
                    level=level_obj,
                    code=unit_code,
                    title=metadata.get("unitTitle", unit_code),
                    topic=metadata.get("topic", ""),
                    order=unit_order,
                    active=True,
                )
        except IntegrityError as exc:
            raise CommandError(f"não foi possível criar {unit_code}: {exc}") from exc
        return unit, True

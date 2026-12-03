"""
Comando de gestão: load_progress_check_exercises

Importa os exercícios de Progress Check (ProgressCheckExercise) a partir
dos ficheiros de texto em api/fixtures/dashboard/roadmap/progress_check/.

Estrutura de pastas:

    progress_check/<NÍVEL>/<variante>/unit_<N>/<módulo>/exercise_<parte>/option_<n>/option_<n>.txt

    - <NÍVEL>     A1 … C2.
    - <variante>  uk ou us (gravado em maiúsculas).
    - unit_<N>    N é CurriculumUnit.order dentro do nível. A unidade tem de
                  existir na BD (criada por load_lessons); se não existir,
                  a pasta inteira é reportada como erro.
    - <módulo>    listening, reading_use_of_english, writing ou speaking.
    - <parte>     ProgressCheckExercise.part.
    - <n>         ProgressCheckExercise.number (opção sorteada por sessão).

A media de cada opção vive na mesma pasta que o .txt. Os caminhos gravados
no conteúdo são relativos a settings.ROADMAP_MEDIA_ROOTS["progress-check"]
e incluem sempre a subpasta option_<n>/.

Resolução do tipo: DEFAULT_EXERCISE_TYPES define o formato por módulo e
parte; LEVEL_EXERCISE_TYPES sobrepõe as partes com formato próprio num
nível. O tipo resolvido escolhe o parser (PARSERS) e é gravado em
exercise_type. Uma parte sem tipo definido é saltada com aviso.

A primeira linha não vazia "INSTRUCTIONS: ..." de cada ficheiro é gravada
em ProgressCheckExercise.instructions.

Uso:
    python manage.py load_progress_check_exercises
    python manage.py load_progress_check_exercises --level A1 --variant us
    python manage.py load_progress_check_exercises --level A1 --unit unit_1 --dry-run
    python manage.py load_progress_check_exercises --module speaking --overwrite
    python manage.py load_progress_check_exercises --level B1 --unit unit_1 --flush

Por omissão, exercícios que já existem são saltados; --overwrite
actualiza-os. --flush apaga primeiro, sem confirmação, os
ProgressCheckExercise abrangidos por --level/--variant/--unit/--module
(com confirmação e filtros mais finos: flush_progress_check_exercises).
"""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from ._image_alts import load_image_alts

# Raiz das fixtures de texto do Progress Check. Coincide com
# settings.ROADMAP_MEDIA_ROOTS["progress-check"], que serve a media.
FIXTURES_DIR = Path(settings.BASE_DIR) / "api" / "fixtures" / "dashboard" / "roadmap" / "progress_check"

# Reproduções permitidas por áudio, gravadas em content["plays_allowed"].
DEFAULT_PLAYS_ALLOWED = 2

# multiple_choice_long usa gravações em que cada frase já vem repetida
# dentro do próprio ficheiro, por isso o áudio só pode ser tocado uma vez.
REPEATED_AUDIO_PLAYS_ALLOWED = 1

# Extensões procuradas, por esta ordem, para fotos indicadas só pela etiqueta.
PHOTO_EXTENSIONS = ("jpeg", "jpg", "png", "webp")

# Tipo de exercício por módulo e parte, usado quando o nível não tem
# entrada em LEVEL_EXERCISE_TYPES. Corresponde à estrutura do A1.
DEFAULT_EXERCISE_TYPES: dict[str, dict[int, str]] = {
    "listening": {
        1: "multiple_choice_long",
        2: "checklist_and_word_choice",
    },
    "reading_use_of_english": {
        1: "paragraph_matching",
        2: "multiple_choice_reading",
        3: "grammar_multiple_choice",
        4: "letter_completion",
    },
    "writing": {
        1: "sentence_mechanics",
        2: "guided_personal_writing",
    },
    "speaking": {
        1: "interview_and_picture_discussion",
    },
}

# Partes cujo formato num nível difere de DEFAULT_EXERCISE_TYPES, por
# nível → módulo → parte. Cada nível mantém o mesmo número de exercícios
# por módulo; um formato diferente substitui o slot correspondente.
LEVEL_EXERCISE_TYPES: dict[str, dict[str, dict[int, str]]] = {
    "A2": {
        "reading_use_of_english": {
            1: "grammar_multiple_choice",
        },
    },
    "B1": {
        "reading_use_of_english": {
            1: "key_word_transformation",
            2: "grammar_multiple_choice",
        },
        "writing": {
            2: "message_reply",
        },
    },
    "B2": {
        "listening": {
            1: "multiple_choice_short_extracts",
            2: "multiple_choice_long",
        },
        "reading_use_of_english": {
            1: "key_word_transformation",
            2: "grammar_multiple_choice",
        },
        "writing": {
            1: "guided_personal_writing",
        },
    },
    "C1": {
        "listening": {
            1: "multiple_choice_short_extracts",
        },
        "reading_use_of_english": {
            1: "key_word_transformation",
            2: "grammar_multiple_choice",
        },
        "writing": {
            1: "sentence_rewrite",
            2: "personal_writing",
        },
        "speaking": {
            1: "discussion_and_advice",
        },
    },
    "C2": {
        "listening": {
            2: "sentence_completion",
        },
        "reading_use_of_english": {
            1: "key_word_transformation",
            2: "grammar_multiple_choice",
            3: "grammar_multiple_choice",
        },
        "writing": {
            1: "personal_writing",
            2: "personal_writing",
        },
        "speaking": {
            1: "photo_discussion_task",
        },
    },
}

# Linha numerada "12: texto". Grupo 1 = número, grupo 2 = texto.
NUMBERED_LINE = re.compile(r"^(\d+):\s*(.+)$")

# Marcador de imagem "[[IMAGE:ficheiro]]". Grupo 1 = nome do ficheiro.
IMAGE_MARKER = re.compile(r"\[\[IMAGE:([^\]]+)\]\]")


@dataclass(frozen=True)
class OptionContext:
    """
    Dados de localização da opção que um parser está a ler.

    Atributos:
        level:     nível CEFR em maiúsculas.
        variant:   variante em minúsculas, como a pasta.
        unit_dir:  nome da pasta da unidade (ex: "unit_1").
        module:    nome do módulo.
        part:      número do exercício.
        number:    número da opção.
    """

    level: str
    variant: str
    unit_dir: str
    module: str
    part: int
    number: int

    @property
    def media_base(self) -> str:
        """Pasta da opção relativa à raiz de media do Progress Check."""
        return f"{self.level}/{self.variant}/{self.unit_dir}/{self.module}/exercise_{self.part}/option_{self.number}"

    @property
    def media_dir(self) -> Path:
        """Pasta absoluta da opção em disco."""
        return Path(settings.ROADMAP_MEDIA_ROOTS["progress-check"]) / self.media_base

    @property
    def audio_file(self) -> str:
        """Áudio único da opção: "<media_base>/option_<n>.mp3"."""
        return f"{self.media_base}/option_{self.number}.mp3"

    def extract_audio_file(self, item_number: int) -> str:
        """Áudio de um extracto: "<media_base>/option_<n>_extract_<item>.mp3"."""
        return f"{self.media_base}/option_{self.number}_extract_{item_number}.mp3"


# ─── HELPERS ──────────────────────────────────────────────────────────────────

def _exercise_type_for(module: str, part: int, level: str) -> str | None:
    """
    Tipo de exercício de uma parte num nível.

    Consulta LEVEL_EXERCISE_TYPES[level][module][part] e, sem entrada,
    DEFAULT_EXERCISE_TYPES[module][part].

    Returns:
        O exercise_type, ou None se a parte não tiver formato definido.
    """
    level_type = LEVEL_EXERCISE_TYPES.get(level, {}).get(module, {}).get(part)
    if level_type is not None:
        return level_type
    return DEFAULT_EXERCISE_TYPES.get(module, {}).get(part)


def _strip_instructions(lines: list[str]) -> tuple[str, int]:
    """
    Lê "INSTRUCTIONS: ..." na primeira linha não vazia.

    Args:
        lines: linhas do ficheiro, com ou sem espaços nas pontas.

    Returns:
        (instruções, índice da linha seguinte). Se a primeira linha não
        vazia não for INSTRUCTIONS, devolve ("", 0).
    """
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        if line.startswith("INSTRUCTIONS:"):
            return line.replace("INSTRUCTIONS:", "", 1).strip(), index + 1
        break
    return "", 0


def _field_value(line: str, field: str) -> str:
    """Valor de uma linha "CAMPO: valor" — texto depois do prefixo, sem espaços nas pontas."""
    return line[len(field):].strip()


def _find_field(lines: list[str], field: str) -> str | None:
    """
    Valor da primeira linha que começa por `field`.

    As linhas são comparadas tal como estão (uma linha indentada não
    conta). Devolve None se o campo não existir.
    """
    for line in lines:
        if line.startswith(field):
            return _field_value(line, field)
    return None


def _find_index(lines: list[str], field: str) -> int | None:
    """Índice da primeira linha que começa por `field`, ou None."""
    return next((index for index, line in enumerate(lines) if line.startswith(field)), None)


def _numbered_block(lines: list[str], header: str) -> list[str]:
    """
    Textos das linhas "N: texto" imediatamente a seguir a um cabeçalho.

    Lê a partir da linha seguinte a `header` e pára na primeira linha
    vazia ou que não seja numerada. Os números são ignorados; conta a
    ordem. Sem cabeçalho, devolve [].
    """
    start = _find_index(lines, header)
    if start is None:
        return []
    values: list[str] = []
    for line in lines[start + 1:]:
        match = NUMBERED_LINE.match(line.strip())
        if not match:
            break
        values.append(match.group(2).strip())
    return values


def _parse_repeated_pairs(raw: str) -> dict[str, list[str]]:
    """
    Lê pares "chave=valor" separados por "|", em que a mesma chave pode repetir-se.

    Returns:
        {chave: [valores pela ordem do texto]}. Segmentos sem "=" são ignorados.
    """
    pairs: dict[str, list[str]] = {}
    for segment in raw.split("|"):
        segment = segment.strip()
        if "=" in segment:
            key, value = segment.split("=", 1)
            pairs.setdefault(key.strip(), []).append(value.strip())
    return pairs


def _parse_pairs(raw: str) -> dict[str, str]:
    """
    Lê pares "chave=valor" separados por "|".

    As chaves ficam como texto (ex: "5", "a"), porque é assim que são
    gravadas no conteúdo e comparadas no scoring. Segmentos sem "=" são
    ignorados.
    """
    pairs: dict[str, str] = {}
    for segment in raw.split("|"):
        segment = segment.strip()
        if "=" in segment:
            key, value = segment.split("=", 1)
            pairs[key.strip()] = value.strip()
    return pairs


def _questions_with_options(lines: list[str], start: int) -> tuple[list[dict], dict[str, str]]:
    """
    Lê perguntas "N: enunciado" com as opções "A=... | B=..." na linha
    seguinte, e a linha "ANSWERS: 1=A | 2=B".

    A linha a seguir a cada pergunta é sempre consumida como linha de
    opções. Linhas que não são pergunta nem ANSWERS são ignoradas.

    Returns:
        (perguntas [{"number", "stem", "options"}], gabarito {"<número>": resposta}).
    """
    questions: list[dict] = []
    answers: dict[str, str] = {}
    i = start
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("ANSWERS:"):
            answers.update(_parse_pairs(_field_value(line, "ANSWERS:")))
            i += 1
            continue
        match = NUMBERED_LINE.match(line)
        if match:
            options = _parse_pairs(lines[i + 1].strip()) if i + 1 < len(lines) else {}
            questions.append({"number": int(match.group(1)), "stem": match.group(2).strip(), "options": options})
            i += 2
            continue
        i += 1
    return questions, answers


def _discover_option_files(exercise_dir: Path) -> list[tuple[Path, int]]:
    """
    Ficheiros de opção de um exercício.

    Returns:
        Lista de (ficheiro "option_<n>/option_<n>.txt", n), ordenada pelo
        nome da pasta. Pastas sem o .txt correspondente são ignoradas.
    """
    results: list[tuple[Path, int]] = []
    for option_dir in sorted(exercise_dir.glob("option_*")):
        match = re.match(r"option_(\d+)$", option_dir.name)
        if not option_dir.is_dir() or not match:
            continue
        number = int(match.group(1))
        txt_file = option_dir / f"option_{number}.txt"
        if txt_file.exists():
            results.append((txt_file, number))
    return results


# ─── COMANDO ──────────────────────────────────────────────────────────────────

class Command(BaseCommand):
    """
    Percorre as pastas de fixtures do Progress Check, interpreta cada
    ficheiro de opção com o parser do seu tipo e grava os
    ProgressCheckExercise.
    """
    help = "Importa exercícios de Progress Check dos ficheiros TXT para ProgressCheckExercise"

    def add_arguments(self, parser):
        """Filtros de âmbito (--level/--variant/--unit/--module) e modos --dry-run/--overwrite/--flush."""
        parser.add_argument("--level", default=None, help="Filtrar por nível (ex: A1)")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--unit", default=None, help="Filtrar por pasta de unidade (ex: unit_1)")
        parser.add_argument("--module", default=None, help="Filtrar por módulo (ex: speaking)")
        parser.add_argument(
            "--dry-run", action="store_true",
            help="Parseia e mostra o que seria criado ou actualizado, sem gravar nada",
        )
        parser.add_argument(
            "--overwrite", action="store_true",
            help="Actualiza exercícios que já existem (por omissão são saltados)",
        )
        parser.add_argument(
            "--flush", action="store_true",
            help="Apaga, sem confirmação, os exercícios abrangidos pelos filtros antes de importar",
        )

    def handle(self, *args, **options):
        """
        Percorre FIXTURES_DIR e grava cada opção em ProgressCheckExercise.

        Antes de mexer na BD confirma que todos os tipos definidos têm
        parser. Erros de leitura ou de parsing de um ficheiro são
        reportados em stderr e contados, e o comando continua. No fim
        mostra os totais.
        """
        from api.models import CurriculumUnit
        from api.models.progress_check.progress_check_exam import ProgressCheckExercise

        defined_types = {t for types in DEFAULT_EXERCISE_TYPES.values() for t in types.values()} | {
            t for modules in LEVEL_EXERCISE_TYPES.values() for types in modules.values() for t in types.values()
        }
        missing_parsers = sorted(defined_types - set(PARSERS))
        if missing_parsers:
            raise CommandError(f"Tipos de exercício sem parser: {', '.join(missing_parsers)}")

        dry_run = options["dry_run"]
        overwrite = options["overwrite"]
        do_flush = options["flush"]
        filter_level = options["level"].upper() if options["level"] else None
        filter_variant = options["variant"].lower() if options["variant"] else None
        filter_unit = options["unit"].lower() if options["unit"] else None
        filter_module = options["module"].lower() if options["module"] else None

        if filter_unit and not re.fullmatch(r"unit_\d+", filter_unit):
            raise CommandError(f"--unit tem de ter a forma unit_<N> (recebido: {options['unit']})")

        if not FIXTURES_DIR.exists():
            raise CommandError(f"Pasta de fixtures não encontrada: {FIXTURES_DIR}")

        if do_flush and not dry_run:
            qs = ProgressCheckExercise.objects.all()
            if filter_level:
                qs = qs.filter(unit__level__code=filter_level)
            if filter_variant:
                qs = qs.filter(variant=filter_variant.upper())
            if filter_unit:
                qs = qs.filter(unit__order=int(filter_unit.split("_")[1]))
            if filter_module:
                qs = qs.filter(module=filter_module)
            deleted_count, _ = qs.delete()
            self.stdout.write(self.style.WARNING(f"FLUSH — {deleted_count} exercício(s) eliminado(s)"))

        created = updated = skipped = skipped_no_type = errors = 0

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

                    curriculum_unit = CurriculumUnit.objects.filter(
                        level__code=level, order=int(unit_match.group(1)),
                    ).first()
                    if not curriculum_unit:
                        self.stderr.write(self.style.ERROR(
                            f"CurriculumUnit {level} order={unit_match.group(1)} não existe "
                            f"(pasta '{unit_dir}') — corre load_lessons primeiro. Saltada."
                        ))
                        errors += 1
                        continue

                    for module_dir in sorted(p for p in unit_dir.iterdir() if p.is_dir()):
                        module = module_dir.name.lower()
                        if filter_module and module != filter_module:
                            continue

                        for exercise_dir in sorted(p for p in module_dir.iterdir() if p.is_dir()):
                            exercise_match = re.match(r"exercise_(\d+)$", exercise_dir.name)
                            if not exercise_match:
                                continue
                            part = int(exercise_match.group(1))

                            exercise_type = _exercise_type_for(module, part, level)
                            if exercise_type is None:
                                self.stderr.write(self.style.WARNING(
                                    f"Sem tipo de exercício para {level}/{variant}/{unit_dir.name}/"
                                    f"{module}/exercise_{part} — saltado"
                                ))
                                skipped_no_type += 1
                                continue

                            for option_file, number in _discover_option_files(exercise_dir):
                                ctx = OptionContext(
                                    level=level, variant=variant, unit_dir=unit_dir.name,
                                    module=module, part=part, number=number,
                                )
                                label = f"{ctx.media_base} ({exercise_type})"

                                try:
                                    raw_text = option_file.read_text(encoding="utf-8")
                                    instructions, _ = _strip_instructions(raw_text.splitlines())
                                    content = PARSERS[exercise_type](self, raw_text, ctx)
                                    # As descrições das imagens (image_alt.json, _image_alts.py).
                                    alts = load_image_alts(option_file.parent, ctx.media_base, ctx.media_dir)
                                    if alts:
                                        content["image_alts"] = alts
                                except Exception as exc:  # noqa: BLE001 — reportado e contado, não interrompe o import
                                    self.stderr.write(self.style.ERROR(f"Erro em {option_file}: {exc}"))
                                    errors += 1
                                    continue

                                lookup = {
                                    "unit": curriculum_unit, "variant": variant.upper(),
                                    "module": module, "part": part, "number": number,
                                }
                                exists = not do_flush and ProgressCheckExercise.objects.filter(**lookup).exists()
                                if exists and not overwrite:
                                    skipped += 1
                                    continue

                                if dry_run:
                                    self.stdout.write(f"[dry-run] {'actualizaria' if exists else 'criaria'}: {label}")
                                    updated += exists
                                    created += not exists
                                    continue

                                _, was_created = ProgressCheckExercise.objects.update_or_create(
                                    **lookup,
                                    defaults={
                                        "exercise_type": exercise_type,
                                        "instructions": instructions,
                                        "content": content,
                                        "active": True,
                                    },
                                )
                                if was_created:
                                    created += 1
                                else:
                                    updated += 1

        prefix = "[dry-run] " if dry_run else ""
        self.stdout.write(self.style.SUCCESS(
            f"{prefix}Progress Check — criados: {created}, actualizados: {updated}, "
            f"saltados (já existiam): {skipped}, saltados (sem tipo): {skipped_no_type}, "
            f"erros: {errors}"
        ))

    # ── MEDIA ─────────────────────────────────────────────────────────────────

    def _media_path(self, ctx: OptionContext, filename: str) -> str:
        """
        Caminho de um ficheiro da opção relativo à raiz de media.

        Se o ficheiro não existir, escreve um aviso em stderr e devolve o
        caminho na mesma.
        """
        filename = filename.strip()
        if not (ctx.media_dir / filename).exists():
            self.stderr.write(self.style.WARNING(
                f"    ⚠ Ficheiro de media em falta: {ctx.media_dir / filename}"
            ))
        return f"{ctx.media_base}/{filename}"

    def _photos_from_labels(self, ctx: OptionContext, labels: list[str]) -> list[str]:
        """
        Caminhos das fotos indicadas por etiqueta sem extensão (ex: "A").

        Procura "<etiqueta>.<ext>" na pasta da opção com as extensões de
        PHOTO_EXTENSIONS, por essa ordem. Sem ficheiro, grava
        "<etiqueta>.jpeg" e escreve um aviso em stderr.
        """
        photos: list[str] = []
        for label in labels:
            filename = next(
                (f"{label}.{ext}" for ext in PHOTO_EXTENSIONS if (ctx.media_dir / f"{label}.{ext}").exists()),
                None,
            )
            if filename is None:
                filename = f"{label}.jpeg"
                self.stderr.write(self.style.WARNING(
                    f"    ⚠ Foto em falta: nenhum ficheiro {label}.{{{','.join(PHOTO_EXTENSIONS)}}} em {ctx.media_dir}"
                ))
            photos.append(f"{ctx.media_base}/{filename}")
        return photos

    # ── SPEAKING ──────────────────────────────────────────────────────────────

    def _parse_interview_and_picture_discussion(self, text: str, ctx: OptionContext) -> dict:
        """
        Speaking em duas partes: entrevista aberta e descrição de uma imagem (A1/A2/B1/B2).

        Formato:
            INSTRUCTIONS: This exercise has two parts...
            PART_A_INSTRUCTIONS: The interlocutor will ask you some questions.
            PART_A_QUESTIONS:
            1: What's your name?
            2: Where are you from?

            PART_B_INSTRUCTIONS: Look at the picture and answer the questions.
            IMAGE: [[IMAGE:option_1.png]]
            CONTEXT: These people are at a party.
            PART_B_QUESTIONS:
            1: What's his name?
            PART_B_ANSWERS: 1=His name's Tom. | 2=...

        Os blocos numerados terminam na primeira linha vazia. Os campos são
        procurados em qualquer posição do ficheiro, sem indentação.

        part_b_answers é removido antes de o conteúdo chegar ao frontend
        (services/progress_check/progress_check.py:_strip_progress_check_exercise_answers).

        Returns:
            content = {"part_a_instructions", "part_a_questions": [..],
                       "part_b_instructions", "image", "context",
                       "part_b_questions": [..], "part_b_answers": {"<n.º>": resposta}}
        """
        lines = text.splitlines()
        image_match = IMAGE_MARKER.search(_find_field(lines, "IMAGE:") or "")
        answers_raw = _find_field(lines, "PART_B_ANSWERS:")
        return {
            "part_a_instructions": _find_field(lines, "PART_A_INSTRUCTIONS:") or "",
            "part_a_questions": _numbered_block(lines, "PART_A_QUESTIONS:"),
            "part_b_instructions": _find_field(lines, "PART_B_INSTRUCTIONS:") or "",
            "image": self._media_path(ctx, image_match.group(1)) if image_match else "",
            "context": _find_field(lines, "CONTEXT:") or "",
            "part_b_questions": _numbered_block(lines, "PART_B_QUESTIONS:"),
            "part_b_answers": _parse_pairs(answers_raw) if answers_raw else {},
        }

    def _parse_discussion_and_advice(self, text: str, ctx: OptionContext) -> dict:
        """
        Speaking em duas partes sem imagem: discussão de tópicos e conselhos a um perfil (C1).

        Formato:
            INSTRUCTIONS: This exercise has two parts...
            PART_A_INSTRUCTIONS: The interlocutor will discuss these factors with you.
            PART_A_TOPICS:
            1: the right mentality
            2: financial limitations

            PART_B_INSTRUCTIONS: Choose ONE of the profiles below...
            PART_B_PROFILES:
            1: an English speaker who wants to learn your language

        Discussão aberta, sem gabarito. Os blocos numerados terminam na
        primeira linha vazia.

        Returns:
            content = {"part_a_instructions", "part_a_topics": [..],
                       "part_b_instructions", "part_b_profiles": [..]}
        """
        lines = text.splitlines()
        return {
            "part_a_instructions": _find_field(lines, "PART_A_INSTRUCTIONS:") or "",
            "part_a_topics": _numbered_block(lines, "PART_A_TOPICS:"),
            "part_b_instructions": _find_field(lines, "PART_B_INSTRUCTIONS:") or "",
            "part_b_profiles": _numbered_block(lines, "PART_B_PROFILES:"),
        }

    def _parse_photo_discussion_task(self, text: str, ctx: OptionContext) -> dict:
        """
        Speaking em duas partes a partir de várias fotografias (C2).

        A parte A é especular sobre algumas fotos; a parte B é avaliar todas
        e sugerir alternativas. Sem gabarito.

        Formato:
            INSTRUCTIONS: This exercise has two parts, based on four photographs.
            PHOTOS: A, B, C, D
            PART_A_INSTRUCTIONS: Look at pictures A and D...
            PART_B_INSTRUCTIONS: Now look at all the pictures...
            USEFUL_LANGUAGE_SPECULATING:
            - I can't say for certain, but I believe ...
            USEFUL_LANGUAGE_EVALUATING:
            - ...
            USEFUL_LANGUAGE_SUGGESTING:
            - ...

        Cada lista USEFUL_LANGUAGE_* lê as linhas "- " seguintes, ignorando
        linhas vazias, até à primeira linha de outro tipo.

        Returns:
            content = {"photos": [caminhos], "part_a_instructions", "part_b_instructions",
                       "useful_language": {"speculating", "evaluating", "suggesting_alternatives"}}
        """
        lines = text.splitlines()
        labels = [p.strip() for p in (_find_field(lines, "PHOTOS:") or "").split(",") if p.strip()]

        def bullets_after(header: str) -> list[str]:
            """Itens "- texto" a seguir a um cabeçalho, até à primeira linha que não seja item nem vazia."""
            start = _find_index(lines, header)
            if start is None:
                return []
            values: list[str] = []
            for line in lines[start + 1:]:
                stripped = line.strip()
                if not stripped:
                    continue
                if not stripped.startswith("-"):
                    break
                if stripped[1:].strip():
                    values.append(stripped[1:].strip())
            return values

        return {
            "photos": self._photos_from_labels(ctx, labels),
            "part_a_instructions": _find_field(lines, "PART_A_INSTRUCTIONS:") or "",
            "part_b_instructions": _find_field(lines, "PART_B_INSTRUCTIONS:") or "",
            "useful_language": {
                "speculating": bullets_after("USEFUL_LANGUAGE_SPECULATING:"),
                "evaluating": bullets_after("USEFUL_LANGUAGE_EVALUATING:"),
                "suggesting_alternatives": bullets_after("USEFUL_LANGUAGE_SUGGESTING:"),
            },
        }

    # ── LISTENING ─────────────────────────────────────────────────────────────

    def _parse_multiple_choice_long(self, text: str, ctx: OptionContext) -> dict:
        """
        Listening, um áudio com várias frases e uma resposta A/B/C por frase.

        Formato:
            INSTRUCTIONS: You will hear six short sentences. For each one, choose the best reply.
            QUESTIONS:
            1: Hello, I'm Alex.
            A=Hi, my name's Sophia. | B=I'm fine, thanks. | C=Where's Nina?
            ANSWERS: 1=A | 2=B | ...

        Cada frase já está repetida dentro da gravação, por isso
        plays_allowed é REPEATED_AUDIO_PLAYS_ALLOWED.

        Returns:
            content = {"audio_file", "plays_allowed",
                       "questions": [{"number", "stem", "options", "answer"}]}
        """
        lines = text.splitlines()
        _, start = _strip_instructions(lines)
        questions, answers = _questions_with_options(lines, start)
        for question in questions:
            question["answer"] = answers.get(str(question["number"]), "")
        return {
            "audio_file": ctx.audio_file,
            "plays_allowed": REPEATED_AUDIO_PLAYS_ALLOWED,
            "questions": questions,
        }

    def _parse_multiple_choice_short_extracts(self, text: str, ctx: OptionContext) -> dict:
        """
        Listening, extractos independentes com uma pergunta cada (B2/C1, exercício 1).

        Formato:
            INSTRUCTIONS: You will hear eight short recordings...
            CONTEXT_1: You hear two people talking about a language class.
            1: What is the man inexact about?
            A=... | B=... | C=...
            CONTEXT_2: ...
            ANSWERS: 1=C | 2=B | ...

        A linha de opções é a seguinte à pergunta.

        Media: "option_<n>_extract_<item>.mp3" por item.

        Returns:
            content = {"plays_allowed",
                       "items": [{"number", "context", "stem", "options", "answer", "audio_file"}]}
        """
        lines = [line.strip() for line in text.strip().splitlines()]
        _, i = _strip_instructions(lines)
        items: list[dict] = []
        answers: dict[str, str] = {}

        while i < len(lines):
            line = lines[i]
            context_match = re.match(r"^CONTEXT_(\d+):\s*(.*)$", line)
            question_match = NUMBERED_LINE.match(line)
            if context_match:
                item_number = int(context_match.group(1))
                items.append({
                    "number": item_number,
                    "context": context_match.group(2).strip(),
                    "stem": "",
                    "options": {},
                    "answer": "",
                    "audio_file": ctx.extract_audio_file(item_number),
                })
            elif line.startswith("ANSWERS:"):
                answers.update(_parse_pairs(_field_value(line, "ANSWERS:")))
            elif question_match and items:
                items[-1]["stem"] = question_match.group(2).strip()
                if i + 1 < len(lines):
                    items[-1]["options"].update(_parse_pairs(lines[i + 1]))
                    i += 1
            i += 1

        for item in items:
            item["answer"] = answers.get(str(item["number"]), "")

        return {"plays_allowed": DEFAULT_PLAYS_ALLOWED, "items": items}

    def _parse_sentence_completion(self, text: str, ctx: OptionContext) -> dict:
        """
        Listening, completar frases com uma palavra ou expressão curta (C2, exercício 2).

        As respostas aceites são listadas à mão por frase.

        Formato:
            INSTRUCTIONS: Listen to the radio programme and complete each sentence...
            1: Impression management is the science of [[1]] appropriately...
            ACCEPTED:
            - adapting
            - adapting your behaviour
            2: ...

        Returns:
            content = {"audio_file", "plays_allowed",
                       "sentences": [{"number", "sentence", "accepted": [..]}]}
        """
        lines = [line.strip() for line in text.strip().splitlines()]
        _, i = _strip_instructions(lines)
        sentences: list[dict] = []
        collecting = False

        for line in lines[i:]:
            if not line:
                continue
            match = NUMBERED_LINE.match(line)
            if match:
                sentences.append({"number": int(match.group(1)), "sentence": match.group(2).strip(), "accepted": []})
                collecting = False
            elif line.startswith("ACCEPTED:") and sentences:
                collecting = True
            elif line.startswith("-") and sentences and collecting and line[1:].strip():
                sentences[-1]["accepted"].append(line[1:].strip())

        return {"audio_file": ctx.audio_file, "plays_allowed": DEFAULT_PLAYS_ALLOWED, "sentences": sentences}

    def _parse_checklist_and_word_choice(self, text: str, ctx: OptionContext) -> dict:
        """
        Listening em duas partes: marcar os itens ouvidos e escolher a palavra certa (A1/A2/B1/C1, exercício 2).

        Formato:
            INSTRUCTIONS: Listen to the conversation...
            PART_A_INSTRUCTIONS: Check the countries you hear.
            OPTIONS: A=Brazil | B=China | C=England | D=Japan
            SELECT_COUNT: 4
            PART_A_ANSWERS: A,B,C,D
            PART_B_INSTRUCTIONS: Choose the correct word.
            1: [[1]] is a new teacher.
            A=Annie | B=Ben
            PART_B_ANSWERS: 1=B | 2=A | ...

        SELECT_COUNT ausente ou não numérico vale 1. part_a_answers e os
        "answer" das perguntas da parte B são removidos antes de o conteúdo
        chegar ao frontend.

        Returns:
            content = {"audio_file", "plays_allowed", "part_a_instructions",
                       "options": {letra: texto}, "select_count", "part_a_answers": [letras],
                       "part_b_instructions", "part_b_questions": [{"number", "stem", "options", "answer"}]}
        """
        lines = text.splitlines()
        _, i = _strip_instructions(lines)
        content = {
            "audio_file": ctx.audio_file,
            "plays_allowed": DEFAULT_PLAYS_ALLOWED,
            "part_a_instructions": "",
            "options": {},
            "select_count": 1,
            "part_a_answers": [],
            "part_b_instructions": "",
            "part_b_questions": [],
        }
        part_b_answers: dict[str, str] = {}

        while i < len(lines):
            line = lines[i].strip()
            match = NUMBERED_LINE.match(line)
            if line.startswith("PART_A_INSTRUCTIONS:"):
                content["part_a_instructions"] = _field_value(line, "PART_A_INSTRUCTIONS:")
            elif line.startswith("OPTIONS:"):
                content["options"].update(_parse_pairs(_field_value(line, "OPTIONS:")))
            elif line.startswith("SELECT_COUNT:"):
                raw = _field_value(line, "SELECT_COUNT:")
                content["select_count"] = int(raw) if raw.isdigit() else 1
            elif line.startswith("PART_A_ANSWERS:"):
                content["part_a_answers"] = [x.strip() for x in _field_value(line, "PART_A_ANSWERS:").split(",") if x.strip()]
            elif line.startswith("PART_B_INSTRUCTIONS:"):
                content["part_b_instructions"] = _field_value(line, "PART_B_INSTRUCTIONS:")
            elif line.startswith("PART_B_ANSWERS:"):
                part_b_answers.update(_parse_pairs(_field_value(line, "PART_B_ANSWERS:")))
            elif match:
                options = _parse_pairs(lines[i + 1].strip()) if i + 1 < len(lines) else {}
                content["part_b_questions"].append({"number": int(match.group(1)), "stem": match.group(2).strip(), "options": options})
                i += 1
            i += 1

        for question in content["part_b_questions"]:
            question["answer"] = part_b_answers.get(str(question["number"]), "")
        return content

    # ── READING & USE OF ENGLISH ──────────────────────────────────────────────

    def _parse_paragraph_matching(self, text: str, ctx: OptionContext) -> dict:
        """
        Reading, associar títulos (a-d) aos parágrafos numerados de um texto (A1, exercício 1).

        Formato:
            INSTRUCTIONS: Read the email and match the letters (a-d) to the parts (1-4).
            TEXT:
            Hi Trevor,

            1  How are you? How is Australia?

            2  I'm great! My new job in Yorkshire is good. The office is downtown in
               Leeds. Leeds is a great city!

            4  Say hello to your family for me!

               Bye for now,
               Mark
            LABELS:
            a: Saying goodbye
            b: Mark's new job
            ANSWERS: a=4 | b=2 | c=1 | d=3

        Dentro de TEXT, um parágrafo começa numa linha "<número> + dois ou mais
        espaços + texto" sem indentação, e continua nas linhas seguintes até a
        uma linha vazia. As linhas não numeradas antes do primeiro parágrafo
        formam o cabeçalho (juntas com espaço); as que aparecem depois de uma
        linha vazia a seguir a um parágrafo formam o rodapé (juntas com quebra
        de linha).

        Returns:
            content = {"header", "paragraphs": [{"number", "text"}], "footer",
                       "labels": [{"letter", "text", "answer": número do parágrafo}]}
        """
        lines = text.splitlines()
        _, i = _strip_instructions(lines)
        header_lines: list[str] = []
        footer_lines: list[str] = []
        paragraphs: list[dict] = []
        labels: dict[str, str] = {}
        answers: dict[str, str] = {}
        section: str | None = None  # "text", "labels" ou None
        in_paragraph = False

        for raw_line in lines[i:]:
            stripped = raw_line.strip()
            if stripped.startswith("TEXT:"):
                section = "text"
            elif stripped.startswith("LABELS:"):
                section, in_paragraph = "labels", False
            elif stripped.startswith("ANSWERS:"):
                answers.update(_parse_pairs(_field_value(stripped, "ANSWERS:")))
                section = None
            elif section == "text":
                paragraph_match = re.match(r"^(\d+)\s{2,}(.+)$", raw_line)
                if paragraph_match:
                    paragraphs.append({"number": int(paragraph_match.group(1)), "text": paragraph_match.group(2).strip()})
                    in_paragraph = True
                elif not stripped:
                    in_paragraph = False
                elif in_paragraph:
                    paragraphs[-1]["text"] += " " + stripped
                elif not paragraphs:
                    header_lines.append(stripped)
                else:
                    footer_lines.append(stripped)
            elif section == "labels":
                label_match = re.match(r"^([a-z]):\s*(.+)$", stripped)
                if label_match:
                    labels[label_match.group(1)] = label_match.group(2).strip()

        return {
            "header": " ".join(header_lines).strip(),
            "paragraphs": paragraphs,
            "footer": "\n".join(footer_lines).strip(),
            "labels": [
                {"letter": letter, "text": description, "answer": answers.get(letter, "")}
                for letter, description in labels.items()
            ],
        }

    def _parse_multiple_choice_reading(self, text: str, ctx: OptionContext) -> dict:
        """
        Reading, texto com perguntas de escolha múltipla ou lacunas com opções.

        Formato com perguntas:
            INSTRUCTIONS: Read the text again. Choose the correct answer for each question.
            TEXT:
            HOW I FINALLY STOPPED TRANSLATING IN MY HEAD
            I'd been studying German on and off for years...
            QUESTIONS:
            1: Before moving to Leipzig, what was the writer's main problem?
            A=... | B=... | C=...
            ANSWERS: 1=B | 2=B | ...

        Formato cloze (lacunas [[N]] no texto, sem enunciado por pergunta):
            TEXT:
            ... texto com [[25]], [[26]] ...
            OPTIONS:
            25: A=... | B=... | C=...
            ANSWERS: 25=A | ...

        No formato cloze o "stem" de cada pergunta fica "". As linhas de
        TEXT são guardadas sem indentação e as linhas vazias ficam como
        quebras de parágrafo.

        Returns:
            content = {"title": "", "subtitle": "", "text",
                       "questions": [{"number", "stem", "options", "answer"}]}
        """
        lines = text.splitlines()
        _, i = _strip_instructions(lines)
        text_lines: list[str] = []
        questions: list[dict] = []
        answers: dict[str, str] = {}
        section: str | None = None  # "text", "questions", "options" ou None

        while i < len(lines):
            stripped = lines[i].strip()
            match = NUMBERED_LINE.match(stripped)
            if stripped.startswith("TEXT:"):
                section = "text"
            elif stripped.startswith("QUESTIONS:"):
                section = "questions"
            elif stripped.startswith("OPTIONS:"):
                section = "options"
            elif stripped.startswith("ANSWERS:"):
                answers.update(_parse_pairs(_field_value(stripped, "ANSWERS:")))
                section = None
            elif section == "text":
                text_lines.append(stripped)
            elif section == "options" and match:
                questions.append({"number": int(match.group(1)), "stem": "", "options": _parse_pairs(match.group(2))})
            elif section == "questions" and match:
                options = _parse_pairs(lines[i + 1].strip()) if i + 1 < len(lines) else {}
                questions.append({"number": int(match.group(1)), "stem": match.group(2).strip(), "options": options})
                i += 1
            i += 1

        for question in questions:
            question["answer"] = answers.get(str(question["number"]), "")
        return {"title": "", "subtitle": "", "text": "\n".join(text_lines).strip(), "questions": questions}

    def _parse_grammar_multiple_choice(self, text: str, ctx: OptionContext) -> dict:
        """
        Reading, frases soltas com uma lacuna e opções.

        Usado para gramática e vocabulário em contexto. Quando a fonte é um
        texto corrido, cada pergunta leva o excerto necessário no próprio
        enunciado.

        Formato:
            INSTRUCTIONS: Read the sentences... Choose the best answer for each space.
            QUESTIONS:
            1: Hello, my name's Joe, and I [[1]] from London.
            A='m | B='s | C='re
            ANSWERS: 1=A | 2=A | ...

        Returns:
            content = {"questions": [{"number", "stem", "options", "answer"}]}
        """
        lines = text.splitlines()
        _, start = _strip_instructions(lines)
        questions, answers = _questions_with_options(lines, start)
        for question in questions:
            question["answer"] = answers.get(str(question["number"]), "")
        return {"questions": questions}

    def _parse_letter_completion(self, text: str, ctx: OptionContext) -> dict:
        """
        Reading, completar palavras de que só é dada a primeira letra (exercício 4).

        O padrão de traços fica no enunciado como indicação visual; a
        resposta é a palavra ou expressão completa.

        Formato:
            INSTRUCTIONS: ... The first letter is already there.
            QUESTIONS:
            1: My friend Alex is American - he's from a city in t_ _ U._.
            ANSWERS: 1=the U.S. | 2=China | ...

        Returns:
            content = {"questions": [{"number", "stem", "answer"}]}
        """
        return {"questions": self._numbered_with_answers(text, "stem")}

    # ── WRITING ───────────────────────────────────────────────────────────────

    def _parse_sentence_mechanics(self, text: str, ctx: OptionContext) -> dict:
        """
        Writing, corrigir frases (A1, A2 e B1, exercício 1): maiúsculas e
        pontuação no A1/A2, erros de gramática, ortografia e pontuação no B1.

        Formato:
            INSTRUCTIONS: Add capital letters and punctuation to each sentence.
            QUESTIONS:
            1: hes carlos ferreira and hes brazilian
            6: he likes languages movies and jazz
            ANSWERS: 1=He's Carlos Ferreira and he's Brazilian. | 6=He likes languages, movies, and jazz.
            ACCEPTED: 1=He's Carlos Ferreira, and he's Brazilian. | 6=He likes languages, movies and jazz.

        ANSWERS dá a resposta de referência de cada frase. ACCEPTED é
        opcional e junta outras respostas também correctas; o mesmo número
        pode repetir-se para várias alternativas.

        Raises:
            ValueError: ACCEPTED refere um número que não está em QUESTIONS.

        Returns:
            content = {"questions": [{"number", "original", "answer", "accepted"}]},
            com "accepted" = [answer] seguido das alternativas, sem repetidos.
        """
        questions = self._numbered_with_answers(text, "original")
        accepted_line = _find_field([line.strip() for line in text.splitlines()], "ACCEPTED:")
        alternatives = _parse_repeated_pairs(accepted_line or "")
        numbers = {str(q["number"]) for q in questions}
        unknown = sorted(set(alternatives) - numbers)
        if unknown:
            raise ValueError(f"ACCEPTED refere frases que não existem: {', '.join(unknown)}")
        for q in questions:
            accepted = [q["answer"]] if q["answer"] else []
            for value in alternatives.get(str(q["number"]), []):
                if value and value not in accepted:
                    accepted.append(value)
            q["accepted"] = accepted
        return {"questions": questions}

    def _parse_sentence_rewrite(self, text: str, ctx: OptionContext) -> dict:
        """
        Writing, reescrever frases segundo a instrução (C1, exercício 1: tornar
        frases directas mais diplomáticas). A resposta é livre e é avaliada pelo
        LLM (services/ai/engines/sentence_rewrite_scoring.py).

        Formato:
            INSTRUCTIONS: Rewrite each blunt or overly direct sentence so it ...
            QUESTIONS:
            1: You're wrong about that.
            ANSWERS: 1=I'm not sure I'd agree with that. | ...

        ANSWERS dá um exemplo de reescrita aceitável, não a única resposta certa.

        Returns:
            content = {"questions": [{"number", "original", "answer"}]}
        """
        return {"questions": self._numbered_with_answers(text, "original")}

    def _parse_guided_personal_writing(self, text: str, ctx: OptionContext) -> dict:
        """
        Writing, texto livre com uma tarefa e tópicos opcionais.

        Serve dois exercise_type com o mesmo formato:
          - guided_personal_writing: os tópicos dizem o que a resposta tem de
            incluir (A1–B2);
          - personal_writing: sem tópicos de conteúdo, ou tópicos que são só
            uma escolha de tema (C1/C2).

        Formato:
            INSTRUCTIONS: This is a free writing task.
            TASK: Write a **personal profile** about yourself **(4-6 sentences)**. Include:
            - your name and where you're from
            - your job
            WORD_COUNT: 25 words or more

        Os tópicos são as linhas "- " depois de TASK e antes de WORD_COUNT.
        O conteúdo tem a forma de guided_email do exame, para o frontend
        reutilizar o mesmo componente.

        Returns:
            content = {"context": "", "task", "notes": [..] ou None, "source": None, "word_count"}
        """
        lines = text.splitlines()
        _, i = _strip_instructions(lines)
        task = ""
        word_count = ""
        notes: list[str] = []
        in_task_bullets = False

        for raw_line in lines[i:]:
            line = raw_line.strip()
            if line.startswith("TASK:"):
                task = _field_value(line, "TASK:")
                in_task_bullets = True
            elif line.startswith("WORD_COUNT:"):
                word_count = _field_value(line, "WORD_COUNT:")
                in_task_bullets = False
            elif in_task_bullets and line.startswith("-"):
                notes.append(line.lstrip("-").strip())

        return {"context": "", "task": task, "notes": notes or None, "source": None, "word_count": word_count}

    def _parse_message_reply(self, text: str, ctx: OptionContext) -> dict:
        """
        Writing, responder a uma mensagem recebida (B1, exercício 2).

        Formato:
            INSTRUCTIONS: This is a free writing task.
            SOURCE_FROM: Paul
            SOURCE_TEXT:
            Hi Maria,
            Hope you're having a nice holiday. Tell me all about it!
            TASK: Reply to the message above (4-6 sentences). Include:
            - a description of your holiday
            WORD_COUNT: 30 words or more

        SOURCE_TEXT continua até ao próximo campo reconhecido e preserva
        linhas vazias como quebras de parágrafo. Linhas "- " só contam como
        tópicos depois de TASK; antes disso fazem parte do SOURCE_TEXT. O
        tipo da mensagem é sempre "email" e "to" fica vazio.

        Returns:
            content = {"context": "", "task", "notes": [..] ou None,
                       "source": {"type": "email", "from", "to": "", "text"} ou None, "word_count"}
        """
        lines = [line.strip() for line in text.strip().splitlines()]
        _, i = _strip_instructions(lines)
        task = ""
        word_count = ""
        notes: list[str] = []
        source: dict | None = None
        source_text_lines: list[str] = []
        in_source_text = False

        def ensure_source() -> dict:
            """Cria o dicionário da mensagem na primeira vez que um campo SOURCE_* aparece."""
            nonlocal source
            if source is None:
                source = {"type": "email", "from": "", "to": "", "text": ""}
            return source

        for line in lines[i:]:
            if not line:
                if in_source_text:
                    source_text_lines.append("")
            elif line.startswith("TASK:"):
                task = _field_value(line, "TASK:")
                in_source_text = False
            elif line.startswith("WORD_COUNT:"):
                word_count = _field_value(line, "WORD_COUNT:")
                in_source_text = False
            elif line.startswith("SOURCE_FROM:"):
                ensure_source()["from"] = _field_value(line, "SOURCE_FROM:")
                in_source_text = False
            elif line.startswith("SOURCE_TEXT:"):
                ensure_source()
                in_source_text = True
                if _field_value(line, "SOURCE_TEXT:"):
                    source_text_lines.append(_field_value(line, "SOURCE_TEXT:"))
            elif line.startswith("-") and task:
                notes.append(line.lstrip("-").strip())
                in_source_text = False
            elif in_source_text:
                source_text_lines.append(line)

        if source is not None:
            source["text"] = "\n".join(source_text_lines).strip()

        return {"context": "", "task": task, "notes": notes or None, "source": source, "word_count": word_count}

    def _parse_key_word_transformation(self, text: str, ctx: OptionContext) -> dict:
        """
        Reading, reescrever uma frase com uma palavra-chave (B1/B2/C1/C2, exercício 1).

        Formato (por pergunta):
            1: To this day, I can't pronounce certain sounds in French...
            KEYWORD: still                   (opcional — o B1 não tem)
            TEMPLATE: Despite having had a lot of lessons, ........... pronounce certain sounds!
            ACCEPTED:
            - I still can't
            - I still cannot

        Uma resposta em duas partes pontuadas separadamente usa
        PART_1_ACCEPTED e PART_2_ACCEPTED em vez de ACCEPTED. Uma linha
        "ANSWER: ..." é nota humana e é ignorada.

        Returns:
            content = {"questions": [{"number", "sentence", "keyword", "template",
                                      "accepted", "part_1_accepted", "part_2_accepted"}]}
        """
        lines = [line.strip() for line in text.strip().splitlines()]
        _, i = _strip_instructions(lines)
        questions: list[dict] = []
        collecting: str | None = None  # chave da lista que as linhas "- " estão a preencher
        list_headers = {"ACCEPTED:": "accepted", "PART_1_ACCEPTED:": "part_1_accepted", "PART_2_ACCEPTED:": "part_2_accepted"}

        for line in lines[i:]:
            if not line:
                continue
            match = NUMBERED_LINE.match(line)
            header = next((key for prefix, key in list_headers.items() if line.startswith(prefix)), None)
            if match:
                questions.append({
                    "number": int(match.group(1)),
                    "sentence": match.group(2).strip(),
                    "keyword": "",
                    "template": "",
                    "accepted": [],
                    "part_1_accepted": [],
                    "part_2_accepted": [],
                })
                collecting = None
            elif line.startswith("ANSWER:"):
                collecting = None
            elif not questions:
                continue
            elif line.startswith("KEYWORD:"):
                questions[-1]["keyword"] = _field_value(line, "KEYWORD:")
                collecting = None
            elif line.startswith("TEMPLATE:"):
                questions[-1]["template"] = _field_value(line, "TEMPLATE:")
                collecting = None
            elif header:
                collecting = header
            elif line.startswith("-") and collecting and line[1:].strip():
                questions[-1][collecting].append(line[1:].strip())

        return {"questions": questions}

    # ── PARTILHADO ────────────────────────────────────────────────────────────

    def _numbered_with_answers(self, text: str, text_key: str) -> list[dict]:
        """
        Lê linhas "N: texto" e a linha "ANSWERS:", sem opções.

        Args:
            text:     conteúdo do ficheiro.
            text_key: chave onde o texto de cada linha é gravado.

        Returns:
            [{"number", <text_key>, "answer"}] pela ordem do ficheiro.
        """
        lines = text.splitlines()
        _, start = _strip_instructions(lines)
        items: list[dict] = []
        answers: dict[str, str] = {}
        for raw_line in lines[start:]:
            line = raw_line.strip()
            match = NUMBERED_LINE.match(line)
            if line.startswith("ANSWERS:"):
                answers.update(_parse_pairs(_field_value(line, "ANSWERS:")))
            elif match:
                items.append({"number": int(match.group(1)), text_key: match.group(2).strip()})
        for item in items:
            item["answer"] = answers.get(str(item["number"]), "")
        return items


# Parser de cada exercise_type. handle() confirma, antes de importar, que
# todos os tipos usados em DEFAULT_EXERCISE_TYPES e LEVEL_EXERCISE_TYPES
# estão aqui.
PARSERS: dict[str, Callable[[Command, str, OptionContext], dict]] = {
    # Speaking
    "interview_and_picture_discussion": Command._parse_interview_and_picture_discussion,
    "discussion_and_advice": Command._parse_discussion_and_advice,
    "photo_discussion_task": Command._parse_photo_discussion_task,
    # Listening
    "multiple_choice_long": Command._parse_multiple_choice_long,
    "multiple_choice_short_extracts": Command._parse_multiple_choice_short_extracts,
    "sentence_completion": Command._parse_sentence_completion,
    "checklist_and_word_choice": Command._parse_checklist_and_word_choice,
    # Reading & Use of English
    "paragraph_matching": Command._parse_paragraph_matching,
    "multiple_choice_reading": Command._parse_multiple_choice_reading,
    "grammar_multiple_choice": Command._parse_grammar_multiple_choice,
    "letter_completion": Command._parse_letter_completion,
    "key_word_transformation": Command._parse_key_word_transformation,
    # Writing
    "sentence_mechanics": Command._parse_sentence_mechanics,
    "sentence_rewrite": Command._parse_sentence_rewrite,
    "guided_personal_writing": Command._parse_guided_personal_writing,
    "personal_writing": Command._parse_guided_personal_writing,
    "message_reply": Command._parse_message_reply,
}

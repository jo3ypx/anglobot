"""
Comando de gestão: load_exam_exercises

Importa os exercícios do exame de nível (ExamExercise) a partir dos
ficheiros de texto em api/fixtures/dashboard/roadmap/level_exam/.

Estrutura de pastas:

    level_exam/<NÍVEL>/<variante>/<módulo>/exercise_<parte>/option_<n>/option_<n>.txt

    - <NÍVEL>     A1, A2, B1, B2, C1 ou C2 (ExamExercise.level).
    - <variante>  uk ou us (gravado em maiúsculas em ExamExercise.variant).
    - <módulo>    listening, reading_use_of_english, writing ou speaking.
    - <parte>     número do exercício dentro do módulo (ExamExercise.part).
    - <n>         número da opção alternativa desse exercício
                  (ExamExercise.number). Cada sessão de exame sorteia uma
                  opção por parte.

A media de cada opção (áudio, imagens) vive na mesma pasta option_<n>/
que o .txt. EXAM_MEDIA_ROOT aponta para level_exam/, por isso todos os
caminhos de media gravados no conteúdo são relativos a essa raiz e
incluem sempre a subpasta option_<n>/ — o frontend usa-os tal como vêm,
sem saber que opção foi sorteada.

Resolução do tipo de exercício: DEFAULT_EXERCISE_TYPES define o formato
de B2/C1/C2 por módulo e parte; LEVEL_EXERCISE_TYPES sobrepõe as partes
cujo formato é diferente num nível concreto. O tipo resolvido escolhe o
parser (PARSERS) e é gravado em exercise_type — os dois vêm sempre da
mesma decisão. Uma combinação sem tipo definido é reportada como erro e
não é importada.

Uso:
    python manage.py load_exam_exercises
    python manage.py load_exam_exercises --level C2 --variant uk
    python manage.py load_exam_exercises --level C2 --module listening --dry-run
    python manage.py load_exam_exercises --module reading_use_of_english --overwrite
    python manage.py load_exam_exercises --level C2 --module listening --flush

Por omissão, exercícios que já existem na BD (mesmo nível, variante,
módulo, parte e opção) são saltados. --overwrite actualiza-os. --flush
apaga primeiro, sem confirmação, os ExamExercise abrangidos pelos
filtros --level/--variant/--module (para apagar com confirmação e filtros
mais finos existe flush_exam_exercises).
"""
from __future__ import annotations

import itertools
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from ._image_alts import load_image_alts

# Raiz das fixtures de texto do exame. Coincide com settings.EXAM_MEDIA_ROOT,
# que serve a media que vive ao lado dos .txt.
FIXTURES_DIR = Path(settings.BASE_DIR) / "api" / "fixtures" / "dashboard" / "roadmap" / "level_exam"

# Número de vezes que o candidato pode ouvir cada áudio de Listening.
# Gravado em content["plays_allowed"] e aplicado pelo frontend.
DEFAULT_PLAYS_ALLOWED = 2

# Tipo de exercício por módulo e parte no formato B2 First / C1 Advanced /
# C2 Proficiency. É o ponto de partida para todos os níveis; as partes com
# formato próprio num nível estão em LEVEL_EXERCISE_TYPES.
DEFAULT_EXERCISE_TYPES: dict[str, dict[int, str]] = {
    "listening": {
        1: "multiple_choice_extracts",
        2: "sentence_completion",
        3: "multiple_choice_long",
        4: "multiple_matching",
    },
    "reading_use_of_english": {
        1: "multiple_choice_cloze",
        2: "open_cloze",
        3: "word_formation",
        4: "key_word_transformation",
        5: "multiple_choice_reading",
    },
    "writing": {
        1: "essay",
        2: "writing_task_choice",
    },
    "speaking": {
        1: "interview",
        2: "long_turn",
        3: "collaborative_task",
    },
}

# Partes cujo formato num nível difere de DEFAULT_EXERCISE_TYPES, por
# nível → módulo → parte. Prevalece sobre o default. Reflecte a estrutura
# real das provas (A1 e A2 Key, B1 Preliminary, B2 First, C1 Advanced).
LEVEL_EXERCISE_TYPES: dict[str, dict[str, dict[int, str]]] = {
    "A1": {
        "listening": {
            1: "multiple_choice_long",
            2: "multiple_matching_simple",
            4: "multiple_select",
        },
        "reading_use_of_english": {
            2: "multiple_choice_reading",
            3: "reading_multiple_matching",
            4: "grammar_multiple_choice",
        },
        "writing": {
            1: "guided_email",
            2: "guided_personal_writing",
        },
        "speaking": {
            2: "picture_discussion_description",
        },
    },
    "A2": {
        "listening": {
            1: "picture_multiple_choice",
            2: "note_completion",
            4: "multiple_choice_short_extracts",
            5: "simple_matching",
        },
        "reading_use_of_english": {
            1: "reading_short_texts",
            2: "reading_multiple_matching",
            3: "multiple_choice_reading",
            4: "multiple_choice_cloze",
            5: "open_cloze",
        },
        "writing": {
            1: "guided_email",
            2: "picture_story",
        },
        "speaking": {
            2: "picture_discussion",
        },
    },
    "B1": {
        "listening": {
            1: "picture_multiple_choice",
            2: "multiple_choice_context_items",
            3: "listening_gap_fill",
            4: "multiple_choice_long",
        },
        "reading_use_of_english": {
            1: "reading_short_texts",
            2: "reading_multiple_matching_options",
            3: "multiple_choice_reading",
            4: "reading_gapped_text_options",
            5: "multiple_choice_cloze",
        },
        "writing": {
            1: "email_with_notes",
        },
        "speaking": {
            2: "picture_discussion_description",
            3: "illustrated_collaborative_task",
        },
    },
    "B2": {
        "listening": {
            1: "multiple_choice_short_extracts",
            3: "multiple_matching_simple",
            4: "multiple_choice_long",
        },
        "writing": {
            1: "essay_notes",
        },
    },
    "C1": {
        "writing": {
            1: "essay_notes_opinions",
        },
    },
}

# Palavras usadas nos marcadores "EXTRACT ONE:" / "TASK_ONE_PROMPT:" e o
# número correspondente.
NUMBER_WORDS = {"ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4, "FIVE": 5}

# Marcador de imagem nos .txt: "[[IMAGE:ficheiro.png]]". O grupo 1 é o nome
# do ficheiro, relativo à pasta da opção.
IMAGE_MARKER = re.compile(r"\[\[IMAGE:\s*([^\]]+?)\s*\]\]")

# Linha de pergunta ou item numerado: "12: texto". Grupo 1 = número,
# grupo 2 = texto.
NUMBERED_LINE = re.compile(r"^(\d+):\s*(.+)$")

# Cabeçalho de item sem texto na mesma linha: "12:".
NUMBERED_HEADER = re.compile(r"^(\d+):$")

# Marcador de lacuna num texto corrido: "[[12]]".
GAP_MARKER = re.compile(r"\[\[(\d+)\]\]")

# Extensões procuradas, por esta ordem, quando o .txt do Long Turn indica
# só a etiqueta da foto (ex: "1A") sem extensão.
PHOTO_EXTENSIONS = ("jpeg", "jpg", "png", "webp")


# ─── CONTEXTO DE UMA OPÇÃO ────────────────────────────────────────────────────

@dataclass(frozen=True)
class OptionContext:
    """
    Tudo o que um parser precisa de saber sobre a opção que está a ler,
    além do texto do ficheiro.

    Atributos:
        level:      nível CEFR em maiúsculas (ex: "B1").
        variant:    variante em minúsculas, tal como a pasta (ex: "uk").
        module:     nome do módulo (ex: "listening").
        part:       número do exercício (pasta exercise_<part>).
        number:     número da opção (pasta option_<number>).
        media_base: caminho da pasta da opção relativo a EXAM_MEDIA_ROOT
                    (ex: "B1/uk/listening/exercise_1/option_2"). Todos os
                    caminhos de media gravados começam por aqui.
    """

    level: str
    variant: str
    module: str
    part: int
    number: int
    media_base: str

    @property
    def media_dir(self) -> Path:
        """Pasta absoluta da opção em disco, usada para confirmar que a media existe."""
        return Path(settings.EXAM_MEDIA_ROOT) / self.media_base

    @property
    def audio_file(self) -> str:
        """Áudio único da opção: "<media_base>/option_<n>.mp3"."""
        return f"{self.media_base}/option_{self.number}.mp3"

    def item_audio_file(self, item_number: int) -> str:
        """Áudio próprio de um item numerado: "<media_base>/option_<n>_<item>.mp3"."""
        return f"{self.media_base}/option_{self.number}_{item_number}.mp3"

    def extract_audio_file(self, extract_number: int) -> str:
        """Áudio de um extracto: "<media_base>/option_<n>_extract_<extracto>.mp3"."""
        return f"{self.media_base}/option_{self.number}_extract_{extract_number}.mp3"


# ─── HELPERS DE PARSING ───────────────────────────────────────────────────────

def _exercise_type_for(module: str, part: int, level: str) -> str | None:
    """
    Tipo de exercício de uma parte num nível.

    Consulta primeiro LEVEL_EXERCISE_TYPES[level][module][part] e, se não
    houver entrada, DEFAULT_EXERCISE_TYPES[module][part].

    Args:
        module: nome do módulo.
        part:   número do exercício.
        level:  nível CEFR em maiúsculas.

    Returns:
        O exercise_type, ou None quando a combinação não tem formato
        definido (o chamador trata isso como erro).
    """
    level_type = LEVEL_EXERCISE_TYPES.get(level, {}).get(module, {}).get(part)
    if level_type:
        return level_type
    return DEFAULT_EXERCISE_TYPES.get(module, {}).get(part)


def _split_lines(text: str) -> list[str]:
    """
    Parte o conteúdo do ficheiro em linhas sem espaços nas pontas.

    Remove também linhas vazias no início e no fim do ficheiro (strip ao
    texto inteiro), mas preserva linhas vazias interiores como "" — alguns
    parsers usam-nas para separar parágrafos ou fechar secções. Os \\r de
    ficheiros com fim de linha Windows são removidos pelo strip.
    """
    return [line.strip() for line in text.strip().splitlines()]


def _strip_instructions(lines: list[str]) -> tuple[str, int]:
    """
    Lê a linha "INSTRUCTIONS: ..." quando é a primeira linha do ficheiro.

    Args:
        lines: linhas do ficheiro (a primeira já sem espaços nas pontas).

    Returns:
        (instruções, índice da primeira linha a processar a seguir). Sem
        linha INSTRUCTIONS no topo, devolve ("", 0).
    """
    if lines and lines[0].startswith("INSTRUCTIONS:"):
        return lines[0].replace("INSTRUCTIONS:", "", 1).strip(), 1
    return "", 0


def _field_value(line: str, field: str) -> str:
    """Valor de uma linha "CAMPO: valor" — remove a primeira ocorrência de "CAMPO:" e os espaços."""
    return line.replace(field, "", 1).strip()


def _parse_answers_line(line: str) -> dict[int, str]:
    """
    Lê uma linha de gabarito "ANSWERS: 1=A | 2=B | ...".

    O prefixo "ANSWERS:" é opcional (a mesma função lê linhas de
    continuação só com pares). Pares cujo número não é inteiro são
    ignorados.

    Returns:
        {número da pergunta: resposta tal como escrita}.
    """
    result: dict[int, str] = {}
    for pair in line.replace("ANSWERS:", "").strip().split("|"):
        pair = pair.strip()
        if "=" not in pair:
            continue
        key, value = pair.split("=", 1)
        try:
            result[int(key.strip())] = value.strip()
        except ValueError:
            continue
    return result


def _parse_inline_options(line: str) -> dict[str, str]:
    """
    Lê uma linha de opções "A=texto | B=texto | C=texto".

    Returns:
        {letra: texto}, pela ordem em que aparecem. Segmentos sem "=" são
        ignorados.
    """
    options: dict[str, str] = {}
    for segment in line.split("|"):
        segment = segment.strip()
        if "=" in segment:
            key, value = segment.split("=", 1)
            options[key.strip()] = value.strip()
    return options


def _options_from_next_line(lines: list[str], i: int) -> tuple[dict[str, str], int]:
    """
    Lê as opções que estão na linha a seguir a uma pergunta.

    Args:
        lines: linhas do ficheiro.
        i:     índice da linha da pergunta.

    Returns:
        (opções, índice da próxima linha a processar). Se a pergunta é a
        última linha do ficheiro, devolve ({}, i + 1). Caso contrário
        consome sempre a linha seguinte, mesmo que não tenha opções.
    """
    if i + 1 < len(lines):
        return _parse_inline_options(lines[i + 1]), i + 2
    return {}, i + 1


def _expand_answer_variants(raw_answer: str) -> list[str]:
    """
    Expande uma resposta de gabarito em todas as formas aceites.

    A notação dos ficheiros tem três operadores, aplicados por esta ordem:

    1. ";" separa respostas completas e independentes.
       "birthplace;place of birth" -> "birthplace", "place of birth".
    2. "(...)" marca texto opcional: gera a variante com e sem ele.
       "(world) population" -> "world population", "population".
    3. "/" dentro de uma palavra dá alternativas para essa posição, e
       todas as combinações entre posições são geradas.
       "building/construction material" -> "building material",
       "construction material".

    Cada variante é passada a minúsculas, com espaços consecutivos
    reduzidos a um. Duplicados são removidos mantendo a primeira
    ocorrência. O scoring compara a resposta do candidato, normalizada da
    mesma forma, com esta lista.

    Args:
        raw_answer: resposta tal como escrita no ficheiro. "" dá [].

    Returns:
        Lista de variantes normalizadas, sem repetições.
    """

    def expand_parens(phrase: str) -> list[str]:
        """Todas as combinações com e sem cada grupo "(...)", recursivamente."""
        match = re.search(r"\(([^)]*)\)", phrase)
        if not match:
            return [phrase]
        before, optional, after = phrase[: match.start()], match.group(1), phrase[match.end():]
        results: list[str] = []
        for variant in (before + optional + after, before + after):
            results.extend(expand_parens(variant))
        return results

    def expand_slashes(phrase: str) -> list[str]:
        """Produto cartesiano das alternativas "a/b" de cada palavra."""
        tokens = phrase.split()
        if not tokens:
            return [phrase]
        return [" ".join(combo) for combo in itertools.product(*(tok.split("/") for tok in tokens))]

    variants: list[str] = []
    seen: set[str] = set()
    for whole_phrase in raw_answer.split(";"):
        for paren_variant in expand_parens(whole_phrase):
            for slash_variant in expand_slashes(paren_variant):
                normalized = re.sub(r"\s+", " ", slash_variant).strip().lower()
                if normalized and normalized not in seen:
                    seen.add(normalized)
                    variants.append(normalized)
    return variants


def _discover_option_files(exercise_dir: Path) -> list[tuple[Path, int, Path]]:
    """
    Encontra os ficheiros de opção de um exercício.

    Procura subpastas "option_<n>/" que contenham "option_<n>.txt".

    Args:
        exercise_dir: pasta exercise_<parte>/.

    Returns:
        Lista de (ficheiro .txt, número da opção, pasta onde está a media
        dessa opção), ordenada pelo nome da pasta. Vazia se não houver
        nada para importar.
    """
    results: list[tuple[Path, int, Path]] = []
    for option_dir in sorted(exercise_dir.glob("option_*")):
        match = re.match(r"option_(\d+)$", option_dir.name)
        if not option_dir.is_dir() or not match:
            continue
        number = int(match.group(1))
        txt_file = option_dir / f"option_{number}.txt"
        if txt_file.exists():
            results.append((txt_file, number, option_dir))

    return results


# ─── COMANDO ──────────────────────────────────────────────────────────────────

class Command(BaseCommand):
    """
    Percorre as pastas de fixtures do exame de nível, interpreta cada
    ficheiro de opção com o parser do seu tipo e grava os ExamExercise.
    """
    help = "Importa exercícios do exame de nível dos ficheiros TXT para ExamExercise"

    def add_arguments(self, parser):
        """Filtros de âmbito (--level/--variant/--module) e modos --dry-run/--overwrite/--flush."""
        parser.add_argument("--level", default=None, help="Filtrar por nível (ex: C2)")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--module", default=None, help="Filtrar por módulo (ex: listening)")
        parser.add_argument(
            "--dry-run", action="store_true",
            help="Parseia e mostra o que seria importado, sem gravar nada",
        )
        parser.add_argument(
            "--overwrite", action="store_true",
            help="Actualiza exercícios que já existem (por omissão são saltados)",
        )
        parser.add_argument(
            "--flush", action="store_true",
            help=(
                "Apaga, sem confirmação, os ExamExercise abrangidos por "
                "--level/--variant/--module antes de importar"
            ),
        )

    def handle(self, *args, **options):
        """
        Percorre FIXTURES_DIR, parseia cada opção e grava-a em ExamExercise.

        Cada ficheiro é tratado de forma independente: um erro de leitura,
        de parsing ou um tipo não definido conta como erro, é reportado em
        stderr e o comando continua com o ficheiro seguinte. No fim mostra
        o total de criados, actualizados, saltados e erros.
        """
        from api.models.exam.level_exam import ExamExercise

        dry_run = options["dry_run"]
        overwrite = options["overwrite"]
        do_flush = options["flush"]
        filter_level = options["level"].upper() if options["level"] else None
        filter_variant = options["variant"].lower() if options["variant"] else None
        filter_module = options["module"].lower() if options["module"] else None

        if not FIXTURES_DIR.exists():
            raise CommandError(f"Pasta de fixtures não encontrada: {FIXTURES_DIR}")

        if do_flush and not dry_run:
            qs = ExamExercise.objects.all()
            if filter_level:
                qs = qs.filter(level=filter_level)
            if filter_variant:
                qs = qs.filter(variant=filter_variant.upper())
            if filter_module:
                qs = qs.filter(module=filter_module)
            deleted_count, _ = qs.delete()
            self.stdout.write(self.style.WARNING(f"FLUSH — {deleted_count} exercício(s) eliminado(s)"))

        created = updated = skipped = errors = 0

        for level_dir in sorted(p for p in FIXTURES_DIR.iterdir() if p.is_dir()):
            level = level_dir.name.upper()
            if filter_level and level != filter_level:
                continue

            for variant_dir in sorted(p for p in level_dir.iterdir() if p.is_dir()):
                variant = variant_dir.name.lower()
                if filter_variant and variant != filter_variant:
                    continue

                for module_dir in sorted(p for p in variant_dir.iterdir() if p.is_dir()):
                    module = module_dir.name.lower()
                    if filter_module and module != filter_module:
                        continue

                    for exercise_dir in sorted(p for p in module_dir.iterdir() if p.is_dir()):
                        match = re.match(r"exercise_(\d+)$", exercise_dir.name)
                        if not match:
                            continue
                        part = int(match.group(1))

                        exercise_type = _exercise_type_for(module, part, level)
                        option_entries = _discover_option_files(exercise_dir)

                        if option_entries and exercise_type not in PARSERS:
                            self.stderr.write(self.style.ERROR(
                                f"  ERRO {level} {variant.upper()} {module} exercise_{part}: "
                                f"sem tipo de exercício definido para esta parte "
                                f"(tipo resolvido: {exercise_type!r}) — {len(option_entries)} opção(ões) ignorada(s)"
                            ))
                            errors += len(option_entries)
                            continue

                        for option_file, number, media_dir in option_entries:
                            media_base = (
                                f"{level}/{variant}/{module}/{exercise_dir.name}/{media_dir.name}"
                            )
                            ctx = OptionContext(
                                level=level, variant=variant, module=module,
                                part=part, number=number, media_base=media_base,
                            )
                            label = f"{level} {variant.upper()} {module} exercise_{part} option_{number}"

                            try:
                                text = option_file.read_text(encoding="utf-8")
                                content, instructions = PARSERS[exercise_type](self, text, ctx)
                                # As descrições das imagens (image_alt.json, _image_alts.py).
                                alts = load_image_alts(option_file.parent, ctx.media_base, ctx.media_dir)
                                if alts:
                                    content["image_alts"] = alts
                            except Exception as exc:  # noqa: BLE001 — reportado e contado, não interrompe o import
                                self.stderr.write(self.style.ERROR(f"  ERRO a parsear {option_file}: {exc}"))
                                errors += 1
                                continue

                            if dry_run:
                                self.stdout.write(f"  [DRY-RUN] {label} — {exercise_type}")
                                created += 1
                                continue

                            lookup = {
                                "level": level, "variant": variant.upper(),
                                "module": module, "part": part, "number": number,
                            }
                            if not overwrite and not do_flush and ExamExercise.objects.filter(**lookup).exists():
                                self.stdout.write(f"  SKIP {label}")
                                skipped += 1
                                continue

                            _, was_created = ExamExercise.objects.update_or_create(
                                **lookup,
                                defaults={
                                    "exercise_type": exercise_type,
                                    "instructions": instructions,
                                    "content": content,
                                    "active": True,
                                },
                            )
                            if was_created:
                                self.stdout.write(self.style.SUCCESS(f"  CREATE {label}"))
                                created += 1
                            else:
                                self.stdout.write(self.style.WARNING(f"  UPDATE {label}"))
                                updated += 1

        self.stdout.write("")
        if dry_run:
            self.stdout.write(self.style.SUCCESS(
                f"[DRY-RUN] {created} exercício(s) seriam importados, {errors} erro(s)"
            ))
        else:
            self.stdout.write(self.style.SUCCESS(
                f"✓ Concluído — {created} criados, {updated} actualizados, "
                f"{skipped} saltados, {errors} erros"
            ))

    # ── MEDIA ─────────────────────────────────────────────────────────────────

    def _media_path(self, ctx: OptionContext, filename: str, label: str = "") -> str:
        """
        Caminho de um ficheiro de media da opção, relativo a EXAM_MEDIA_ROOT.

        Confirma que o ficheiro existe em disco e, se não existir, escreve
        um aviso em stderr — o caminho é devolvido na mesma, para o
        exercício ficar importado e o problema visível no output do
        comando.

        Args:
            ctx:      contexto da opção.
            filename: nome do ficheiro relativo à pasta da opção.
            label:    identificação opcional para o aviso (ex: "1A").

        Returns:
            "<media_base>/<filename>".
        """
        filename = filename.strip()
        if not (ctx.media_dir / filename).exists():
            where = f" para \"{label}\"" if label else ""
            self.stderr.write(self.style.WARNING(
                f"    ⚠ Imagem em falta{where}: {ctx.media_dir / filename} não existe "
                f"(declarada no .txt como [[IMAGE:{filename}]])"
            ))
        return f"{ctx.media_base}/{filename}"

    def _resolve_image_markers(self, line: str, ctx: OptionContext) -> str:
        """
        Reescreve cada "[[IMAGE:ficheiro]]" de uma linha para
        "[[IMAGE:<media_base>/ficheiro]]", validando cada ficheiro com
        _media_path. O resto da linha fica igual.
        """
        return IMAGE_MARKER.sub(lambda m: f"[[IMAGE:{self._media_path(ctx, m.group(1))}]]", line)

    def _extract_images(self, text: str, ctx: OptionContext) -> tuple[str, str]:
        """
        Retira os marcadores "[[IMAGE:ficheiro]]" de um texto.

        Todos os ficheiros referidos são validados com _media_path. Os
        formatos que usam este helper têm uma imagem por linha; se houver
        mais do que uma, fica a última.

        Returns:
            (caminho da última imagem ou "" se não houver marcador,
            texto sem marcadores e sem espaços nas pontas).
        """
        image = ""
        for match in IMAGE_MARKER.finditer(text):
            image = self._media_path(ctx, match.group(1))
        return image, IMAGE_MARKER.sub("", text).strip()

    # ── LISTENING ─────────────────────────────────────────────────────────────

    def _parse_multiple_choice_extracts(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Listening, extractos com perguntas de escolha múltipla (C1/C2, parte 1).

        Vários extractos curtos, cada um com o seu áudio, contexto e
        perguntas A/B/C.

        Formato:
            INSTRUCTIONS: ...
            EXTRACT ONE:            (ou "EXTRACT 1:")
            CONTEXT: You hear two friends talking about...
            1: What does the man say about...?
            A=... | B=... | C=...
            2: ...
            A=... | B=... | C=...
            EXTRACT TWO:
            ...
            ANSWERS: 1=A | 2=C | ...

        Media: "option_<n>_extract_<extracto>.mp3" por extracto.

        Returns:
            content = {
                "audio_file": áudio da opção (não usado quando há extractos),
                "plays_allowed": int,
                "extracts": [{"number", "context", "audio_file",
                              "questions": [{"number", "stem", "options": {letra: texto}, "answer"}]}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        extracts: list[dict] = []
        answers: dict[int, str] = {}
        current_extract: dict | None = None

        while i < len(lines):
            line = lines[i]

            if line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                i += 1
                continue

            match = re.match(r"EXTRACT\s+(ONE|TWO|THREE|FOUR|FIVE|\d+)\s*:", line, re.I)
            if match:
                word = match.group(1).upper()
                extract_number = NUMBER_WORDS.get(word) or (int(word) if word.isdigit() else len(extracts) + 1)
                current_extract = {
                    "number": extract_number,
                    "context": "",
                    "questions": [],
                    "audio_file": ctx.extract_audio_file(extract_number),
                }
                extracts.append(current_extract)
                i += 1
                continue

            if line.startswith("CONTEXT:") and current_extract is not None:
                current_extract["context"] = _field_value(line, "CONTEXT:")
                i += 1
                continue

            match = NUMBERED_LINE.match(line)
            if match and current_extract is not None:
                options, i = _options_from_next_line(lines, i)
                current_extract["questions"].append({
                    "number": int(match.group(1)),
                    "stem": match.group(2).strip(),
                    "options": options,
                    "answer": "",
                })
                continue

            i += 1

        for extract in extracts:
            for question in extract["questions"]:
                question["answer"] = answers.get(question["number"], "")

        return {
            "audio_file": ctx.audio_file,
            "plays_allowed": DEFAULT_PLAYS_ALLOWED,
            "extracts": extracts,
        }, instructions

    def _parse_picture_multiple_choice(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Listening, itens independentes com três imagens como opções (A2/B1, parte 1).

        Cada item tem o seu áudio, uma pergunta e opções A/B/C que são
        imagens. O texto a seguir ao marcador de imagem é uma descrição
        para acessibilidade e para o admin; não é mostrado como opção.

        Formato:
            INSTRUCTIONS: For each question, choose the correct answer.
            ITEMS:
            1:
            QUESTION: What has the woman left behind?
            A=[[IMAGE:1A.png]] passport | B=[[IMAGE:1B.png]] phone | C=[[IMAGE:1C.png]] guide
            2:
            ...
            ANSWERS: 1=C | 2=C | ...

        Uma opção sem marcador de imagem válido é reportada em stderr e
        não é incluída.

        Media: "option_<n>_<item>.mp3" por item; imagens na pasta da opção.

        Returns:
            content = {
                "audio_file", "plays_allowed",
                "items": [{"number", "stem", "answer", "audio_file",
                           "options": [{"letter", "description", "image"}]}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        items: list[dict] = []
        answers: dict[int, str] = {}
        current_item: dict | None = None
        option_pattern = re.compile(r"\[\[IMAGE:([^\]]+)\]\]\s*(.*)$")

        while i < len(lines):
            line = lines[i]
            i += 1

            if not line or line.startswith("ITEMS:"):
                continue

            if line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                continue

            match = NUMBERED_HEADER.match(line)
            if match:
                item_number = int(match.group(1))
                current_item = {
                    "number": item_number,
                    "stem": "",
                    "options": [],
                    "answer": "",
                    "audio_file": ctx.item_audio_file(item_number),
                }
                items.append(current_item)
                continue

            if current_item is None:
                continue

            if line.startswith("QUESTION:"):
                current_item["stem"] = _field_value(line, "QUESTION:")
                continue

            if "[[IMAGE:" in line:
                for segment in line.split("|"):
                    segment = segment.strip()
                    if "=" not in segment:
                        continue
                    letter, rest = segment.split("=", 1)
                    letter = letter.strip().upper()
                    label = f"{current_item['number']}{letter}"
                    option_match = option_pattern.match(rest.strip())
                    if not option_match:
                        self.stderr.write(self.style.ERROR(
                            f"    ERRO: opção \"{label}\" sem [[IMAGE:ficheiro.ext]] válido: {rest!r}"
                        ))
                        continue
                    current_item["options"].append({
                        "letter": letter,
                        "description": option_match.group(2).strip(),
                        "image": self._media_path(ctx, option_match.group(1), label),
                    })

        for item in items:
            item["answer"] = answers.get(item["number"], "")

        return {
            "audio_file": ctx.audio_file,
            "plays_allowed": DEFAULT_PLAYS_ALLOWED,
            "items": items,
        }, instructions

    def _parse_note_completion(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Listening, completar um formulário de notas (A2, parte 2).

        Cada nota é "Etiqueta: valor", onde o valor mistura texto dado
        (entre **...**, ou texto solto) e lacunas [[N]].

        Formato:
            CONTEXT: You will hear a phone message about a hockey match.
            TITLE: Hockey match
            NOTES:
            Name of other team: **Tigers**
            Day: [[1]]
            Upload to: **www.**[[5]]**.com**
            ANSWERS: 1=Friday | ...

        O valor de cada nota é partido em segmentos pela ordem em que
        aparecem, para o frontend desenhar texto e lacunas intercalados.

        Returns:
            content = {
                "audio_file", "plays_allowed", "context", "title",
                "notes": [{"label", "segments": [
                    {"type": "given", "text"} |
                    {"type": "gap", "number", "answer", "accepted": [variantes]}
                ]}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        context = ""
        title = ""
        answers: dict[int, str] = {}
        raw_notes: list[tuple[str, str]] = []
        in_notes = False
        segment_pattern = re.compile(r"(\*\*.*?\*\*|\[\[\d+\]\])")

        for line in lines[i:]:
            if not line:
                continue
            if line.startswith("CONTEXT:"):
                context = _field_value(line, "CONTEXT:")
                in_notes = False
            elif line.startswith("TITLE:"):
                title = _field_value(line, "TITLE:")
                in_notes = False
            elif line.startswith("NOTES:"):
                in_notes = True
            elif line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                in_notes = False
            elif in_notes and ":" in line:
                label, value = line.split(":", 1)
                raw_notes.append((label.strip(), value.strip()))

        def to_segments(value: str) -> list[dict]:
            """Parte o valor de uma nota em segmentos "given" e "gap"."""
            segments = []
            for piece in segment_pattern.split(value):
                if not piece:
                    continue
                bold = re.match(r"^\*\*(.*)\*\*$", piece)
                gap = re.match(r"^\[\[(\d+)\]\]$", piece)
                if bold:
                    segments.append({"type": "given", "text": bold.group(1)})
                elif gap:
                    number = int(gap.group(1))
                    raw_answer = answers.get(number, "")
                    segments.append({
                        "type": "gap",
                        "number": number,
                        "answer": raw_answer,
                        "accepted": _expand_answer_variants(raw_answer),
                    })
                else:
                    segments.append({"type": "given", "text": piece})
            return segments

        # O gabarito vem no fim do ficheiro, por isso os segmentos só são
        # construídos depois de ler tudo.
        notes = [{"label": label, "segments": to_segments(value)} for label, value in raw_notes]

        return {
            "audio_file": ctx.audio_file,
            "plays_allowed": DEFAULT_PLAYS_ALLOWED,
            "context": context,
            "title": title,
            "notes": notes,
        }, instructions

    def _parse_listening_gap_fill(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Listening, frases com lacuna de resposta livre sobre um único áudio (B1, parte 3).

        Não há linha ANSWERS: cada item traz a lista de respostas aceites.

        Formato:
            CONTEXT: You will hear a woman talking to...
            TITLE: Group bike ride
            ITEMS:
            1: The group bike ride will be on [[1]] next week.
            ACCEPTED:
            - Sunday
            2: The ride is [[2]] long.
            ACCEPTED:
            - 21 km
            - 21 kilometres

        Uma linha vazia termina a lista ACCEPTED em curso.

        Returns:
            content = {
                "audio_file", "plays_allowed", "context", "title",
                "items": [{"number", "sentence", "answer": primeira variante ou "",
                           "accepted": [variantes tal como escritas]}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        context = ""
        title = ""
        items: list[dict] = []
        current_item: dict | None = None
        in_accepted = False

        for line in lines[i:]:
            if not line:
                in_accepted = False
                continue
            if line.startswith("CONTEXT:"):
                context = _field_value(line, "CONTEXT:")
                in_accepted = False
                continue
            if line.startswith("TITLE:"):
                title = _field_value(line, "TITLE:")
                in_accepted = False
                continue
            if line.startswith("ITEMS:"):
                continue
            match = NUMBERED_LINE.match(line)
            if match:
                current_item = {
                    "number": int(match.group(1)),
                    "sentence": match.group(2).strip(),
                    "answer": "",
                    "accepted": [],
                }
                items.append(current_item)
                in_accepted = False
                continue
            if line.startswith("ACCEPTED:"):
                in_accepted = True
                continue
            if in_accepted and line.startswith("-") and current_item is not None:
                variant = line.lstrip("-").strip()
                if variant:
                    current_item["accepted"].append(variant)

        for item in items:
            if item["accepted"]:
                item["answer"] = item["accepted"][0]

        return {
            "audio_file": ctx.audio_file,
            "plays_allowed": DEFAULT_PLAYS_ALLOWED,
            "context": context,
            "title": title,
            "items": items,
        }, instructions

    def _parse_sentence_completion(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Listening, completar frases com palavras ouvidas (B2/C1/C2, parte 2).

        Formato:
            INSTRUCTIONS: ...
            1: The speaker's research focuses on [[1]].
            2: ...
            ANSWERS: 1=(world) population | 2=building/construction material | ...

        Returns:
            content = {
                "audio_file", "plays_allowed",
                "sentences": [{"number", "sentence", "answer",
                               "accepted": variantes de _expand_answer_variants}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        sentences: list[dict] = []
        answers: dict[int, str] = {}

        for line in lines[i:]:
            if line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                continue
            match = NUMBERED_LINE.match(line)
            if match:
                sentences.append({"number": int(match.group(1)), "sentence": match.group(2).strip()})

        for sentence in sentences:
            raw_answer = answers.get(sentence["number"], "")
            sentence["answer"] = raw_answer
            sentence["accepted"] = _expand_answer_variants(raw_answer)

        return {
            "audio_file": ctx.audio_file,
            "plays_allowed": DEFAULT_PLAYS_ALLOWED,
            "sentences": sentences,
        }, instructions

    def _parse_multiple_choice_context_items(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Listening, itens independentes com contexto, pergunta e opções de texto (B1, parte 2).

        Formato:
            1:
            CONTEXT: You will hear a husband and wife talking about keeping fit.
            QUESTION: What do they both agree to change?
            A=Their sleep routines. | B=Their eating habits. | C=Their exercise programmes.
            2:
            ...
            ANSWERS: 1=B | 2=C | ...

        Linhas "ANSWER: X" dentro de um item são ignoradas; o gabarito vem
        só da linha ANSWERS.

        Media: "option_<n>_<item>.mp3" por item.

        Returns:
            content = {
                "plays_allowed",
                "items": [{"number", "context", "stem", "options": {letra: texto},
                           "answer", "audio_file"}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        items: list[dict] = []
        answers: dict[int, str] = {}
        current_item: dict | None = None

        for line in lines[i:]:
            if not line or line.startswith("ITEMS:") or line.startswith("ANSWER:"):
                continue
            if line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                continue
            match = NUMBERED_HEADER.match(line)
            if match:
                item_number = int(match.group(1))
                current_item = {
                    "number": item_number,
                    "context": "",
                    "stem": "",
                    "options": {},
                    "answer": "",
                    "audio_file": ctx.item_audio_file(item_number),
                }
                items.append(current_item)
                continue
            if current_item is None:
                continue
            if line.startswith("CONTEXT:"):
                current_item["context"] = _field_value(line, "CONTEXT:")
            elif line.startswith("QUESTION:"):
                current_item["stem"] = _field_value(line, "QUESTION:")
            elif "=" in line and "|" in line:
                current_item["options"].update(_parse_inline_options(line))

        for item in items:
            item["answer"] = answers.get(item["number"], "")

        return {"plays_allowed": DEFAULT_PLAYS_ALLOWED, "items": items}, instructions

    def _parse_multiple_choice_long(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Listening, um único áudio com várias perguntas de escolha múltipla.

        Usado na parte 3 de C1/C2, na parte 4 de B1/B2 e nas partes 1 e 3 do A1.

        Formato:
            INSTRUCTIONS: ...
            CONTEXT: You will hear an interview with...     (opcional)
            1: What does Simon say about...?
            A=... | B=... | C=... | D=...
            2: ...
            ANSWERS: 1=B | 2=D | ...

        Returns:
            content = {
                "audio_file", "plays_allowed", "context": str ("" se ausente),
                "questions": [{"number", "stem", "options": {letra: texto}, "answer"}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        context = ""
        questions: list[dict] = []
        answers: dict[int, str] = {}

        while i < len(lines):
            line = lines[i]
            if line.startswith("CONTEXT:"):
                context = _field_value(line, "CONTEXT:")
                i += 1
                continue
            if line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                i += 1
                continue
            match = NUMBERED_LINE.match(line)
            if match:
                options, i = _options_from_next_line(lines, i)
                questions.append({
                    "number": int(match.group(1)),
                    "stem": match.group(2).strip(),
                    "options": options,
                    "answer": "",
                })
                continue
            i += 1

        for question in questions:
            question["answer"] = answers.get(question["number"], "")

        return {
            "audio_file": ctx.audio_file,
            "plays_allowed": DEFAULT_PLAYS_ALLOWED,
            "context": context,
            "questions": questions,
        }, instructions

    def _parse_multiple_matching_simple(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Listening, perguntas associadas a uma lista partilhada de opções (A1 parte 2, B2 parte 3).

        Cada pergunta tem como resposta uma letra de PEOPLE. No B2 as
        "pessoas" são frases, mas o formato do ficheiro é o mesmo.

        Formato:
            INSTRUCTIONS: ...
            PEOPLE: A=James | B=Linda | C=Carlos
            ALLOW_REPEATS: true
            QUESTIONS:
            1: Who owns a business?
            ...
            ANSWERS: 1=B | 2=A | ...

        ALLOW_REPEATS ausente vale true.

        Returns:
            content = {
                "audio_file", "plays_allowed", "people": {letra: texto},
                "allow_repeats": bool,
                "questions": [{"number", "stem", "answer"}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        people: dict[str, str] = {}
        allow_repeats = True
        questions: list[dict] = []
        answers: dict[int, str] = {}

        for line in lines[i:]:
            if line.startswith("PEOPLE:"):
                people.update(_parse_inline_options(_field_value(line, "PEOPLE:")))
            elif line.startswith("ALLOW_REPEATS:"):
                allow_repeats = _field_value(line, "ALLOW_REPEATS:").lower() == "true"
            elif line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
            else:
                match = NUMBERED_LINE.match(line)
                if match:
                    questions.append({"number": int(match.group(1)), "stem": match.group(2).strip()})

        for question in questions:
            question["answer"] = answers.get(question["number"], "")

        return {
            "audio_file": ctx.audio_file,
            "plays_allowed": DEFAULT_PLAYS_ALLOWED,
            "people": people,
            "allow_repeats": allow_repeats,
            "questions": questions,
        }, instructions

    def _parse_multiple_select(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Listening, cada pergunta tem várias respostas certas de uma lista partilhada (A1, parte 4).

        Formato:
            INSTRUCTIONS: ... Choose **FIVE** things for each person.
            OPTIONS: A=Single bed | B=Double bed | C=Cupboard | ...
            SELECT_COUNT: 5
            QUESTIONS:
            1: What's in Jess's favourite room?
            ...
            ANSWERS: 1=A,C,D,I,N | 2=... | ...

        SELECT_COUNT ausente ou não numérico vale 1.

        Returns:
            content = {
                "audio_file", "plays_allowed", "options": {letra: texto},
                "select_count": int,
                "questions": [{"number", "stem", "answer": [letras]}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        options: dict[str, str] = {}
        select_count = 1
        questions: list[dict] = []
        answers: dict[int, list[str]] = {}

        for line in lines[i:]:
            if line.startswith("OPTIONS:"):
                options.update(_parse_inline_options(_field_value(line, "OPTIONS:")))
            elif line.startswith("SELECT_COUNT:"):
                raw = _field_value(line, "SELECT_COUNT:")
                select_count = int(raw) if raw.isdigit() else 1
            elif line.startswith("ANSWERS:"):
                for number, letters in _parse_answers_line(line).items():
                    answers[number] = [x.strip() for x in letters.split(",") if x.strip()]
            else:
                match = NUMBERED_LINE.match(line)
                if match:
                    questions.append({"number": int(match.group(1)), "stem": match.group(2).strip()})

        for question in questions:
            question["answer"] = answers.get(question["number"], [])

        return {
            "audio_file": ctx.audio_file,
            "plays_allowed": DEFAULT_PLAYS_ALLOWED,
            "options": options,
            "select_count": select_count,
            "questions": questions,
        }, instructions

    def _parse_multiple_choice_short_extracts(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Listening, extractos independentes com uma pergunta cada (A2 parte 4, B2 parte 1).

        Formato:
            CONTEXT_1: You will hear a man and a woman talking about going shopping.
            1: What will they buy?
            A=Something to eat. | B=Something to wear. | C=Something to read.
            CONTEXT_2: ...
            2: ...
            ANSWERS: 1=A | 2=C | ...

        A linha de opções é sempre a seguinte à pergunta.

        Media: "option_<n>_<item>.mp3" por item (número de CONTEXT_<item>).

        Returns:
            content = {
                "plays_allowed",
                "items": [{"number", "context", "stem", "options": {letra: texto},
                           "answer", "audio_file"}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        items: list[dict] = []
        answers: dict[int, str] = {}
        current_item: dict | None = None

        while i < len(lines):
            line = lines[i]
            if not line:
                i += 1
                continue
            context_match = re.match(r"^CONTEXT_(\d+):\s*(.*)$", line)
            if context_match:
                item_number = int(context_match.group(1))
                current_item = {
                    "number": item_number,
                    "context": context_match.group(2).strip(),
                    "stem": "",
                    "options": {},
                    "answer": "",
                    "audio_file": ctx.item_audio_file(item_number),
                }
                items.append(current_item)
                i += 1
                continue
            if line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                i += 1
                continue
            question_match = NUMBERED_LINE.match(line)
            if question_match and current_item is not None:
                current_item["stem"] = question_match.group(2).strip()
                options, i = _options_from_next_line(lines, i)
                current_item["options"].update(options)
                continue
            i += 1

        for item in items:
            item["answer"] = answers.get(item["number"], "")

        return {"plays_allowed": DEFAULT_PLAYS_ALLOWED, "items": items}, instructions

    def _parse_multiple_matching(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Listening, vários falantes associados a duas tarefas em simultâneo (C1/C2, parte 4).

        Formato:
            INSTRUCTIONS: ...
            TASK_ONE_PROMPT: For questions 1-5, choose why each speaker...
            TASK ONE OPTIONS:
            A: to get a promotion
            ...
            TASK_TWO_PROMPT: For questions 6-10, choose...
            TASK TWO OPTIONS:
            A: ...
            SPEAKER 1: TASK_ONE=[[1]] TASK_TWO=[[6]]
            SPEAKER 2: TASK_ONE=[[2]] TASK_TWO=[[7]]
            ...
            ANSWERS: 1=C | 2=A | ...
            6=B | ...          (linhas seguintes à ANSWERS continuam o gabarito)

        Uma linha de opções termina quando aparece uma linha que não é
        "<letra A-H>: texto". Sem nenhum prompt nem opções, gera as
        tarefas 1 e 2 vazias.

        Returns:
            content = {
                "audio_file", "plays_allowed",
                "tasks": [{"task": int, "prompt", "options": [{"key", "text"}],
                           "speakers": {"<n.º falante>": {"question_number", "answer"}}}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        answers: dict[int, str] = {}
        task_prompts: dict[int, str] = {}
        task_options: dict[int, list[dict]] = {}
        speaker_questions: dict[int, dict[int, int]] = {}
        options_task: int | None = None
        in_answers = False

        for line in lines[i:]:
            if not line:
                continue
            if line.startswith("ANSWERS:") or in_answers:
                in_answers = True
                answers.update(_parse_answers_line(line))
                continue

            match = re.match(r"^TASK_(ONE|TWO|THREE|FOUR|FIVE)_PROMPT:\s*(.+)$", line, re.I)
            if match:
                task_prompts[NUMBER_WORDS[match.group(1).upper()]] = match.group(2).strip()
                options_task = None
                continue

            match = re.match(r"^TASK\s+(ONE|TWO|THREE|FOUR|FIVE)\s+OPTIONS\s*:", line, re.I)
            if match:
                options_task = NUMBER_WORDS[match.group(1).upper()]
                task_options.setdefault(options_task, [])
                continue

            if options_task is not None:
                match = re.match(r"^([A-H])\s*[:=]\s*(.+)$", line)
                if match:
                    task_options[options_task].append({"key": match.group(1), "text": match.group(2).strip()})
                    continue
                options_task = None

            match = re.match(r"^SPEAKER\s+(\d+)\s*:", line, re.I)
            if match:
                speaker = int(match.group(1))
                speaker_questions[speaker] = {
                    NUMBER_WORDS[tm.group(1).upper()]: int(tm.group(2))
                    for tm in re.finditer(
                        r"TASK_(ONE|TWO|THREE|FOUR|FIVE)\s*=\s*\[\[(\d+)\]\]",
                        line.split(":", 1)[1], re.I,
                    )
                }

        task_numbers = sorted(set(task_prompts) | set(task_options)) or [1, 2]
        tasks = []
        for task in task_numbers:
            speakers: dict[str, dict] = {}
            for speaker in sorted(speaker_questions):
                question_number = speaker_questions[speaker].get(task)
                if question_number is not None:
                    speakers[str(speaker)] = {
                        "question_number": question_number,
                        "answer": answers.get(question_number, ""),
                    }
            tasks.append({
                "task": task,
                "prompt": task_prompts.get(task, ""),
                "options": task_options.get(task, []),
                "speakers": speakers,
            })

        return {
            "audio_file": ctx.audio_file,
            "plays_allowed": DEFAULT_PLAYS_ALLOWED,
            "tasks": tasks,
        }, instructions

    def _parse_simple_matching(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Listening, uma tarefa de associação itens → opções (A1/A2, parte 5).

        Formato:
            CONTEXT: You will hear Susan talking to a friend about...
            ALLOW_REPEATS: false
            PEOPLE:
            1: Daniel
            2: Amira
            ...
            SPORTS:
            A: badminton
            B: fishing
            ...
            ANSWERS: 1=B | 2=F | ...

        A primeira secção "NOME:" sem valor é a dos itens numerados e a
        segunda é a das opções com letra; os nomes das secções ("PEOPLE",
        "SPORTS", ...) variam por exercício e são gravados, capitalizados,
        como cabeçalhos das colunas. Um cabeçalho de secção abre sempre a
        secção seguinte, com ou sem linha vazia antes. Uma linha vazia ou
        uma linha fora do formato da secção termina a secção em curso.

        Returns:
            content = {
                "audio_file", "plays_allowed", "context", "allow_repeats": bool,
                "items_label", "options_label",
                "items": [{"number", "text", "answer"}],
                "options": [{"letter", "text"}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        context = ""
        allow_repeats = False
        items: list[dict] = []
        options: list[dict] = []
        answers: dict[int, str] = {}
        items_label = ""
        options_label = ""
        section: str | None = None  # "items", "options" ou None

        for line in lines[i:]:
            if not line:
                section = None
                continue
            if line.startswith("CONTEXT:"):
                context = _field_value(line, "CONTEXT:")
                section = None
                continue
            if line.startswith("ALLOW_REPEATS:"):
                allow_repeats = _field_value(line, "ALLOW_REPEATS:").lower() == "true"
                continue
            if line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                section = None
                continue

            header = re.match(r"^([A-Za-z]+):$", line)
            if header:
                if not items_label:
                    items_label, section = header.group(1), "items"
                else:
                    options_label, section = header.group(1), "options"
                continue

            if section == "items":
                match = NUMBERED_LINE.match(line)
                if match:
                    items.append({"number": int(match.group(1)), "text": match.group(2).strip()})
                    continue
                section = None
            elif section == "options":
                match = re.match(r"^([A-Z]):\s*(.+)$", line)
                if match:
                    options.append({"letter": match.group(1), "text": match.group(2).strip()})
                    continue
                section = None

        for item in items:
            item["answer"] = answers.get(item["number"], "")

        return {
            "audio_file": ctx.audio_file,
            "plays_allowed": DEFAULT_PLAYS_ALLOWED,
            "context": context,
            "allow_repeats": allow_repeats,
            "items_label": items_label.capitalize(),
            "options_label": options_label.capitalize(),
            "items": items,
            "options": options,
        }, instructions

    # ── READING & USE OF ENGLISH ──────────────────────────────────────────────

    def _parse_reading_short_texts(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Reading, textos curtos independentes com uma pergunta cada (A2/B1, parte 1).

        Cada item é uma mensagem, aviso, email ou nota com uma pergunta
        A/B/C.

        Formato (por item):
            1:
            SOURCE_TYPE: text_message | notice | email | note
            SOURCE_HEADING: ...        (opcional, avisos)
            SOURCE_STYLE: placard | taped | simple   (opcional, avisos)
            SOURCE_TO: ...             (opcional, emails)
            SOURCE_FROM: ...           (opcional, emails e assinaturas)
            SOURCE_SUBJECT: ...        (opcional, emails)
            SOURCE_TEXT:
            texto em uma ou mais linhas; linhas vazias separam parágrafos
            SOURCE_ALIGN: left | center   (opcional)
            QUESTION: ...
            A=... | B=... | C=...
            ...
            ANSWERS: 1=C | 2=A | ...

        O SOURCE_TEXT termina no primeiro campo reconhecido a seguir. As
        suas linhas são lidas sem remover a indentação à esquerda (só os
        espaços à direita), para preservar a disposição do texto original.

        Returns:
            content = {"items": [{
                "number", "source_type" ("notice" se ausente), "source_heading",
                "source_style", "source_to", "source_from", "source_subject"
                (None se ausentes),
                "source_text", "source_align" ("left" se ausente), "stem",
                "options": {letra: texto}, "answer",
            }]}
        """
        raw_lines = text.strip().splitlines()
        instructions, i = _strip_instructions([raw_lines[0].strip()] if raw_lines else [])
        items: list[dict] = []
        answers: dict[int, str] = {}
        current: dict | None = None
        source_text_lines: list[str] | None = None  # não-None enquanto se lê um SOURCE_TEXT

        # Campos de uma linha e a chave onde são gravados.
        single_line_fields = {
            "SOURCE_TYPE:": "source_type",
            "SOURCE_HEADING:": "source_heading",
            "SOURCE_STYLE:": "source_style",
            "SOURCE_TO:": "source_to",
            "SOURCE_FROM:": "source_from",
            "SOURCE_SUBJECT:": "source_subject",
        }

        def close_source_text() -> None:
            """Grava as linhas acumuladas em source_text do item actual e sai do modo SOURCE_TEXT."""
            nonlocal source_text_lines
            if current is not None and source_text_lines is not None:
                current["source_text"] = "\n".join(source_text_lines).strip()
            source_text_lines = None

        for raw_line in raw_lines[i:]:
            line = raw_line.strip()

            if line.startswith("ITEMS:"):
                continue

            if line.startswith("ANSWERS:"):
                close_source_text()
                answers.update(_parse_answers_line(line))
                continue

            header = NUMBERED_HEADER.match(line)
            if header:
                close_source_text()
                current = {
                    "number": int(header.group(1)),
                    "source_type": "notice",
                    "source_heading": None,
                    "source_style": None,
                    "source_to": None,
                    "source_from": None,
                    "source_subject": None,
                    "source_text": "",
                    "source_align": "left",
                    "stem": "",
                    "options": {},
                    "answer": "",
                }
                items.append(current)
                continue

            if current is None:
                continue

            field = next((f for f in single_line_fields if line.startswith(f)), None)
            if field:
                current[single_line_fields[field]] = _field_value(line, field)
                if source_text_lines is not None:
                    close_source_text()
                continue

            if line.startswith("SOURCE_ALIGN:"):
                current["source_align"] = _field_value(line, "SOURCE_ALIGN:") or "left"
                if source_text_lines is not None:
                    close_source_text()
                continue

            if line.startswith("SOURCE_TEXT:"):
                source_text_lines = source_text_lines or []
                rest = _field_value(line, "SOURCE_TEXT:")
                if rest:
                    source_text_lines.append(rest)
                continue

            if line.startswith("QUESTION:"):
                close_source_text()
                current["stem"] = _field_value(line, "QUESTION:")
                continue

            if source_text_lines is not None:
                source_text_lines.append(raw_line.rstrip())
                continue

            if "=" in line and "|" in line:
                current["options"].update(_parse_inline_options(line))

        close_source_text()
        for item in items:
            item["answer"] = answers.get(item["number"], "")

        return {"items": items}, instructions

    def _parse_reading_multiple_matching(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Reading, perguntas associadas a pessoas com foto e biografia (A1 parte 3, A2 parte 2).

        Formato:
            ALLOW_REPEATS: true
            TITLE: Making friends at university
            PEOPLE:
            A=Angus - [[IMAGE:Angus.png]] biografia...
            B=Frank - [[IMAGE:Frank.png]] biografia...
            QUESTIONS:
            1: Who needed help with the internet on his first day? A=Angus | B=Frank | C=Zac
            ...
            ANSWERS: 1=C | 2=B | ...

        A lista "A=Nome | B=Nome" repetida no fim de cada pergunta é
        descartada — os nomes já estão em "people". ALLOW_REPEATS ausente
        vale true.

        Returns:
            content = {
                "title", "allow_repeats": bool,
                "people": [{"letter", "name", "image", "bio"}],
                "questions": [{"number", "stem", "answer"}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        title = ""
        allow_repeats = True
        people: list[dict] = []
        questions: list[dict] = []
        answers: dict[int, str] = {}
        section: str | None = None  # "people", "questions" ou None

        for line in lines[i:]:
            if not line:
                continue
            if line.startswith("ALLOW_REPEATS:"):
                allow_repeats = _field_value(line, "ALLOW_REPEATS:").lower() == "true"
                section = None
            elif line.startswith("TITLE:"):
                title = _field_value(line, "TITLE:")
                section = None
            elif line.startswith("PEOPLE:"):
                section = "people"
            elif line.startswith("QUESTIONS:"):
                section = "questions"
            elif line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                section = None
            elif section == "people":
                match = re.match(r"^([A-Z])=(.+?)\s*-\s*(.+)$", line)
                if match:
                    image, bio = self._extract_images(match.group(3), ctx)
                    people.append({
                        "letter": match.group(1), "name": match.group(2).strip(),
                        "image": image, "bio": bio,
                    })
            elif section == "questions":
                match = NUMBERED_LINE.match(line)
                if match:
                    questions.append({
                        "number": int(match.group(1)),
                        "stem": re.split(r"\s+[A-Z]=", match.group(2))[0].strip(),
                    })

        for question in questions:
            question["answer"] = answers.get(question["number"], "")

        return {
            "title": title,
            "allow_repeats": allow_repeats,
            "people": people,
            "questions": questions,
        }, instructions

    def _parse_reading_multiple_matching_options(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Reading, pessoas com foto associadas a uma lista maior de opções de texto (B1, parte 2).

        Estrutura inversa de _parse_reading_multiple_matching: aqui são os
        itens numerados que têm foto e descrição, e as opções com letra são
        só texto.

        Formato:
            ALLOW_REPEATS: false
            ITEMS:
            1: [[IMAGE:Jing.png]] Jing wants to find a website that...
            2: [[IMAGE:Hans.png]] Hans would like to read interviews...
            OPTIONS:
            TITLE: The best music websites
            A=allofusmusic.com - Whether you're a singer in a band...
            B=musixyes.net - ...
            ANSWERS: 1=D | 2=H | ...

        TITLE só é reconhecido dentro da secção OPTIONS. ALLOW_REPEATS
        ausente vale false.

        Returns:
            content = {
                "title", "allow_repeats": bool,
                "items": [{"number", "image", "description", "answer"}],
                "options": {letra: texto},
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        title = ""
        allow_repeats = False
        items: list[dict] = []
        options: dict[str, str] = {}
        answers: dict[int, str] = {}
        section: str | None = None  # "items", "options" ou None

        for line in lines[i:]:
            if not line:
                continue
            if line.startswith("ALLOW_REPEATS:"):
                allow_repeats = _field_value(line, "ALLOW_REPEATS:").lower() == "true"
                section = None
            elif line.startswith("ITEMS:"):
                section = "items"
            elif line.startswith("OPTIONS:"):
                section = "options"
            elif line.startswith("TITLE:") and section == "options":
                title = _field_value(line, "TITLE:")
            elif line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                section = None
            elif section == "items":
                match = NUMBERED_LINE.match(line)
                if match:
                    image, description = self._extract_images(match.group(2), ctx)
                    items.append({
                        "number": int(match.group(1)), "image": image,
                        "description": description, "answer": "",
                    })
            elif section == "options":
                match = re.match(r"^([A-Z])=(.+)$", line)
                if match:
                    options[match.group(1)] = match.group(2).strip()

        for item in items:
            item["answer"] = answers.get(item["number"], "")

        return {
            "title": title,
            "allow_repeats": allow_repeats,
            "items": items,
            "options": options,
        }, instructions

    def _parse_grammar_multiple_choice(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Reading, frases soltas de gramática com uma lacuna e três opções (A1, parte 4).

        Cada pergunta é independente. Os marcadores [[N]] na frase indicam
        só a posição da lacuna para o frontend; a resposta é indexada pelo
        número da pergunta. Uma pergunta pode ter mais do que uma lacuna com
        uma única resposta (ex: "In/on").

        Formato:
            INSTRUCTIONS: For the following questions, choose **A**, **B**, or **C**.
            QUESTIONS:
            1: I can't find my keys. I don't know where [[1]] are.
            A=it | B=them | C=they
            ...
            ANSWERS: 1=C | 2=A | ...

        Returns:
            content = {"questions": [{"number", "stem", "options": {letra: texto}, "answer"}]}
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        questions: list[dict] = []
        answers: dict[int, str] = {}

        while i < len(lines):
            line = lines[i]
            if line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                i += 1
                continue
            match = NUMBERED_LINE.match(line)
            if match:
                options, i = _options_from_next_line(lines, i)
                questions.append({"number": int(match.group(1)), "stem": match.group(2).strip(), "options": options})
                continue
            i += 1

        for question in questions:
            question["answer"] = answers.get(question["number"], "")

        return {"questions": questions}, instructions

    def _parse_multiple_choice_cloze(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Reading, texto corrido com lacunas e opções por lacuna.

        Usado na parte 1 de B2/C1/C2 e do A1, na parte 4 do A2 e na parte 5 do B1.

        Formato:
            INSTRUCTIONS: ...
            TITLE: ...
            TEXT:
            Parágrafo com lacuna [[1]] e outra [[2]]...
            OPTIONS:
            1: A=word | B=word | C=word | D=word
            2: ...
            ANSWERS: 1=B | 2=A | ...

        As perguntas são geradas a partir dos números de lacuna presentes no
        texto (sem repetições, por ordem crescente); OPTIONS e ANSWERS sem
        lacuna correspondente são ignorados. Linhas vazias dentro de TEXT
        são mantidas como quebras de parágrafo.

        Returns:
            content = {
                "title", "text",
                "questions": [{"number", "options": {letra: texto}, "answer"}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        title = ""
        text_lines: list[str] = []
        options_by_gap: dict[int, dict[str, str]] = {}
        answers: dict[int, str] = {}
        section: str | None = None  # "text", "options" ou None

        for line in lines[i:]:
            if line.startswith("TITLE:"):
                title = _field_value(line, "TITLE:")
                section = None
            elif line.startswith("TEXT:"):
                section = "text"
                if _field_value(line, "TEXT:"):
                    text_lines.append(_field_value(line, "TEXT:"))
            elif line.startswith("OPTIONS:"):
                section = "options"
            elif line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                section = None
            elif section == "text":
                text_lines.append(line)
            elif section == "options":
                match = NUMBERED_LINE.match(line)
                if match:
                    options_by_gap[int(match.group(1))] = _parse_inline_options(match.group(2))

        body = "\n".join(text_lines).strip()
        questions = [
            {"number": number, "options": options_by_gap.get(number, {}), "answer": answers.get(number, "")}
            for number in sorted({int(n) for n in GAP_MARKER.findall(body)})
        ]
        return {"title": title, "text": body, "questions": questions}, instructions

    def _parse_open_cloze(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Reading, texto corrido com lacunas de uma palavra, sem opções.

        Usado na parte 2 de B2/C1/C2 e na parte 5 do A1/A2.

        Formato:
            INSTRUCTIONS: ...
            TITLE: ...
            TEXT:
            Texto com [[1]] lacunas [[2]]...
            ANSWERS: 1=which/that | 2=(the) most | ...

        As lacunas são geradas a partir dos marcadores do texto (sem
        repetições, por ordem crescente).

        Returns:
            content = {
                "title", "text",
                "gaps": [{"number", "answer", "accepted": variantes de _expand_answer_variants}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        title = ""
        text_lines: list[str] = []
        answers: dict[int, str] = {}
        in_text = False

        for line in lines[i:]:
            if line.startswith("TITLE:"):
                title = _field_value(line, "TITLE:")
                in_text = False
            elif line.startswith("TEXT:"):
                in_text = True
                if _field_value(line, "TEXT:"):
                    text_lines.append(_field_value(line, "TEXT:"))
            elif line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                in_text = False
            elif in_text:
                text_lines.append(line)

        body = "\n".join(text_lines).strip()
        gaps = []
        for number in sorted({int(n) for n in GAP_MARKER.findall(body)}):
            raw_answer = answers.get(number, "")
            gaps.append({"number": number, "answer": raw_answer, "accepted": _expand_answer_variants(raw_answer)})
        return {"title": title, "text": body, "gaps": gaps}, instructions

    def _parse_word_formation(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Reading, formar a palavra certa a partir de uma palavra-base (B2/C1/C2, parte 3).

        Formato:
            INSTRUCTIONS: ...
            TITLE: ...
            TEXT:
            The [[1:CIVILISE]] of ancient...
            [[IMAGE: ilustracao.png]]            (opcional, em linha própria)
            ANSWERS: 1=civilisations/civilizations | ...

        Cada lacuna é "[[número:PALAVRABASE]]". Uma linha que começa por
        "[[IMAGE:" é incluída no texto, dentro ou fora da secção TEXT, com o
        nome do ficheiro reescrito para o caminho completo.

        Returns:
            content = {
                "title", "text",
                "gaps": [{"number", "base_word", "answer", "accepted"}] ordenadas por número,
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        title = ""
        text_lines: list[str] = []
        answers: dict[int, str] = {}
        in_text = False

        for line in lines[i:]:
            if line.startswith("TITLE:"):
                title = _field_value(line, "TITLE:")
                in_text = False
            elif line.startswith("TEXT:"):
                in_text = True
                if _field_value(line, "TEXT:"):
                    text_lines.append(_field_value(line, "TEXT:"))
            elif line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                in_text = False
            elif line.startswith("[[IMAGE:"):
                text_lines.append(self._resolve_image_markers(line, ctx))
            elif in_text:
                text_lines.append(line)

        body = "\n".join(text_lines).strip()
        gaps = []
        for match in re.finditer(r"\[\[(\d+):([A-Z]+)\]\]", body):
            number = int(match.group(1))
            raw_answer = answers.get(number, "")
            gaps.append({
                "number": number,
                "base_word": match.group(2),
                "answer": raw_answer,
                "accepted": _expand_answer_variants(raw_answer),
            })
        gaps.sort(key=lambda gap: gap["number"])
        return {"title": title, "text": body, "gaps": gaps}, instructions

    def _parse_reading_gapped_text_options(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Reading, frases retiradas de um texto a repor a partir de uma lista (B1, parte 4).

        A resposta de cada lacuna é a letra da frase certa em OPTIONS; há
        sempre mais frases do que lacunas.

        Formato:
            ALLOW_REPEATS: false
            TITLE: An underwater photo-journalist talks about his job
            TEXT:
            As an underwater photo-journalist... [[1]]
            I spend a lot of time... [[2]] Then I need to...
            OPTIONS:
            A=It was an unknown situation for me...
            B=However, studying them certainly helped...
            ANSWERS: 1=G | 2=C | ...

        ALLOW_REPEATS ausente vale false. As lacunas vêm dos marcadores do
        texto (sem repetições, por ordem crescente).

        Returns:
            content = {
                "title", "allow_repeats": bool, "text",
                "options": {letra: frase},
                "gaps": [{"number", "answer"}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        title = ""
        allow_repeats = False
        text_lines: list[str] = []
        options: dict[str, str] = {}
        answers: dict[int, str] = {}
        section: str | None = None  # "text", "options" ou None

        for line in lines[i:]:
            if line.startswith("ALLOW_REPEATS:"):
                allow_repeats = _field_value(line, "ALLOW_REPEATS:").lower() == "true"
                section = None
            elif line.startswith("TITLE:"):
                title = _field_value(line, "TITLE:")
                section = None
            elif line.startswith("TEXT:"):
                section = "text"
                if _field_value(line, "TEXT:"):
                    text_lines.append(_field_value(line, "TEXT:"))
            elif line.startswith("OPTIONS:"):
                section = "options"
            elif line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                section = None
            elif section == "options":
                match = re.match(r"^([A-Z])=(.+)$", line)
                if match:
                    options[match.group(1)] = match.group(2).strip()
            elif section == "text":
                text_lines.append(line)

        body = "\n".join(text_lines).strip()
        gaps = [
            {"number": number, "answer": answers.get(number, "")}
            for number in sorted({int(n) for n in GAP_MARKER.findall(body)})
        ]
        return {
            "title": title,
            "allow_repeats": allow_repeats,
            "text": body,
            "options": options,
            "gaps": gaps,
        }, instructions

    def _parse_key_word_transformation(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Reading, reescrever uma frase usando uma palavra-chave (B2/C1/C2, parte 4).

        Formato (por pergunta):
            1: The first sentence to transform.
            KEYWORD: UNLESS
            TEMPLATE: You won't pass ___ harder.
            PART_1_ACCEPTED:
            - unless you
            PART_2_ACCEPTED:
            - study
            - work

        Uma resposta indivisível usa "ACCEPTED:" com as frases completas
        aceites, em vez de PART_1_ACCEPTED/PART_2_ACCEPTED. Cada pergunta
        preenche um dos dois esquemas; as listas do outro ficam vazias. Uma
        linha "ANSWER: ..." é uma nota de leitura humana e é ignorada.

        Returns:
            content = {"questions": [{
                "number", "sentence", "keyword", "template",
                "accepted": [..], "part_1_accepted": [..], "part_2_accepted": [..],
            }]}
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        questions: list[dict] = []
        current: dict | None = None
        collecting: str | None = None  # chave da lista que as linhas "- " estão a preencher

        list_headers = {
            "ACCEPTED:": "accepted",
            "PART_1_ACCEPTED:": "part_1_accepted",
            "PART_2_ACCEPTED:": "part_2_accepted",
        }

        for line in lines[i:]:
            if not line:
                continue
            match = NUMBERED_LINE.match(line)
            if match:
                current = {
                    "number": int(match.group(1)),
                    "sentence": match.group(2).strip(),
                    "keyword": "",
                    "template": "",
                    "accepted": [],
                    "part_1_accepted": [],
                    "part_2_accepted": [],
                }
                questions.append(current)
                collecting = None
                continue
            if line.startswith("ANSWER:"):
                collecting = None
                continue
            if current is None:
                continue
            if line.startswith("KEYWORD:"):
                current["keyword"] = _field_value(line, "KEYWORD:")
                collecting = None
            elif line.startswith("TEMPLATE:"):
                current["template"] = _field_value(line, "TEMPLATE:")
                collecting = None
            elif any(line.startswith(header) for header in list_headers):
                collecting = next(key for header, key in list_headers.items() if line.startswith(header))
            elif line.startswith("-") and collecting:
                value = line[1:].strip()
                if value:
                    current[collecting].append(value)

        return {"questions": questions}, instructions

    def _parse_multiple_choice_reading(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Reading, texto longo com perguntas de compreensão de escolha múltipla.

        Usado na parte 5 de B2/C1/C2, na parte 2 do A1 e na parte 3 do A2/B1.

        Formato:
            INSTRUCTIONS: ...
            TITLE: ...
            SUBTITLE: ...              (opcional)
            TEXT:
            Texto em várias linhas...
            [[IMAGE: foto.png]]        (opcional, em qualquer linha do texto)
            QUESTIONS:
            1: What does the writer say about...?
            A=... | B=... | C=... | D=...
            ANSWERS: 1=C | ...

        Os marcadores de imagem dentro de TEXT são reescritos para o caminho
        completo. As opções de cada pergunta estão na linha seguinte.

        Returns:
            content = {
                "title", "subtitle", "text",
                "questions": [{"number", "stem", "options": {letra: texto}, "answer"}],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        title = ""
        subtitle = ""
        text_lines: list[str] = []
        questions: list[dict] = []
        answers: dict[int, str] = {}
        section: str | None = None  # "text", "questions" ou None

        while i < len(lines):
            line = lines[i]
            if line.startswith("TITLE:"):
                title = _field_value(line, "TITLE:")
                section = None
            elif line.startswith("SUBTITLE:"):
                subtitle = _field_value(line, "SUBTITLE:")
            elif line.startswith("TEXT:"):
                section = "text"
                if _field_value(line, "TEXT:"):
                    text_lines.append(self._resolve_image_markers(_field_value(line, "TEXT:"), ctx))
            elif line.startswith("QUESTIONS:"):
                section = "questions"
            elif line.startswith("ANSWERS:"):
                answers.update(_parse_answers_line(line))
                section = None
            elif section == "text":
                text_lines.append(self._resolve_image_markers(line, ctx))
            elif section == "questions":
                match = NUMBERED_LINE.match(line)
                if match:
                    options, i = _options_from_next_line(lines, i)
                    questions.append({
                        "number": int(match.group(1)),
                        "stem": match.group(2).strip(),
                        "options": options,
                        "answer": "",
                    })
                    continue
            i += 1

        for question in questions:
            question["answer"] = answers.get(question["number"], "")

        return {
            "title": title,
            "subtitle": subtitle,
            "text": "\n".join(text_lines).strip(),
            "questions": questions,
        }, instructions

    # ── WRITING ───────────────────────────────────────────────────────────────

    def _parse_guided_personal_writing(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Writing, texto pessoal guiado por tópicos (A1, parte 2).

        Os tópicos vêm logo a seguir a TASK, sem cabeçalho NOTES. O
        conteúdo tem a mesma forma que guided_email, com "source" sempre
        None, para o frontend usar o mesmo componente.

        Formato:
            INSTRUCTIONS: Write an **online post** about a trip.
            CONTEXT: You went on a trip last weekend, month, or summer.
            TASK: Write an **online post** about your trip. Here are some ideas:
            - Last weekend / month / summer, I went to ... with ...
            - First, we ...
            WORD_COUNT: 30 words or more

        Returns:
            content = {"context", "task", "notes": [tópicos] ou None, "source": None, "word_count"}
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        context = ""
        task = ""
        word_count = ""
        notes: list[str] = []
        in_task_bullets = False

        for line in lines[i:]:
            if not line:
                continue
            if line.startswith("CONTEXT:"):
                context = _field_value(line, "CONTEXT:")
                in_task_bullets = False
            elif line.startswith("TASK:"):
                task = _field_value(line, "TASK:")
                in_task_bullets = True
            elif line.startswith("WORD_COUNT:"):
                word_count = _field_value(line, "WORD_COUNT:")
                in_task_bullets = False
            elif in_task_bullets and line.startswith("-"):
                notes.append(line.lstrip("-").strip())

        return {
            "context": context,
            "task": task,
            "notes": notes or None,
            "source": None,
            "word_count": word_count,
        }, instructions

    def _parse_guided_email(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Writing, email guiado (A1/A2, parte 1).

        Duas variantes: com NOTES (pontos a incluir) ou em resposta a um
        email recebido (campos SOURCE_*).

        Formato com notas:
            CONTEXT: You visited a city in your country last weekend.
            TASK: Write an **email** to your English friend, Alex.
            NOTES:
            - say which city you visited
            - tell Alex how you travelled there
            WORD_COUNT: 25 words or more

        Formato de resposta:
            CONTEXT: Read the email from your English friend, Chris.
            SOURCE_TYPE: email
            SOURCE_FROM: Chris
            SOURCE_TO: ...
            SOURCE_TEXT:
            Thanks for inviting me to your party next Saturday. ...
            TASK: Write an **email** to Chris and answer the questions.
            WORD_COUNT: 25 words or more

        SOURCE_FROM/SOURCE_TO/SOURCE_TEXT só contam depois de SOURCE_TYPE.
        O SOURCE_TEXT termina no próximo campo reconhecido e preserva
        linhas vazias como quebras de parágrafo.

        Returns:
            content = {
                "context", "task", "notes": [pontos] ou None,
                "source": {"type", "from", "to", "text"} ou None, "word_count",
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        context = ""
        task = ""
        word_count = ""
        notes: list[str] = []
        source: dict | None = None
        source_text_lines: list[str] = []
        section: str | None = None  # "notes", "source_text" ou None

        for line in lines[i:]:
            if not line:
                if section == "source_text":
                    source_text_lines.append("")
                continue
            if line.startswith("CONTEXT:"):
                context = _field_value(line, "CONTEXT:")
                section = None
            elif line.startswith("TASK:"):
                task = _field_value(line, "TASK:")
                section = None
            elif line.startswith("WORD_COUNT:"):
                word_count = _field_value(line, "WORD_COUNT:")
                section = None
            elif line.startswith("NOTES:"):
                section = "notes"
            elif line.startswith("SOURCE_TYPE:"):
                source = {"type": _field_value(line, "SOURCE_TYPE:"), "from": "", "to": "", "text": ""}
                section = None
            elif line.startswith("SOURCE_FROM:") and source is not None:
                source["from"] = _field_value(line, "SOURCE_FROM:")
            elif line.startswith("SOURCE_TO:") and source is not None:
                source["to"] = _field_value(line, "SOURCE_TO:")
            elif line.startswith("SOURCE_TEXT:") and source is not None:
                section = "source_text"
                if _field_value(line, "SOURCE_TEXT:"):
                    source_text_lines.append(_field_value(line, "SOURCE_TEXT:"))
            elif section == "notes" and line.startswith("-"):
                notes.append(line.lstrip("-").strip())
            elif section == "source_text":
                source_text_lines.append(line)

        if source is not None:
            source["text"] = "\n".join(source_text_lines).strip()

        return {
            "context": context,
            "task": task,
            "notes": notes or None,
            "source": source,
            "word_count": word_count,
        }, instructions

    def _parse_email_with_notes(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Writing, responder a um email com notas escritas ao lado do texto (B1, parte 1).

        As notas ficam dentro do corpo do email, logo a seguir à frase a
        que se referem, com o marcador "[[NOTE: texto]]". O frontend lê os
        marcadores directamente de email.text.

        Formato:
            WORD_COUNT: ~100
            RUBRIC: Read this email from your English-speaking friend...

            Write your email to Chris using all the notes.
            EMAIL_FROM: Chris
            EMAIL_TO: All students         (opcional)
            EMAIL_SUBJECT: Party for Mr Wright
            EMAIL_TEXT:
            Hi everyone
            As you know... [[NOTE: Good idea!]]

        RUBRIC e EMAIL_TEXT continuam pelas linhas seguintes até ao próximo
        campo reconhecido; linhas vazias ficam como quebras de parágrafo.

        Returns:
            content = {
                "word_count", "rubric",
                "email": {"from", "to", "subject", "text"},
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        word_count = ""
        rubric_lines: list[str] = []
        email = {"from": "", "to": "", "subject": "", "text": ""}
        email_text_lines: list[str] = []
        section: str | None = None  # "rubric", "email_text" ou None

        # Campos de uma linha do email e a chave correspondente em "email".
        email_fields = {"EMAIL_FROM:": "from", "EMAIL_TO:": "to", "EMAIL_SUBJECT:": "subject"}

        for line in lines[i:]:
            if not line:
                if section == "rubric":
                    rubric_lines.append("")
                elif section == "email_text":
                    email_text_lines.append("")
                continue
            field = next((f for f in email_fields if line.startswith(f)), None)
            if line.startswith("WORD_COUNT:"):
                word_count = _field_value(line, "WORD_COUNT:")
                section = None
            elif line.startswith("RUBRIC:"):
                section = "rubric"
                if _field_value(line, "RUBRIC:"):
                    rubric_lines.append(_field_value(line, "RUBRIC:"))
            elif field:
                email[email_fields[field]] = _field_value(line, field)
                section = None
            elif line.startswith("EMAIL_TEXT:"):
                section = "email_text"
                if _field_value(line, "EMAIL_TEXT:"):
                    email_text_lines.append(_field_value(line, "EMAIL_TEXT:"))
            elif section == "rubric":
                rubric_lines.append(line)
            elif section == "email_text":
                email_text_lines.append(line)

        email["text"] = "\n".join(email_text_lines).strip()
        return {
            "word_count": word_count,
            "rubric": "\n".join(rubric_lines).strip(),
            "email": email,
        }, instructions

    def _parse_writing_essay(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Writing, ensaio a partir de dois textos de leitura (C2, parte 1).

        Formato:
            INSTRUCTIONS: ...
            WORD_COUNT: 240-280
            INPUT_TEXT_1:
            TITLE: ...
            corpo do primeiro texto...
            INPUT_TEXT_2:
            TITLE: ...
            corpo do segundo texto...

        Tudo o que vem depois de um INPUT_TEXT_N (excepto TITLE e
        WORD_COUNT) faz parte do corpo desse texto, incluindo linhas vazias.

        Returns:
            content = {"word_count", "input_texts": [{"title", "text"}]}
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        word_count = ""
        input_texts: list[dict] = []
        body_lines: list[str] = []

        def close_text() -> None:
            """Grava o corpo acumulado no último texto aberto."""
            if input_texts:
                input_texts[-1]["text"] = "\n".join(body_lines).strip()

        for line in lines[i:]:
            if line.startswith("WORD_COUNT:"):
                word_count = _field_value(line, "WORD_COUNT:")
            elif re.match(r"^INPUT_TEXT_(\d+)\s*:", line):
                close_text()
                input_texts.append({"title": "", "text": ""})
                body_lines = []
            elif input_texts and line.startswith("TITLE:"):
                input_texts[-1]["title"] = _field_value(line, "TITLE:")
            elif input_texts:
                body_lines.append(line)

        close_text()
        return {"word_count": word_count, "input_texts": input_texts}, instructions

    def _parse_essay_notes(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Writing, ensaio a partir de uma pergunta e três pontos numerados (B2, parte 1).

        Formato:
            INSTRUCTIONS: ...
            WORD_COUNT: 140-190
            RUBRIC: In your English class you have been talking about...
            ESSAY_TITLE: 'People spend too much time...' What do you think?
            NOTES_TITLE: Notes
            NOTES:
            Write about:
            1. entertainment
            2. making new friends
            3. ........ (your own idea)
            TASK: Write your essay using all the notes...

        Dentro de NOTES, a linha não numerada antes do primeiro ponto é
        gravada em notes_intro.

        Returns:
            content = {"word_count", "rubric", "essay_title", "notes_title",
                       "notes_intro", "notes": [pontos], "task"}
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        fields = {"WORD_COUNT:": "word_count", "RUBRIC:": "rubric", "ESSAY_TITLE:": "essay_title",
                  "NOTES_TITLE:": "notes_title", "TASK:": "task"}
        content = {"word_count": "", "rubric": "", "essay_title": "", "notes_title": "",
                   "notes_intro": "", "notes": [], "task": ""}
        in_notes = False

        for line in lines[i:]:
            if not line:
                continue
            field = next((f for f in fields if line.startswith(f)), None)
            if field:
                content[fields[field]] = _field_value(line, field)
                in_notes = False
            elif line.startswith("NOTES:"):
                in_notes = True
            elif in_notes:
                match = re.match(r"^\d+\.\s*(.+)$", line)
                if match:
                    content["notes"].append(match.group(1).strip())
                elif not content["notes"]:
                    content["notes_intro"] = line

        return content, instructions

    def _parse_essay_notes_opinions(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Writing, ensaio a partir de notas e opiniões de uma discussão (C1, parte 1).

        Formato:
            INSTRUCTIONS: ...
            WORD_COUNT: 220-260
            RUBRIC: Your class has listened to a radio discussion...
            NOTES_TITLE: Ways of encouraging young people to study science:
            NOTES:
            - advertising
            - school programmes
            OPINIONS_TITLE: Some opinions expressed in the discussion:
            OPINIONS:
            - "You never see positive images..."
            TASK: Write an essay discussing two of the points...

        As aspas à volta de cada opinião são removidas; o frontend desenha
        o estilo de citação.

        Returns:
            content = {"word_count", "rubric", "notes_title", "notes": [..],
                       "opinions_title", "opinions": [..], "task"}
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        fields = {"WORD_COUNT:": "word_count", "RUBRIC:": "rubric", "NOTES_TITLE:": "notes_title",
                  "OPINIONS_TITLE:": "opinions_title", "TASK:": "task"}
        content = {"word_count": "", "rubric": "", "notes_title": "", "notes": [],
                   "opinions_title": "", "opinions": [], "task": ""}
        section: str | None = None  # "notes", "opinions" ou None

        for line in lines[i:]:
            if not line:
                continue
            field = next((f for f in fields if line.startswith(f)), None)
            if field:
                content[fields[field]] = _field_value(line, field)
                section = None
            elif line.startswith("NOTES:"):
                section = "notes"
            elif line.startswith("OPINIONS:"):
                section = "opinions"
            elif section == "notes" and line.startswith("-"):
                content["notes"].append(line[1:].strip())
            elif section == "opinions" and line.startswith("-"):
                content["opinions"].append(line[1:].strip().strip('"').strip())

        return content, instructions

    def _parse_writing_task_choice(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Writing, o candidato escolhe uma de várias tarefas (B1/B2/C1/C2, parte 2).

        Formato:
            INSTRUCTIONS: ...
            WORD_COUNT: 280-320
            OPTION_1:
            GENRE: letter
            RUBRIC: primeira linha da rubrica
            continuação da rubrica...
            OPTION_2:
            GENRE: article
            NOTICE_TITLE: Articles wanted!
            NOTICE_HEADING: Sport and exercise
            NOTICE_TEXT: ...
            RUBRIC: ...
            OPTION_3:
            GENRE: story
            STORY_OPENING: Alex walked out of the house...
            RUBRIC: ...
            OPTION_4_GROUP_INSTRUCTIONS: Answer one of the questions about the set text.
            OPTION_4A:
            GENRE: article
            SET_TEXT: ...
            RUBRIC: ...

        GENRE: é o género do texto pedido (article, letter, review, report,
        story, proposal, essay, email, letter_of_application) e é gravado em
        "type". TYPE: é lido como equivalente de GENRE:.

        Os prefixos ARTICLE_, ANNOUNCEMENT_, NOTICE_ e EMAIL_ nos campos
        _TITLE/_HEADING/_TEXT representam todos um excerto citado dentro da
        rubrica e são gravados em quote_title/quote_heading/quote_text.
        Qualquer outra linha não vazia dentro de uma opção é acrescentada à
        rubrica (juntas com espaço).

        OPTION_<n>_GROUP_INSTRUCTIONS aplica-se às opções <n>, <n>a e <n>b,
        independentemente de aparecer antes ou depois delas.

        Returns:
            content = {"word_count", "options": [{
                "key" (ex: "1", "4a"), "type", "rubric", "set_text",
                "group_instructions", "quote_title", "quote_heading",
                "quote_text", "story_opening"    (None quando ausentes)
            }]}
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        word_count = ""
        options: list[dict] = []
        group_instructions: dict[str, str] = {}
        rubric_lines: list[str] = []

        # Campos de uma linha dentro de uma opção: (regex, chave).
        # GENRE: e TYPE: são equivalentes e gravam ambos em "type".
        option_fields = [
            (re.compile(r"^(?:GENRE|TYPE):\s*(.*)$"), "type"),
            (re.compile(r"^SET_TEXT:\s*(.*)$"), "set_text"),
            (re.compile(r"^(?:ARTICLE|ANNOUNCEMENT|NOTICE|EMAIL)_TITLE:\s*(.*)$"), "quote_title"),
            (re.compile(r"^(?:ARTICLE|ANNOUNCEMENT|NOTICE|EMAIL)_HEADING:\s*(.*)$"), "quote_heading"),
            (re.compile(r"^(?:ARTICLE|ANNOUNCEMENT|NOTICE|EMAIL)_TEXT:\s*(.*)$"), "quote_text"),
            (re.compile(r"^STORY_OPENING:\s*(.*)$"), "story_opening"),
        ]

        def close_option() -> None:
            """Grava a rubrica acumulada na última opção aberta."""
            if options:
                options[-1]["rubric"] = " ".join(rubric_lines).strip()

        for line in lines[i:]:
            if line.startswith("WORD_COUNT:"):
                word_count = _field_value(line, "WORD_COUNT:")
                continue

            match = re.match(r"^OPTION_(\w+)_GROUP_INSTRUCTIONS\s*:\s*(.*)$", line, re.I)
            if match:
                group_instructions[match.group(1).upper()] = match.group(2).strip()
                continue

            match = re.match(r"^OPTION_(\w+)\s*:", line, re.I)
            if match:
                close_option()
                options.append({
                    "key": match.group(1).lower(),
                    "type": "",
                    "rubric": "",
                    "set_text": None,
                    "group_instructions": None,
                    "quote_title": None,
                    "quote_heading": None,
                    "quote_text": None,
                    "story_opening": None,
                })
                rubric_lines = []
                continue

            if not options:
                continue

            field_match = next(((m, key) for regex, key in option_fields if (m := regex.match(line))), None)
            if field_match:
                value = field_match[0].group(1).strip()
                options[-1][field_match[1]] = value.lower() if field_match[1] == "type" else value
            elif line.startswith("RUBRIC:"):
                rubric_lines = [_field_value(line, "RUBRIC:")]
            elif line:
                rubric_lines.append(line)

        close_option()

        for option in options:
            group_key = re.sub(r"[ab]$", "", option["key"]).upper()
            if group_key in group_instructions:
                option["group_instructions"] = group_instructions[group_key]

        return {"word_count": word_count, "options": options}, instructions

    def _parse_picture_story(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Writing, história curta a partir de uma tira de imagens (A2, parte 2).

        As três imagens vêm combinadas num único ficheiro.

        Formato:
            INSTRUCTIONS: Look at the three pictures. Write the story shown in the pictures.
            IMAGE: [[IMAGE:option_1.png]]
            WORD_COUNT: 35 words or more

        Returns:
            content = {"image": caminho ou "", "word_count"}
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        image = ""
        word_count = ""

        for line in lines[i:]:
            if line.startswith("IMAGE:"):
                match = IMAGE_MARKER.search(line)
                if match:
                    image = self._media_path(ctx, match.group(1))
            elif line.startswith("WORD_COUNT:"):
                word_count = _field_value(line, "WORD_COUNT:")

        return {"image": image, "word_count": word_count}, instructions

    # ── SPEAKING ──────────────────────────────────────────────────────────────

    def _parse_interview(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Speaking, perguntas pessoais (parte 1 de todos os níveis).

        Formato:
            INSTRUCTIONS: The interlocutor will ask you some questions about yourself.
            QUESTIONS:
            1: Where are you from?
            2: Are you working or studying at the moment?

        As perguntas são gravadas pela ordem do ficheiro; o frontend mostra
        uma de cada vez.

        Returns:
            content = {"questions": [perguntas]}
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        questions = [m.group(2).strip() for line in lines[i:] if (m := NUMBERED_LINE.match(line))]
        return {"questions": questions}, instructions

    def _parse_long_turn(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Speaking, descrever e comparar fotos (C1/C2, parte 2).

        O ficheiro só define o tópico e as fotos disponíveis. A escolha de
        duas fotos e as perguntas são geradas em tempo real pelo serviço de
        Speaking do exame.

        Formato:
            INSTRUCTIONS: Look at the pictures and answer the questions about them.
            TOPIC: Effects of tourism
            PHOTOS: 1A, 1B, 1C, 1D

        Cada etiqueta de PHOTOS é procurada na pasta da opção com as
        extensões de PHOTO_EXTENSIONS, por essa ordem. Se nenhuma existir,
        grava "<etiqueta>.jpeg" e escreve um aviso em stderr.

        Returns:
            content = {"topic", "photos": [caminhos, pela ordem das etiquetas]}
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        topic = ""
        labels: list[str] = []

        for line in lines[i:]:
            if line.startswith("TOPIC:"):
                topic = _field_value(line, "TOPIC:")
            elif line.startswith("PHOTOS:"):
                labels = [p.strip() for p in _field_value(line, "PHOTOS:").split(",") if p.strip()]

        photos: list[str] = []
        for label in labels:
            filename = next(
                (f"{label}.{ext}" for ext in PHOTO_EXTENSIONS if (ctx.media_dir / f"{label}.{ext}").exists()),
                None,
            )
            if filename is None:
                filename = f"{label}.jpeg"
                self.stderr.write(self.style.WARNING(
                    f"    ⚠ Foto em falta: nenhum ficheiro {label}.{{{','.join(PHOTO_EXTENSIONS)}}} "
                    f"em {ctx.media_dir}"
                ))
            photos.append(f"{ctx.media_base}/{filename}")

        return {"topic": topic, "photos": photos}, instructions

    def _parse_picture_discussion_description(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Speaking, descrever pessoas ou uma cena a partir de imagens fixas (A1 e B1, parte 2).

        Formato:
            INSTRUCTIONS: Look at the pictures. The two people are your friends.
            IMAGES: [[IMAGE:rob.png]] | [[IMAGE:carla.png]]
            PROMPT: Look at the pictures. Tell me about your friends.
            QUESTIONS:
            1: What are their names?
            2: What are their jobs?

        Perguntas abertas, sem gabarito.

        Returns:
            content = {"images": [caminhos], "prompt", "questions": [perguntas]}
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        images: list[str] = []
        prompt = ""
        questions: list[str] = []

        for line in lines[i:]:
            if line.startswith("IMAGES:"):
                images.extend(self._media_path(ctx, m.group(1)) for m in IMAGE_MARKER.finditer(line))
            elif line.startswith("PROMPT:"):
                prompt = _field_value(line, "PROMPT:")
            elif match := NUMBERED_LINE.match(line):
                questions.append(match.group(2).strip())

        return {"images": images, "prompt": prompt, "questions": questions}, instructions

    def _parse_picture_discussion(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Speaking, opinião sobre as actividades de uma imagem partilhada (A2, parte 2).

        Formato:
            INSTRUCTIONS: Look at the picture and talk about it.
            IMAGE: [[IMAGE:picture.png]]
            PROMPT: Do you like these different sports? Say why or why not.
            OPINIONS:
            1: Do you think golf is boring?
            FINAL_QUESTIONS:
            1: Which of these sports do you like best?

        Linhas numeradas fora de OPINIONS/FINAL_QUESTIONS são ignoradas.

        Returns:
            content = {"image", "prompt", "opinions": [perguntas], "final_questions": [perguntas]}
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        image = ""
        prompt = ""
        opinions: list[str] = []
        final_questions: list[str] = []
        current_list: list[str] | None = None

        for line in lines[i:]:
            if line.startswith("IMAGE:"):
                match = IMAGE_MARKER.search(line)
                if match:
                    image = self._media_path(ctx, match.group(1))
                current_list = None
            elif line.startswith("PROMPT:"):
                prompt = _field_value(line, "PROMPT:")
                current_list = None
            elif line.startswith("OPINIONS:"):
                current_list = opinions
            elif line.startswith("FINAL_QUESTIONS:"):
                current_list = final_questions
            elif current_list is not None and (match := NUMBERED_LINE.match(line)):
                current_list.append(match.group(2).strip())

        return {
            "image": image,
            "prompt": prompt,
            "opinions": opinions,
            "final_questions": final_questions,
        }, instructions

    def _parse_collaborative_task(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Speaking, discussão a partir de cartões de texto (B2/C1/C2, parte 3).

        Formato:
            INSTRUCTIONS: Discuss the card, then answer some general questions.
            TOPIC: Recognition
            CARD_A:
            TITLE: To what extent do professional sportsmen and women need support?
            BULLETS: from trainers | from the public | from governments
            CARD_B:
            TITLE: ...
            BULLETS: ...
            DISCUSSION_QUESTIONS:
            1: Why do some people seek public recognition?

        Returns:
            content = {
                "topic",
                "prompt_cards": [{"key": letra minúscula, "title", "bullets": [..]}],
                "discussion_questions": [perguntas],
            }
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        topic = ""
        cards: list[dict] = []
        discussion_questions: list[str] = []
        in_card = False
        in_discussion = False

        for line in lines[i:]:
            if not line:
                continue
            card_match = re.match(r"^CARD_([A-Za-z]):\s*$", line)
            if line.startswith("TOPIC:"):
                topic = _field_value(line, "TOPIC:")
            elif card_match:
                cards.append({"key": card_match.group(1).lower(), "title": "", "bullets": []})
                in_card, in_discussion = True, False
            elif line.startswith("TITLE:") and in_card:
                cards[-1]["title"] = _field_value(line, "TITLE:")
            elif line.startswith("BULLETS:") and in_card:
                cards[-1]["bullets"] = [b.strip() for b in _field_value(line, "BULLETS:").split("|") if b.strip()]
            elif line.startswith("DISCUSSION_QUESTIONS:"):
                in_card, in_discussion = False, True
            elif in_discussion and (match := NUMBERED_LINE.match(line)):
                discussion_questions.append(match.group(2).strip())

        return {
            "topic": topic,
            "prompt_cards": cards,
            "discussion_questions": discussion_questions,
        }, instructions

    def _parse_illustrated_collaborative_task(self, text: str, ctx: OptionContext) -> tuple[dict, str]:
        """
        Speaking, discussão a partir de uma página de ilustrações (B1, parte 3).

        A imagem é a página completa, sem legendas: o candidato descreve as
        opções ilustradas como parte da tarefa.

        Formato:
            SITUATION: A young man is visiting a new country and wants to learn...
            IMAGE: [[IMAGE:task_1c.png]]
            DISCUSSION_QUESTIONS:
            1: Do you like learning about other countries? (Why? / Why not?)

        TOPIC é opcional.

        Returns:
            content = {"topic", "situation", "image", "discussion_questions": [perguntas]}
        """
        lines = _split_lines(text)
        instructions, i = _strip_instructions(lines)
        topic = ""
        situation = ""
        image = ""
        discussion_questions: list[str] = []
        in_discussion = False

        for line in lines[i:]:
            if not line:
                continue
            if line.startswith("TOPIC:"):
                topic = _field_value(line, "TOPIC:")
                in_discussion = False
            elif line.startswith("SITUATION:"):
                situation = _field_value(line, "SITUATION:")
                in_discussion = False
            elif line.startswith("IMAGE:"):
                in_discussion = False
                match = IMAGE_MARKER.search(line)
                if match:
                    image = self._media_path(ctx, match.group(1))
            elif line.startswith("DISCUSSION_QUESTIONS:"):
                in_discussion = True
            elif in_discussion and (match := NUMBERED_LINE.match(line)):
                discussion_questions.append(match.group(2).strip())

        return {
            "topic": topic,
            "situation": situation,
            "image": image,
            "discussion_questions": discussion_questions,
        }, instructions


# Parser de cada exercise_type. Todos os tipos usados em DEFAULT_EXERCISE_TYPES
# e LEVEL_EXERCISE_TYPES têm de estar aqui; um tipo resolvido que não esteja
# é reportado como erro pelo handle().
PARSERS: dict[str, Callable[[Command, str, OptionContext], tuple[dict, str]]] = {
    # Listening
    "multiple_choice_extracts": Command._parse_multiple_choice_extracts,
    "picture_multiple_choice": Command._parse_picture_multiple_choice,
    "note_completion": Command._parse_note_completion,
    "listening_gap_fill": Command._parse_listening_gap_fill,
    "sentence_completion": Command._parse_sentence_completion,
    "multiple_choice_context_items": Command._parse_multiple_choice_context_items,
    "multiple_choice_long": Command._parse_multiple_choice_long,
    "multiple_matching_simple": Command._parse_multiple_matching_simple,
    "multiple_select": Command._parse_multiple_select,
    "multiple_choice_short_extracts": Command._parse_multiple_choice_short_extracts,
    "multiple_matching": Command._parse_multiple_matching,
    "simple_matching": Command._parse_simple_matching,
    # Reading & Use of English
    "reading_short_texts": Command._parse_reading_short_texts,
    "reading_multiple_matching": Command._parse_reading_multiple_matching,
    "reading_multiple_matching_options": Command._parse_reading_multiple_matching_options,
    "grammar_multiple_choice": Command._parse_grammar_multiple_choice,
    "multiple_choice_cloze": Command._parse_multiple_choice_cloze,
    "open_cloze": Command._parse_open_cloze,
    "word_formation": Command._parse_word_formation,
    "reading_gapped_text_options": Command._parse_reading_gapped_text_options,
    "key_word_transformation": Command._parse_key_word_transformation,
    "multiple_choice_reading": Command._parse_multiple_choice_reading,
    # Writing
    "guided_personal_writing": Command._parse_guided_personal_writing,
    "guided_email": Command._parse_guided_email,
    "email_with_notes": Command._parse_email_with_notes,
    "essay": Command._parse_writing_essay,
    "essay_notes": Command._parse_essay_notes,
    "essay_notes_opinions": Command._parse_essay_notes_opinions,
    "writing_task_choice": Command._parse_writing_task_choice,
    "picture_story": Command._parse_picture_story,
    # Speaking
    "interview": Command._parse_interview,
    "long_turn": Command._parse_long_turn,
    "picture_discussion_description": Command._parse_picture_discussion_description,
    "picture_discussion": Command._parse_picture_discussion,
    "collaborative_task": Command._parse_collaborative_task,
    "illustrated_collaborative_task": Command._parse_illustrated_collaborative_task,
}

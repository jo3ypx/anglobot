"""
Comando de gestão: load_word_bank

Indexa as listas de vocabulário Oxford 3000, Oxford 5000 e a lista C2 em
WordBankEntry, a tabela de onde sai a Word of the Day.

Os PDFs estão em api/fixtures/dashboard/practice/word_of_the_day/, a pasta do
cartão Word of the Day, e o ficheiro usado por cada variante e nível está em
PDF_SOURCES. Cada PDF é lido uma vez (pdfminer.six).

Uma palavra pode aparecer em mais do que um nível (por exemplo "adult"
como nome em A1 e como adjectivo em A2). Como WordBankEntry é único por
(word, variant), fica a primeira ocorrência pela ordem de CEFR_ORDER, ou
seja, o nível mais baixo em que a palavra aparece.

Uso:
    python manage.py load_word_bank
    python manage.py load_word_bank --clear      apaga todas as entradas antes de indexar
    python manage.py load_word_bank --dry-run    só parseia e conta
"""
from __future__ import annotations

import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

# Pasta dos PDFs das listas.
WORD_BANK_DIR = Path(settings.BASE_DIR) / "api" / "fixtures" / "dashboard" / "practice" / "word_of_the_day"

# Níveis pela ordem de processamento. Determina qual ocorrência de uma
# palavra repetida é gravada (a primeira).
CEFR_ORDER = ["A1", "A2", "B1", "B2", "C1", "C2"]

# Abreviatura de classe gramatical nos PDFs → valor de WordBankEntry.word_type.
WORD_TYPE_MAP = {
    "n": "noun",
    "v": "verb",
    "adj": "adjective",
    "adv": "adverb",
    "conj": "conjunction",
    "prep": "preposition",
    "pron": "pronoun",
    "det": "determiner",
    "modal v": "modal verb",
    "auxiliary v": "auxiliary verb",
    "phr v": "phrasal verb",
    "idiom": "idiom",
    "exclam": "exclamation",
    "number": "number",
    "indefinite article": "article",
    "definite article": "article",
}

# Variante → nível → (ficheiro PDF, WordBankEntry.source_list).
PDF_SOURCES: dict[str, dict[str, tuple[str, str]]] = {
    "US": {
        "A1": ("ame_oxford_3000.pdf", "oxford_3000"),
        "A2": ("ame_oxford_3000.pdf", "oxford_3000"),
        "B1": ("ame_oxford_3000.pdf", "oxford_3000"),
        "B2": ("ame_oxford_5000.pdf", "oxford_5000"),
        "C1": ("ame_oxford_5000.pdf", "oxford_5000"),
        "C2": ("c2_ame_bre.pdf", "c2"),
    },
    "UK": {
        "A1": ("bre_oxford_3000.pdf", "oxford_3000"),
        "A2": ("bre_oxford_3000.pdf", "oxford_3000"),
        "B1": ("bre_oxford_3000.pdf", "oxford_3000"),
        "B2": ("bre_oxford_5000.pdf", "oxford_5000"),
        "C1": ("bre_oxford_5000.pdf", "oxford_5000"),
        "C2": ("c2_ame_bre.pdf", "c2"),
    },
}

# Linha de cabeçalho de nível nas listas Oxford 3000/5000 ("A1", "B2", ...).
OXFORD_LEVEL_HEADER = re.compile(r"^\s*(A1|A2|B1|B2|C1)\s*$")

# Entrada das listas Oxford: "abandon v." / "all det., pron." / "castle n. B2".
# Grupo 1 = palavra, grupo 2 = classe(s) gramatical(ais).
OXFORD_WORD_LINE = re.compile(
    r"^([a-zA-ZÀ-ÿ'\-\s]{2,60}?)\s+"
    r"((?:modal v|auxiliary v|phr v|indefinite article|definite article"
    r"|n|v|adj|adv|conj|prep|pron|det|exclam|number)"
    r"[\w\s\.,/]*?)\.?\s*$",
    re.IGNORECASE,
)

# Entrada da lista C2: "to abandon (v)" / "to bear up (phr v)" / "phrase (idiom)".
# Grupo 1 = palavra (sem "to"), grupo 2 = classe gramatical.
C2_WORD_LINE = re.compile(
    r"^(?:to\s+)?([a-zA-ZÀ-ÿ'\-\s]{2,60}?)\s*"
    r"\(\s*(n|v|adj|adv|conj|phr v|idiom|prep|n / adj|adj / n)\s*\)\s*$",
    re.IGNORECASE,
)


def _extract_text(pdf_path: Path) -> str:
    """
    Texto completo de um PDF.

    Raises:
        CommandError: pdfminer.six não está instalado ou a extracção falhou.
    """
    try:
        from pdfminer.high_level import extract_text
    except ImportError as exc:
        raise CommandError("pdfminer.six é necessário: pip install pdfminer.six") from exc
    try:
        return extract_text(str(pdf_path))
    except Exception as exc:  # noqa: BLE001 — qualquer falha do pdfminer vira CommandError
        raise CommandError(f"Falha a extrair texto de {pdf_path}: {exc}") from exc


def _clean(text: str) -> str:
    """
    Corrige os artefactos de codificação dos PDFs: o "ç" é extraído como
    "?" (ex: "fa?ade"). Como nenhuma entrada das listas contém "?", todas
    as ocorrências são substituídas. Remove espaços nas pontas.
    """
    return text.replace("?", "ç").strip()


def _normalise_type(raw: str) -> str:
    """
    Classe gramatical de uma entrada, no vocabulário de WordBankEntry.word_type.

    Usa só a primeira classe quando há várias ("det., pron." → "determiner"),
    ignora um código de nível no fim ("n. B2" → "noun") e traduz a
    abreviatura por WORD_TYPE_MAP. Uma abreviatura desconhecida é devolvida
    tal como veio (o chamador descarta-a).
    """
    without_level = re.sub(r"\s+(A1|A2|B1|B2|C1|C2)\s*$", "", raw.strip())
    first = without_level.split(",")[0].split("/")[0].strip().rstrip(".").strip()
    return WORD_TYPE_MAP.get(first.lower(), first)


def _entry(word: str, raw_type: str, level: str, variant: str, source_list: str) -> dict:
    """Campos de WordBankEntry para uma palavra: palavra em minúsculas e classe normalizada."""
    word_type = _normalise_type(raw_type)
    return {
        "word": word.strip().lower(),
        "word_type": word_type,
        "level": level,
        "variant": variant,
        "is_phrasal_verb": word_type == "phrasal verb",
        "is_idiom": word_type == "idiom",
        "source_list": source_list,
    }


def _parse_oxford_pdf(text: str, target_level: str, variant: str, source_list: str) -> list[dict]:
    """
    Entradas de um nível num PDF Oxford 3000 ou 5000.

    O PDF está dividido por cabeçalhos de nível; só as linhas debaixo do
    cabeçalho `target_level` são lidas. Linhas de rodapé com "Oxford" e
    linhas que não seguem OXFORD_WORD_LINE são ignoradas.

    Returns:
        Lista de dicionários com os campos de WordBankEntry, pela ordem do PDF.
    """
    words: list[dict] = []
    current_level: str | None = None
    for raw_line in text.splitlines():
        line = _clean(raw_line)
        if not line:
            continue
        header = OXFORD_LEVEL_HEADER.match(line)
        if header:
            current_level = header.group(1)
            continue
        if current_level != target_level:
            continue
        if "Oxford University Press" in line or "Oxford 3000" in line or "Oxford 5000" in line:
            continue
        match = OXFORD_WORD_LINE.match(line)
        if match and len(match.group(1).strip()) >= 2:
            words.append(_entry(match.group(1), match.group(2), target_level, variant, source_list))
    return words


def _parse_c2_pdf(text: str, variant: str) -> list[dict]:
    """
    Entradas da lista C2 (um único PDF partilhado pelas duas variantes).

    Ignora cabeçalhos de secção (uma letra sozinha), rodapés e linhas que
    não seguem C2_WORD_LINE.

    Returns:
        Lista de dicionários com os campos de WordBankEntry, nível "C2".
    """
    words: list[dict] = []
    for raw_line in text.splitlines():
        line = _clean(raw_line)
        if not line or re.match(r"^[A-Z]\s*$", line):
            continue
        if "Oxford University Press" in line or "CEFR C2" in line:
            continue
        match = C2_WORD_LINE.match(line)
        if match and len(match.group(1).strip()) >= 2:
            words.append(_entry(match.group(1), match.group(2), "C2", variant, "c2"))
    return words


class Command(BaseCommand):
    """
    Extrai as palavras das listas Oxford 3000, Oxford 5000 e C2 dos PDF e
    indexa-as em WordBankEntry, a tabela de onde sai a Word of the Day.
    """
    help = "Indexa as listas Oxford 3000, 5000 e C2 em WordBankEntry (Word of the Day)"

    def add_arguments(self, parser):
        """Opções --clear e --dry-run."""
        parser.add_argument("--clear", action="store_true", help="Apaga todas as entradas antes de indexar")
        parser.add_argument("--dry-run", action="store_true", help="Parseia e conta, sem gravar")

    def handle(self, *args, **options):
        """
        Lê cada PDF, parseia as entradas por variante e nível, descarta
        repetições e classes gramaticais desconhecidas, e grava tudo numa
        transacção.
        """
        from api.models import WordBankEntry

        dry_run = options["dry_run"]
        valid_types = {key for key, _ in WordBankEntry.WORD_TYPE_CHOICES}

        text_by_pdf: dict[str, str] = {}
        entries: dict[tuple[str, str], dict] = {}  # (word, variant) → primeira entrada encontrada
        repeated = unknown_type = 0

        for variant in ("US", "UK"):
            for level in CEFR_ORDER:
                pdf_filename, source_list = PDF_SOURCES[variant][level]
                pdf_path = WORD_BANK_DIR / pdf_filename
                if not pdf_path.exists():
                    self.stderr.write(self.style.ERROR(f"  [{variant}/{level}] PDF não encontrado: {pdf_path}"))
                    continue
                if pdf_filename not in text_by_pdf:
                    self.stdout.write(f"  A ler {pdf_filename}...")
                    text_by_pdf[pdf_filename] = _extract_text(pdf_path)

                text = text_by_pdf[pdf_filename]
                words = (
                    _parse_c2_pdf(text, variant) if source_list == "c2"
                    else _parse_oxford_pdf(text, level, variant, source_list)
                )
                if not words:
                    self.stderr.write(self.style.WARNING(f"  [{variant}/{level}] nenhuma palavra parseada"))
                    continue

                added = 0
                for entry in words:
                    if entry["word_type"] not in valid_types:
                        unknown_type += 1
                        self.stderr.write(self.style.WARNING(
                            f"  [{variant}/{level}] classe gramatical desconhecida em {entry['word']!r}: {entry['word_type']!r}"
                        ))
                        continue
                    key = (entry["word"], entry["variant"])
                    if key in entries:
                        repeated += 1
                        continue
                    entries[key] = entry
                    added += 1
                self.stdout.write(f"  [{variant}/{level}] {added} palavra(s)")

        if dry_run:
            self.stdout.write(self.style.WARNING(
                f"DRY RUN — {len(entries)} entradas, {repeated} repetições descartadas, "
                f"{unknown_type} com classe desconhecida. Nada gravado."
            ))
            return

        created = updated = 0
        with transaction.atomic():
            if options["clear"]:
                deleted, _ = WordBankEntry.objects.all().delete()
                self.stdout.write(self.style.WARNING(f"Apagadas {deleted} entradas existentes."))
            for entry in entries.values():
                _, was_created = WordBankEntry.objects.update_or_create(
                    word=entry["word"],
                    variant=entry["variant"],
                    defaults={k: v for k, v in entry.items() if k not in ("word", "variant")},
                )
                if was_created:
                    created += 1
                else:
                    updated += 1

        self.stdout.write(self.style.SUCCESS(
            f"Concluído — {created} criadas, {updated} actualizadas, "
            f"{repeated} repetições descartadas, {unknown_type} com classe desconhecida."
        ))

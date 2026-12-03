"""
tests/services/test_profile_kpis.py

As contas dos KPIs do perfil que não precisam da BD
(selectors/user/progress.py): as palavras de uma ficha de vocabulário
(\"Total de palavras\") e a taxa de acerto de um step com guião.
"""
import json
from pathlib import Path

from api.selectors.user.progress import lesson_step_accuracy, sheet_words

# As fixtures das lições do A1, de onde saem as fichas de vocabulário reais.
SHEETS = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard" / "roadmap" / "lesson" / "A1"


class SheetWordsTests:
    """As palavras contadas numa ficha de vocabulário."""
    def test_counts_the_words_not_the_examples_or_tips(self):
        """
        Conta o texto dos blocos de palavras e das células da tabela, em minúsculas e sem repetidos; os blocos
        de dica e de exemplos não contam.
        """
        sheet = {"sections": [{"blocks": [
            {"type": "words", "items": [{"text": "Spain", "flag": "es", "audio": "a.mp3"},
                                        {"text": "the UK", "flag": "gb"}]},
            {"type": "table", "columns": ["Country", "Nationality"], "rows": [
                [{"text": "Spain", "flag": "es"}, {"text": "Spanish", "syllables": "Span|ish", "stress": 0}]]},
            {"type": "tip", "text": "We say *the* before UK."},
            {"type": "examples", "items": ["I'm from Spain."]},
        ]}]}
        assert sheet_words(sheet) == {"spain", "the uk", "spanish"}

    def test_the_a1_vocabulary_sheets_have_words(self):
        """
        As fichas de vocabulário reais da unidade 1 do A1, nas duas variantes, dão pelo menos 18 palavras e
        incluem os países e nacionalidades da unidade.
        """
        for variant in ("uk", "us"):
            sheet = json.loads((SHEETS / variant / "unit_1" / "_sheets" / "vocabulary.json").read_text(encoding="utf-8"))
            words = sheet_words(sheet)
            assert {"spain", "spanish", "japan", "japanese"} <= words, variant
            assert len(words) >= 18, (variant, len(words))


class LessonAccuracyTests:
    """A taxa de acerto de um step com guião."""
    def test_first_try_percentage(self):
        """
        A percentagem sai dos acertos e totais da primeira tentativa, arredondada a uma casa; sem pontuações,
        ou sem a chave, não há taxa.
        """
        assert lesson_step_accuracy({"scores": {"a": {"correct": 5, "total": 6}, "b": {"correct": 6, "total": 6}}}) == 91.7
        assert lesson_step_accuracy({"scores": {}}) is None
        assert lesson_step_accuracy({}) is None

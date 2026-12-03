"""
api/services/curriculum/dictionary.py

A Word of the Day: escolhe a palavra e vai buscar a definição.

O que faz:
  - escolhe uma palavra ao acaso entre as candidatas do nível do aluno
    (WordBankEntry, indexado por `python manage.py load_word_bank`);
  - vai buscar a definição aos dicionários, por esta ordem: em US, o
    Merriam-Webster e depois o Free Dictionary com o texto passado à grafia
    americana (us_spelling.py); em UK, o Free Dictionary;
  - recorre ao modelo de linguagem quando nenhum dicionário responde, e para
    gerar as frases de exemplo que faltam;
  - guarda as definições em memória, no processo, para não repetir chamadas.

A palavra do dia é uma só por dia, nível e variante, partilhada por todos os
alunos nessa combinação: get_word_of_the_day gera-a na primeira vez que é
pedida e grava-a em WordOfTheDayEntry.

Quando nenhuma fonte responde, a entrada sai marcada com origem "error". Fica
gravada, mas a leitura seguinte não a serve e volta a tentar: uma falha servida
prendia-se ao dia inteiro e a todos os alunos daquele nível e variante, mesmo
depois de as fontes voltarem. A contagem das falhas fica no mesmo registo
(WordOfTheDayEntry.failed_attempts), para a falha se poder medir no admin.

Os textos enviados ao modelo e às APIs estão em inglês, que é a língua do
conteúdo.
"""

from __future__ import annotations

import json
import logging
import os
import random
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from ..ai.engines.ollama_client import ollama_chat
from .us_spelling import to_us_spelling

logger = logging.getLogger(__name__)

# ─── CONSTANTES ───────────────────────────────────────────────────────────────

# Chave da API do Merriam-Webster, usada na variante americana.
MERRIAM_WEBSTER_API_KEY = os.getenv("MERRIAM_WEBSTER_API_KEY", "")

# Os níveis CEFR por ordem.
CEFR_ORDER = ["A1", "A2", "B1", "B2", "C1", "C2"]

# As palavras candidatas de cada nível: as do próprio nível mais as do nível
# imediatamente acima, para a palavra do dia puxar um pouco o aluno. O C2, que
# não tem nível acima, tira de todos.
LEVEL_POOL: dict[str, list[str]] = {
    "A1": ["A1", "A2"],
    "A2": ["A2", "B1"],
    "B1": ["B1", "B2"],
    "B2": ["B2", "C1"],
    "C1": ["C1", "C2"],
    "C2": ["A1", "A2", "B1", "B2", "C1", "C2"],
}

# Definições já obtidas, guardadas no processo: (palavra, variante) → definição.
# Perde-se quando o processo reinicia; é só para não repetir chamadas.
_definition_cache: dict[tuple[str, str], dict[str, Any]] = {}


# ─── ESCOLHA DA PALAVRA ───────────────────────────────────────────────────────

def _get_candidate_words(variant: str, level: str) -> list[dict]:
    """
    As palavras candidatas do word bank para esta variante e nível.

    Devolve uma lista de dicionários com a palavra, o tipo, o nível, a variante,
    se é um phrasal verb, se é uma expressão idiomática e a lista de origem.
    """
    from api.models import WordBankEntry

    levels = LEVEL_POOL.get(level, [level])

    entries = WordBankEntry.objects.filter(variant=variant, level__in=levels)

    return [
        {
            "word": entry.word,
            "type": entry.word_type,
            "level": entry.level,
            "variant": entry.variant,
            "is_phrasal_verb": entry.is_phrasal_verb,
            "is_idiom": entry.is_idiom,
            "source_list": entry.source_list,
        }
        for entry in entries
    ]


def pick_random_word(variant: str, level: str) -> dict | None:
    """Uma palavra ao acaso entre as candidatas; None se não houver nenhuma."""
    pool = _get_candidate_words(variant, level)
    if not pool:
        logger.warning(
            "[DictionaryService] Empty pool for variant=%s level=%s", variant, level
        )
        return None
    return random.choice(pool)



# ─── MERRIAM-WEBSTER (US) ─────────────────────────────────────────────────────

def _fetch_merriam_webster(word: str) -> dict[str, Any] | None:
    """
    A definição da palavra no Merriam-Webster Collegiate.

    Devolve a definição já no formato comum a todas as fontes, ou None se a
    chave da API não estiver configurada, o pedido falhar, ou a palavra não
    existir no dicionário.
    """
    if not MERRIAM_WEBSTER_API_KEY:
        logger.warning("[MW] MERRIAM_WEBSTER_API_KEY not set.")
        return None

    encoded = urllib.parse.quote(word)
    url = (
        f"https://www.dictionaryapi.com/api/v3/references/collegiate/json/"
        f"{encoded}?key={MERRIAM_WEBSTER_API_KEY}"
    )

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "AngloBot/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        logger.error("[MW] Request failed for '%s': %s", word, exc)
        return None

    if not data or not isinstance(data, list):
        return None

    # Quando a palavra não existe, o Merriam-Webster devolve uma lista de
    # sugestões de texto em vez de entradas.
    if isinstance(data[0], str):
        logger.info("[MW] No exact match for '%s'.", word)
        return None

    entry = data[0]

    # As definições curtas, que são as que vêm mais limpas.
    definitions = entry.get("shortdef", [])
    if not definitions:
        return None

    # Transcrição fonética. O Merriam-Webster usa notação própria, não IPA.
    hwi = entry.get("hwi", {})
    phonetic = ""
    if hwi.get("prs"):
        phonetic = hwi["prs"][0].get("mw", "")

    word_type = entry.get("fl", "")

    # O plural vem no campo das formas flexionadas.
    plural = ""
    if word_type == "noun":
        for ins in entry.get("ins", []):
            il = ins.get("il", "").lower()  # rótulo da flexão, por exemplo "plural"
            inf = ins.get("if", "")         # a forma flexionada
            if "pl" in il or "plural" in il:
                plural = inf.replace("*", "").strip()
                break
        # Sem plural rotulado, aceita-se a primeira forma flexionada se ela
        # tiver o aspecto de um plural da própria palavra.
        if not plural and entry.get("ins"):
            first_inf = entry["ins"][0].get("if", "")
            cleaned = first_inf.replace("*", "").strip()
            base = word.lower()
            if cleaned and cleaned.lower() in (base + "s", base + "es", base[:-1] + "ies"):
                plural = cleaned

    # A primeira frase de exemplo encontrada na árvore das definições.
    example = ""
    for d in entry.get("def", []):
        for sseq in d.get("sseq", []):
            for sense in sseq:
                if isinstance(sense, list) and len(sense) > 1:
                    for dt_item in sense[1].get("dt", []):
                        if isinstance(dt_item, list) and dt_item[0] == "vis":
                            for vis in dt_item[1]:
                                raw_ex = vis.get("t", "")
                                # As marcas de formatação do Merriam-Webster
                                # ({it}, {ldquo}, {b}, …) saem do texto.
                                example = re.sub(r"\{[^}]+\}", "", raw_ex).strip()
                                if example:
                                    break
                    if example:
                        break
            if example:
                break
        if example:
            break

    return {
        "word": word,
        "phonetic": phonetic,
        "type": word_type,
        "plural": plural,
        "definitions": definitions[:3],
        "example": example,
        "source": "merriam-webster",
    }


def _generate_example(word: str, definition: str, variant: str, level: str) -> str:
    """Uma frase de exemplo para a palavra, gerada pelo modelo; string vazia se falhar."""
    variant_label = "British" if variant == "UK" else "American"
    prompt = (
        f"Write one natural, correct example sentence in {variant_label} English "
        f"that clearly illustrates this meaning of the word \"{word}\":\n"
        f"Definition: {definition}\n\n"
        f"Rules:\n"
        f"- The sentence must use \"{word}\" naturally in context\n"
        f"- Appropriate for CEFR {level} level\n"
        f"- Use {variant_label} English spelling\n"
        f"- Return ONLY the sentence, no quotes, no explanation"
    )
    try:
        response = ollama_chat(
            call="dictionary_example",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
            top_p=0.9,
        )
        example = response["message"]["content"].strip()
        # O modelo às vezes devolve a frase entre aspas.
        example = example.strip('"').strip("'").strip()
        return example
    except Exception as exc:
        logger.error("[LLM Example] Failed for '%s': %s", word, exc)
        return ""




def _fetch_free_dictionary(word: str) -> dict[str, Any] | None:
    """
    A definição da palavra no Free Dictionary (api.dictionaryapi.dev).

    Devolve a definição já no formato comum a todas as fontes, ou None se o
    pedido falhar ou a palavra não existir no dicionário.
    """
    encoded = urllib.parse.quote(word)
    url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{encoded}"

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "AngloBot/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            logger.info("[FreeDict] Word not found: '%s'", word)
        else:
            logger.error("[FreeDict] HTTP error for '%s': %s", word, exc)
        return None
    except Exception as exc:
        logger.error("[FreeDict] Request failed for '%s': %s", word, exc)
        return None

    if not data or not isinstance(data, list):
        return None

    entry = data[0]

    # Transcrição fonética: usa-se a primeira entrada que traga texto, que
    # nesta fonte é IPA.
    phonetic = next(
        (p.get("text", "") for p in entry.get("phonetics", []) if p.get("text")),
        "",
    )

    definitions: list[str] = []
    example = ""
    word_type = ""
    plural = ""

    for meaning in entry.get("meanings", []):
        if not word_type:
            word_type = meaning.get("partOfSpeech", "")
        for defn in meaning.get("definitions", []):
            defn_text = defn.get("definition", "")
            if defn_text:
                definitions.append(defn_text)
            if not example:
                example = defn.get("example", "")
            if len(definitions) >= 3:
                break
        if len(definitions) >= 3:
            break

    # O plural, quando a entrada traz o campo das formas flexionadas.
    for inflection in entry.get("inflections", []):
        if "plural" in inflection.get("inflection", "").lower() or \
           inflection.get("inflectionOf", [{}])[0].get("text", "").lower() == word:
            plural = inflection.get("inflection", "")
            break

    # Sem esse campo, procura-se entre os sinónimos do sentido de nome uma
    # forma que seja o plural da própria palavra.
    if not plural:
        for meaning in entry.get("meanings", []):
            if meaning.get("partOfSpeech") == "noun":
                for syn in meaning.get("synonyms", []):
                    base = entry.get("word", word).lower()
                    if syn.lower() in (base + "s", base + "es", base[:-1] + "ies"):
                        plural = syn
                        break
                break

    if not definitions:
        return None

    return {
        "word": entry.get("word", word),
        "phonetic": phonetic,
        "type": word_type,
        "plural": plural,
        "definitions": definitions[:3],
        "example": example,
        "source": "free-dictionary",
    }


def _americanise(definition: dict[str, Any] | None, word: str) -> dict[str, Any] | None:
    """
    Uma definição do Free Dictionary pronta para uma conta americana.

    O texto passa pela lista de grafia (us_spelling.py). Dois campos não se
    convertem: a transcrição, que vem em IPA britânico e que mostrar com a
    marca US seria pior do que não mostrar, fica vazia; e a palavra passa a ser
    a do word bank, que já é a forma americana, e não a entrada do dicionário.
    """
    if not definition:
        return None
    return {
        **definition,
        "word": word,
        "phonetic": "",
        "plural": to_us_spelling(definition.get("plural", "")),
        "definitions": [to_us_spelling(text) for text in definition.get("definitions", [])],
        "example": to_us_spelling(definition.get("example", "")),
        "source": "free-dictionary-us",
    }


# ─── RECURSO AO MODELO DE LINGUAGEM ───────────────────────────────────────────

def _fetch_llm_definition(
    word: str,
    word_type: str,
    variant: str,
    level: str,
) -> dict[str, Any] | None:
    """
    A definição gerada pelo modelo, quando os dicionários não devolvem nada.

    O pedido exige transcrição em IPA e a grafia da variante. Devolve None
    quando o modelo falha ou não devolve JSON que se leia: é a última fonte da
    cadeia, e sem ela não há definição nenhuma.
    """

    variant_label = "British" if variant == "UK" else "American"
    type_label = word_type or "word"

    prompt = (
        f"You are an expert {variant_label} English lexicographer.\n"
        f"Provide a precise dictionary entry for the {type_label} \"{word}\" "
        f"at CEFR {level} level in {variant_label} English.\n\n"
        f"Respond ONLY with valid JSON in this exact format, nothing else:\n"
        f'{{\n'
        f'  "phonetic": "IPA transcription e.g. /wɜːd/",\n'
        f'  "type": "{type_label}",\n'
        f'  "plural": "plural form if noun, empty string otherwise",\n'
        f'  "definitions": ["first definition", "second definition"],\n'
        f'  "example": "A natural sentence using the word {word}."\n'
        f'}}\n\n'
        f"Rules:\n"
        f"- Phonetic MUST be IPA notation between slashes e.g. /wɜːd/\n"
        f"- Use {variant_label} English spelling throughout\n"
        f"- Plural: only fill if the word is a noun, otherwise leave empty string\n"
        f"- Definitions must be concise and accurate for CEFR {level}\n"
        f"- Example must use the word naturally in context\n"
        f"- Return ONLY the JSON object, no markdown, no explanation"
    )

    try:
        response = ollama_chat(
            call="dictionary_definition",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            top_p=0.9,
        )
        raw = response["message"]["content"].strip()

        # O modelo às vezes envolve o JSON em marcas de bloco de código.
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        parsed = json.loads(raw)

        return {
            "word": word,
            "phonetic": parsed.get("phonetic", ""),
            "type": parsed.get("type", word_type),
            "plural": parsed.get("plural", ""),
            "definitions": parsed.get("definitions", [])[:3],
            "example": parsed.get("example", ""),
            "source": "llm-fallback",
        }
    except Exception as exc:
        logger.error("[LLM Fallback] Failed for '%s': %s", word, exc)
        return None


# ─── A PALAVRA DO DIA ─────────────────────────────────────────────────────────

def _generate_word_of_the_day(variant: str, level: str) -> dict[str, Any]:
    """
    Escolhe uma palavra ao acaso para esta variante e nível, vai buscar a
    definição e monta a entrada que o browser mostra.

    Só gera: não grava nada. Quem decide quando chamar esta função e guarda o
    resultado em WordOfTheDayEntry são get_word_of_the_day e
    regenerate_word_of_the_day, mais abaixo.

    A entrada devolvida:

        "word"             a palavra
        "phonetic"         transcrição, em IPA ou na notação do Merriam-Webster
        "type"             classe da palavra (nome, verbo, adjectivo, …)
        "level"            o nível CEFR da própria palavra
        "variant"          a variante, "UK" ou "US"
        "definitions"      até três definições
        "examples"         uma frase por definição
        "example"          a primeira frase de "examples"
        "plural"           o plural, quando a palavra é um nome
        "is_phrasal_verb"  se é um phrasal verb
        "is_idiom"         se é uma expressão idiomática
        "source_list"      a lista de origem: oxford_3000, oxford_5000 ou c2
        "source"           quem deu a definição: merriam-webster,
                           free-dictionary, llm-fallback, error ou fallback
    """
    variant = variant.upper()
    level = level.upper()

    # A entrada de substituição, usada quando não há palavra candidata nenhuma.
    _fallback: dict[str, Any] = {
        "word": "example",
        "phonetic": "/ɪɡˈzɑːmpəl/",
        "type": "noun",
        "level": level,
        "variant": variant,
        "definitions": ["A thing characteristic of its kind or group."],
        # As duas chaves, como a forma declarada acima pede: `examples` é a
        # lista que fica gravada na linha, e `example` é a primeira dela, que é
        # o que o aluno lê. Com uma só, a palavra de substituição aparecia sem
        # frase nenhuma.
        "examples": ["This is an example sentence."],
        "example": "This is an example sentence.",
        "is_phrasal_verb": False,
        "is_idiom": False,
        "source_list": "fallback",
        "source": "fallback",
    }

    word_entry = pick_random_word(variant, level)
    if not word_entry:
        logger.error(
            "[DictionaryService] Empty word pool for %s/%s. "
            "Run: python manage.py load_word_bank",
            variant, level,
        )
        return _fallback

    word = word_entry["word"]
    word_type = word_entry.get("type", "")
    word_level = word_entry.get("level", level)
    is_phrasal = word_entry.get("is_phrasal_verb", False)
    is_idiom = word_entry.get("is_idiom", False)
    source_list = word_entry.get("source_list", "")

    # A definição pode já estar guardada no processo.
    cache_key = (word, variant)
    if cache_key in _definition_cache:
        cached = _definition_cache[cache_key].copy()
        cached.update({
            "level": word_level,
            "variant": variant,
            "is_phrasal_verb": is_phrasal,
            "is_idiom": is_idiom,
            "source_list": source_list,
        })
        return cached

    # A cadeia das fontes, por ordem: os dicionários primeiro, o modelo em
    # último. Na variante americana o Merriam-Webster é o dicionário próprio,
    # mas precisa de chave; sem ela — ou sem resposta dele — o Free Dictionary
    # é a segunda fonte, com o texto passado à grafia americana
    # (us_spelling.py), porque o que ele serve vem em britânico. Em UK não há
    # segundo dicionário: o Merriam-Webster escreve americano.
    definition: dict[str, Any] | None = None

    if variant == "US":
        definition = _fetch_merriam_webster(word)
        if not definition:
            definition = _americanise(_fetch_free_dictionary(word), word)
    else:
        definition = _fetch_free_dictionary(word)

    # Sem resposta de dicionário nenhum, a definição vem do modelo.
    if not definition:
        logger.info(
            "[DictionaryService] No dictionary answered for '%s' (%s). Using LLM fallback.",
            word, variant,
        )
        definition = _fetch_llm_definition(word, word_type, variant, word_level)

    # Nem dicionário nem modelo: a palavra fica sem definição. A entrada vai
    # marcada com origem "error" e não é guardada em lado nenhum — nem no
    # cache do processo, nem na palavra do dia —, para o pedido seguinte voltar
    # a tentar assim que uma das fontes responder.
    if not definition:
        logger.error("[DictionaryService] No source answered for '%s' (%s).", word, variant)
        return {
            "word": word,
            "phonetic": "",
            "type": word_type,
            "plural": "",
            "definitions": [f"Definition temporarily unavailable for '{word}'."],
            "examples": [],
            "example": "",
            "source": "error",
            "level": word_level,
            "variant": variant,
            "is_phrasal_verb": is_phrasal,
            "is_idiom": is_idiom,
            "source_list": source_list,
        }

    # Uma frase de exemplo por definição. A primeira usa a frase da API, se a
    # houver; as restantes são sempre geradas pelo modelo.
    definitions = definition.get("definitions", [])
    api_example = definition.get("example", "")
    examples: list[str] = []

    for idx, defn in enumerate(definitions):
        if idx == 0 and api_example:
            examples.append(api_example)
        else:
            examples.append(_generate_example(word, defn, variant, word_level))

    definition["examples"] = examples
    # "example" repete a primeira frase, para quem só mostra uma.
    definition["example"] = examples[0] if examples else ""

    # Guarda-se só a definição em si; os dados da palavra no word bank ficam
    # de fora, porque variam de entrada para entrada. O caminho de erro não
    # chega aqui: sai acima, sem passar pelo cache.
    _definition_cache[cache_key] = {
        k: v for k, v in definition.items()
        if k not in ("level", "variant", "is_phrasal_verb", "is_idiom", "source_list")
    }

    # Junta-se o que vem da entrada do word bank.
    definition.update({
        "level": word_level,
        "variant": variant,
        "is_phrasal_verb": is_phrasal,
        "is_idiom": is_idiom,
        "source_list": source_list,
    })

    return definition


def _save_word_of_the_day(
    *, date, variant: str, level: str, data: dict[str, Any], failed_attempts: int = 0,
) -> "WordOfTheDayEntry":  # noqa: F821 — import lazy abaixo, evita ciclo com models
    """
    Grava/substitui a entrada de hoje para (date, level, variant).

    `failed_attempts` conta as vezes em que a geração desta entrada acabou sem
    definição nenhuma. Fica na linha mesmo depois de uma tentativa correr bem,
    que é o que permite ver no admin com que frequência as fontes falham.
    """
    from ...models import WordOfTheDayEntry

    entry, _created = WordOfTheDayEntry.objects.update_or_create(
        date=date, level=level, variant=variant,
        defaults={
            "failed_attempts": failed_attempts,
            "word": data.get("word", ""),
            # O nível da própria palavra, que pode ser o seguinte ao do aluno
            # (LEVEL_POOL). O `level` da linha é o do aluno e é chave: são
            # coisas diferentes e ficam em campos diferentes.
            "word_level": data.get("level", ""),
            "phonetic": data.get("phonetic", ""),
            "type": data.get("type", ""),
            "plural": data.get("plural", ""),
            "definitions": data.get("definitions", []),
            "examples": data.get("examples", []),
            "is_phrasal_verb": data.get("is_phrasal_verb", False),
            "is_idiom": data.get("is_idiom", False),
            "source_list": data.get("source_list", ""),
            "source": data.get("source", ""),
        },
    )
    return entry


def get_word_of_the_day(variant: str, level: str, today=None) -> dict[str, Any]:
    """
    Palavra do dia — UMA por (date, level, variant), partilhada por
    todos os alunos nesse nível/variante nesse dia. Gera e persiste na
    primeira vez que for pedida num dia novo; pedidos seguintes no
    mesmo dia devolvem sempre a mesma (sem chamar o dicionário/LLM outra
    vez). Ver WordOfTheDayEntry em models/curriculum/word_of_the_day.py.

    `today` é o dia local do aluno (services/user/study_time.py:local_today),
    para a palavra mudar à meia-noite dele; sem ele, o dia do servidor.
    """
    from django.utils import timezone

    from ...models import WordOfTheDayEntry

    variant = variant.upper()
    level = level.upper()
    today = today or timezone.localdate()

    existing = WordOfTheDayEntry.objects.filter(
        date=today, level=level, variant=variant,
    ).first()
    # Uma entrada que ficou sem definição não é resposta: nenhuma fonte
    # respondeu quando ela foi gerada, e devolvê-la prendia a falha ao dia
    # inteiro, para todos os alunos deste nível e variante, mesmo depois de as
    # fontes voltarem. Em vez disso tenta-se de novo e a linha é substituída —
    # com a contagem das falhas a somar, que é o que fica para o admin.
    if existing and existing.source != "error":
        return existing.to_response_dict()

    failed_before = existing.failed_attempts if existing else 0
    data = _generate_word_of_the_day(variant, level)
    failed = failed_before + (1 if data.get("source") == "error" else 0)
    entry = _save_word_of_the_day(
        date=today, variant=variant, level=level, data=data, failed_attempts=failed,
    )
    return entry.to_response_dict()


def regenerate_word_of_the_day(variant: str, level: str, today=None) -> dict[str, Any]:
    """
    Força uma palavra NOVA para hoje, substituindo a entrada existente
    (se houver) — usado pelo botão de refresh manual, só quando o
    feature flag "word_of_the_day_manual_refresh" estiver ligado (ver
    api/views/user/vocabulary.py). Afeta TODOS os alunos desse
    nível/variante pelo resto do dia — é a mesma palavra "do dia" para
    todos, só que trocada mais cedo. `today` como em get_word_of_the_day.
    """
    from django.utils import timezone

    variant = variant.upper()
    level = level.upper()
    today = today or timezone.localdate()

    data = _generate_word_of_the_day(variant, level)
    entry = _save_word_of_the_day(
        date=today, variant=variant, level=level, data=data,
        failed_attempts=1 if data.get("source") == "error" else 0,
    )
    return entry.to_response_dict()

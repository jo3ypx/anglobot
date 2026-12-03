"""
api/services/practice/writing_feedback.py

Feedback formativo do writing do banco do Practice (guided_writing). Sem nota:
cada critério fica "cumprido" ou "a melhorar", com evidência.

Critérios: os mesmos do exame — Content, Communicative Achievement
(B1+), Organisation e Language, com os descritores de
services/ai/engines/writing_scoring.py (parafraseados das escalas de Writing da
Cambridge English) interpretados ao nível da unidade.

Contra as invenções do modelo:
1. o código mede primeiro o que é mensurável (número de palavras e de frases,
   os valores de uma ficha dada) e passa esses resultados ao modelo como
   factos. Os tópicos pedidos (\"your name\", \"your city\") não se medem por
   palavras-chave — \"I'm José\" trata o nome sem ter a palavra \"name\" —:
   o modelo diz se cada um foi tratado e cita a frase do aluno que o prova; o
   código confirma que a citação existe (sem ela, o tópico fica por tratar);
2. a resposta é JSON de formato fixo, temperatura 0;
3. cada ponto a melhorar tem de citar uma frase do texto do aluno; o código
   descarta os pontos cuja citação não existe no texto (mesma comparação
   usada nas respostas escritas: normalize_typed_answer);
4. no máximo MAX_IMPROVEMENTS pontos a melhorar e 1 ponto bem feito;
5. sem chamada ao modelo (ou com JSON inválido) devolve só as verificações do
   código, nunca texto inventado.

Os comentários vêm na língua da interface do aluno (`feedback_language`); as
citações ficam em inglês, como o aluno as escreveu. Os erros de ortografia
contam no critério Language e aparecem como pontos a melhorar. O registo pedido
é o da tarefa: numa mensagem para colegas, o modelo não pede linguagem formal.
"""
from __future__ import annotations

import logging
import re

from ..ai.engines.ollama_client import extract_json, ollama_text
from ..ai.engines.writing_scoring import (
    _criteria_descriptors_block,
    _writing_criteria,
)
from .bank_grading import normalize_typed_answer
from ..ai.config.exam_reference import NO_EXTERNAL_EXAM_RULE

logger = logging.getLogger("anglobot.practice_writing")

# Quantos pontos a melhorar se mostram ao aluno de cada vez.
MAX_IMPROVEMENTS = 3
# Palavras demasiado comuns para provarem que um tópico foi tratado.
STOPWORDS = {
    "a", "an", "and", "are", "about", "for", "from", "in", "is", "it", "of", "on", "or",
    "the", "to", "with", "your", "you", "own", "some", "new", "that", "this", "their",
}


def count_words(text: str) -> int:
    """Palavras do texto do aluno."""
    return len(re.findall(r"[\w'\u2019-]+", text or ""))


def count_sentences(text: str) -> int:
    """
    Frases do texto do aluno: pedaços entre pontos finais, de exclamação, de
    interrogação ou reticências que têm pelo menos uma letra ou algarismo. O
    contador do ecrã (countSentences, lib/practiceBank.ts) conta da mesma forma.
    """
    return sum(1 for part in re.split(r"[.!?\u2026]+", text or "") if re.search(r"\w", part))


def _topic_words(note: str) -> list[str]:
    """
    Palavras de conteúdo de um tópico da tarefa: em minúsculas, com mais de três
    letras e sem as palavras vazias de STOPWORDS.
    """
    return [w for w in re.findall(r"[a-z']+", (note or "").lower()) if len(w) > 3 and w not in STOPWORDS]


# Língua dos comentários do feedback, pela língua da interface.
FEEDBACK_LANGUAGES = {
    "en-GB": "English",
    "en-US": "English",
    "pt-PT": "European Portuguese (from Portugal, informal 'tu', never Brazilian forms)",
    "pt-BR": "Brazilian Portuguese (informal 'você')",
    "es": "Spanish (informal 'tú')",
}


def notes_coverage(text: str, notes: list[str]) -> list[dict]:
    """
    Por cada tópico pedido, se alguma das suas palavras aparece no texto.

    É uma verificação determinística (não decide o mérito): serve para o modelo
    não afirmar que um tópico foi ou não tratado sem base.
    """
    body = normalize_typed_answer(text)
    coverage = []
    for note in notes or []:
        words = _topic_words(note)
        coverage.append({
            "note": note,
            "mentioned": any(re.search(rf"\b{re.escape(w)}", body) for w in words) if words else False,
        })
    return coverage


def fact_file_coverage(text: str, fact_file: list[dict]) -> list[dict]:
    """
    Por cada campo da ficha que a tarefa dá (guided_writing com FACT_FILE:), se
    o valor aparece no texto: pelo menos uma das suas palavras (ou o número,
    na idade). Mesma forma e mesmo papel que notes_coverage.
    """
    body = normalize_typed_answer(text)
    coverage = []
    for entry in fact_file or []:
        value = str(entry.get("value") or "")
        words = [w for w in re.findall(r"[a-z0-9']+", value.lower()) if (w.isdigit() or len(w) > 2) and w not in STOPWORDS]
        coverage.append({
            "note": f"{entry.get('label')}: {value}",
            "mentioned": any(re.search(rf"\b{re.escape(w)}\b", body) for w in words) if words else False,
        })
    return coverage


def _quote_in_text(quote: str, text: str) -> bool:
    """
    True se a citação aparecer no texto do aluno, comparando os dois já
    normalizados. Serve para descartar citações que o modelo inventou.
    """
    quote = normalize_typed_answer(quote)
    return bool(quote) and quote in normalize_typed_answer(text)


# Tópicos que as tarefas pedem vezes sem conta e a forma como um aluno os
# escreve. Serve de rede: quando o texto tem claramente o tópico, ele conta
# como tratado mesmo que o modelo diga que não — dizer a um aluno que não
# escreveu o nome depois de ele escrever "I'm José" é o pior que pode
# acontecer neste ecrã.
_TOPIC_PATTERNS: list[tuple[tuple[str, ...], str]] = [
    (("name",), r"\b(?:i'm|i am|my name is|my name's|im)\s+[a-z]"),
    (("from", "country", "city", "town", "live", "where"), r"\b(?:i'm from|i am from|i live in|i come from)\b"),
    (("age", "old"), r"\b(?:i'm|i am)\s+\d+\b|\b\d+\s+years old\b"),
    (("job", "work", "study", "student"), r"\b(?:i work|i'm a|i am a|i study|i'm an|i am an)\b"),
    (("class", "school", "teacher", "room"), r"\b(?:class|school|teacher|room)\b"),
    (("family",), r"\b(?:family|brother|sister|mother|father|son|daughter|wife|husband)\b"),
    (("free", "hobb", "interest", "like"), r"\b(?:i like|i love|i enjoy|my hobb)\b"),
]


def _topic_in_text(topic: str, text: str) -> bool:
    """
    O texto mostra claramente este tópico? (rede determinística, sem o modelo)

    O gatilho procura-se no tópico INTEIRO, exemplo incluído, e não na chave de
    comparação: o exemplo é a forma que o livro espera do aluno, e há tópicos
    cuja cabeça não traz nenhuma das palavras da lista — «your hometown: *I'm
    from …*» só se reconhece pelo «from» do exemplo. O padrão continua a ser
    procurado apenas no texto do aluno, por isso o exemplo nunca conta como
    resposta.
    """
    body = normalize_typed_answer(text)
    if not body:
        return False
    lowered = (topic or "").lower()
    for words, pattern in _TOPIC_PATTERNS:
        if any(word in lowered for word in words) and re.search(pattern, body):
            return True
    return False


# Palavras da frase do aluno que uma reescrita proposta tem de manter, em
# fracção. Mais baixo do que o MIN_WORD_OVERLAP das respostas abertas (0.65) e
# sem limite de palavras novas, porque aqui as frases são de um parágrafo e uma
# correcção honesta troca mais palavras do que numa resposta de uma linha.
#
# Mede-se nos dois sentidos e fica o maior, porque uma proposta tanto pode
# reescrever a frase toda como só o seu fim: no primeiro caso conta o que ela
# guarda da frase do aluno, no segundo o que ela tem de vindo dele.
#
# O valor vem das cinco reescritas das fotografias de 3 de Outubro. As quatro
# que corrigiam a frase do aluno dão 80%, 80%, 71% e 65%; a que a deitava fora
# e escrevia outra dá 53%. É uma amostra pequena, e o número está aqui sozinho
# para ser fácil de afinar: serve para travar a substituição completa, não
# para julgar o estilo de uma correcção.
MIN_REWRITE_OVERLAP = 0.6

# As aspas em que o modelo embrulha a frase que propõe. A plica recta é a
# mesma personagem do apóstrofo inglês, por isso leva guardas: só conta como
# aspa quando não está encostada a uma letra, senão o "it's" de uma reescrita
# fechava-a a meio e sobrava "but it".
_QUOTE_PATTERNS = (
    r"(?<![^\W\d_])'(.{4,}?)'(?![^\W\d_])",
    r'"(.{4,}?)"',
    "\u2018(.{4,}?)\u2019",
    "\u201c(.{4,}?)\u201d",
    "\u00ab(.{4,}?)\u00bb",
)


def _proposed_rewrite(advice: str) -> str:
    """
    A frase que o conselho propõe em vez da do aluno, ou "" quando não propõe
    nenhuma.

    Um conselho pode ser só isso — "Add an example." — e esse não tem nada para
    conferir. Quando traz uma alternativa, ela vem entre aspas; fica a mais
    longa, que é a frase e não uma palavra citada de passagem.
    """
    found = [""]
    for pattern in _QUOTE_PATTERNS:
        found.extend(match.group(1).strip() for match in re.finditer(pattern, advice or ""))
    return max(found, key=len)


def _rewrite_keeps_the_learners_sentence(quote: str, advice: str) -> bool:
    """
    A frase proposta é uma correcção da do aluno, e não uma frase nova.

    Porque existe: o painel conferia que a citação existia no texto do aluno e
    aceitava o conselho tal como o modelo o escrevia. Numa das fotografias de 3
    de Outubro, o conselho sobre "If I would have to choose, I'd say the threat
    is real but much slower than people imagine" propunha "I think the threat is
    real, but it's happening more slowly than many people expect." — outra
    frase, com outro estilo, onde o erro era só o `would` depois do `if`.

    Sem alternativa proposta, não há nada a conferir e o conselho passa.
    """
    rewrite = _proposed_rewrite(advice)
    if not rewrite:
        return True
    original = re.findall(r"[\w'\u2019]+", (quote or "").lower())
    rewritten = re.findall(r"[\w'\u2019]+", rewrite.lower())
    if not original or not rewritten:
        return True
    kept = sum(1 for word in original if word in set(rewritten)) / len(original)
    taken = sum(1 for word in rewritten if word in set(original)) / len(rewritten)
    return max(kept, taken) >= MIN_REWRITE_OVERLAP


def _topic_key(topic: str) -> str:
    """
    Chave de comparação de um tópico pedido pela tarefa.

    Os tópicos do livro vêm com o exemplo à frente ("your name: *Hi/Hello, my
    name's …*"): o modelo devolve-os encurtados, com outra pontuação ou sem o
    exemplo, e a comparação exacta falhava — o tópico ficava por avaliar e
    aparecia ao aluno como "não encontrado", mesmo estando lá.
    """
    head = (topic or "").split(":")[0]
    return " ".join(re.findall(r"[a-z0-9']+", head.lower()))


# Palavras que fazem de um ponto da tarefa uma instrução de MANEIRA — como
# escrever — em vez de um tópico de conteúdo. Um tópico de conteúdo prova-se
# com uma frase citada ("I'm José" prova "your name"); uma maneira é uma
# propriedade do texto inteiro e nenhuma frase a prova.
_MANNER_WORDS = (
    "style", "styles", "register", "tone", "formal", "informal", "polite",
    "consistent", "consistency", "throughout", "keep to it", "keep to a",
)


def _is_a_manner_note(note: str) -> bool:
    """
    Este ponto da tarefa diz COMO escrever, e não O QUE dizer?

    Porque existe: os pontos vêm dos livros e dois deles são de estilo — "keep
    to a formal style throughout" (C2) e "choose a style, formal or informal,
    and keep to it" (C1). Ambos passavam pela conferência da citação, que
    nenhum deles pode passar, e saíam ao aluno como "não encontrado" ao lado de
    um critério de Eficácia comunicativa que dizia que a escrita era formal. O
    levantamento de 3 de Outubro apanhou os dois, nas duas variantes.

    Quem os julga é o critério, não a lista de tópicos: aqui ficam por decidir
    (`mentioned` a None), que é como o painel já mostra o que não se sabe — sem
    certo nem errado, mas à vista, porque a tarefa pediu-os.
    """
    lowered = (note or "").lower()
    return any(word in lowered for word in _MANNER_WORDS)


def writing_feedback(
    *, level: str, content: dict, answer: str, stage: str = "first", feedback_language: str = "en-GB",
) -> dict:
    """
    Feedback de um texto do aluno.

    Args:
        level:   nível da unidade (descritores dos critérios).
        content: content do PracticeExercise (task, notes, fact_file, source, possible_answer).
        answer:  texto do aluno.
        stage:   "first" ou "rewrite" (a reescrita só comenta o que mudou).
        feedback_language: língua da interface (\"pt-PT\", \"es\", ...): a dos
                 comentários.

    Returns:
        {"stage", "word_count", "word_count_target", "notes": [{"note", "mentioned"}],
         "criteria": [{"name", "met", "comment"}], "improvements": [{"quote", "advice"}],
         "strength": {"quote", "comment"} | None, "possible_answer": str | None,
         "model_failed": bool}
    """
    criteria = _writing_criteria(level or "B1")
    words = count_words(answer)
    all_notes = list(content.get("notes") or [])
    # Os pontos de maneira saem da lista que vai ao modelo: ele não os pode
    # provar com uma citação, e a resposta dele só serviria para os marcar
    # como em falta.
    notes = [note for note in all_notes if not _is_a_manner_note(note)]
    fact_coverage = fact_file_coverage(answer, content.get("fact_file") or [])
    target = content.get("word_count") or ""
    comment_language = FEEDBACK_LANGUAGES.get(feedback_language, "English")

    facts = [f"WORD COUNT (counted by the app): {words}"]
    if "sentence" in target.lower():
        facts.append(f"SENTENCE COUNT (counted by the app): {count_sentences(answer)}")
    if target:
        facts.append(f"REQUIRED LENGTH: {target}")
    for item in fact_coverage:
        facts.append(
            f"TOPIC \"{item['note']}\": {'mentioned' if item['mentioned'] else 'not found'} in the answer (checked by the app)"
        )

    schema_lines = ",\n".join(
        f'    {{"name": "{name}", "met": <true|false>, "comment": "<one short sentence>"}}' for name in criteria
    )
    prompt = (
        f"You are an experienced Cambridge English examiner giving formative feedback on a "
        f"{level or 'B1'} level writing task. There is no mark: for each criterion say whether it is met.\n\n"
        f"TASK THE LEARNER HAD TO DO:\n{content.get('task', '')}\n\n"
        + ("TOPICS THE TASK ASKED FOR:\n" + "\n".join(f"- {n}" for n in notes) + "\n\n" if notes else "")
        + (
            "FACT FILE THE LEARNER HAD TO USE:\n"
            + "\n".join(f"- {entry.get('label')}: {entry.get('value')}" for entry in content.get("fact_file") or [])
            + "\n\n"
            if content.get("fact_file") else ""
        )
        + "FACTS ALREADY CHECKED BY THE APP (treat as true, never contradict them):\n"
        + "\n".join(f"- {fact}" for fact in facts)
        + f"\n\nLEARNER'S TEXT:\n{answer or '(no text submitted)'}\n\n"
        + ("This is a rewrite: comment only on what changed.\n\n" if stage == "rewrite" else "")
        + f"Assess the text against these criteria, interpreted at {level or 'B1'} level:\n\n"
        f"{_criteria_descriptors_block(criteria)}\n\n"
        "Respond ONLY with valid JSON in this exact format, nothing else:\n"
        "{\n"
        + (
            "  \"topics\": [{\"topic\": \"<topic exactly as listed above>\", \"covered\": <true|false>, "
            "\"quote\": \"<the learner's sentence that covers it, copied word for word, or empty>\"}],\n"
            if notes else ""
        )
        + "  \"criteria\": [\n" + schema_lines + "\n  ],\n"
        f"  \"improvements\": [{{\"quote\": \"<exact sentence copied from the learner's text>\", \"advice\": \"<one short sentence>\"}}],\n"
        "  \"strength\": {\"quote\": \"<exact sentence copied from the learner's text>\", \"comment\": \"<one short sentence>\"}\n}\n\n"
        "Rules:\n"
        f"- At most {MAX_IMPROVEMENTS} items in \"improvements\", and exactly one \"strength\".\n"
        "- Every \"quote\" MUST be copied word for word from the learner's text. Never write a sentence "
        "the learner did not write, and never correct the quote.\n"
        "- Put the correction or the advice in \"advice\", not in the quote.\n"
        "- Use only the facts above for length; never invent numbers.\n"
        + (
            "- For every topic the task asked for, say if the text covers it and quote the sentence that does. "
            "A topic is covered by its meaning, not by a word: \"I'm José\" covers \"your name\".\n"
            "- Never contradict \"topics\" in the comments: if a topic is covered, do not say it is missing.\n"
            if notes else ""
        )
        + "- Spelling mistakes are Language mistakes: if there are any, Language is not met, and each "
        "misspelt sentence goes in \"improvements\" with the correct spelling in \"advice\".\n"
        "- Judge the register by the task: a message to friends or classmates is informal; never ask for "
        "more formal language unless the task asks for it.\n"
        f"- Write every \"comment\" and \"advice\" in {comment_language}, in very simple words for a "
        f"{level or 'B1'} learner. Keep every \"quote\" exactly as the learner wrote it, in English.\n"
        f"- An \"advice\" that proposes different English words is still written in {comment_language}: "
        f"the sentence around the proposal is in {comment_language} and only the English words you "
        f"propose stay in English.\n"
        f"- The learner is learning English and the text MUST be in English. Never ask them to translate "
        f"anything into {comment_language}, never say a word is \"not translated\", and never suggest a "
        f"{comment_language} word as a replacement for an English one: the English you propose is always "
        f"English.\n"
        "- Ask only for what the task asks. If the task does not list something, its absence is not a "
        "problem and must not appear in a comment or in \"improvements\".\n"
        f"- {NO_EXTERNAL_EXAM_RULE}\n"
        "- Return ONLY the JSON object, no markdown, no explanation."
    )

    result = {
        "stage": stage,
        "word_count": words,
        "word_count_target": target,
        "notes": list(fact_coverage),
        "criteria": [],
        "improvements": [],
        "strength": None,
        "possible_answer": None,
        "model_failed": False,
    }

    try:
        raw = ollama_text(
            call="practice_writing_feedback",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            top_p=1.0,
            response_format="json",
        )
        data = extract_json(raw)
    except Exception as exc:  # noqa: BLE001 — qualquer falha do modelo dá feedback só com os factos
        logger.warning("practice writing feedback failed: %s", exc)
        result["model_failed"] = True
        return result

    # Tópicos: contam como tratados com uma citação que existe mesmo no texto.
    # A comparação do nome é por palavras (_topic_key), porque o modelo devolve
    # o tópico encurtado ou com outra pontuação.
    judged: dict[str, bool] = {}
    for item in data.get("topics") or []:
        if not isinstance(item, dict):
            continue
        name = _topic_key(str(item.get("topic", "")))
        quote = str(item.get("quote", "")).strip()
        if not name:
            continue
        judged[name] = bool(item.get("covered")) and bool(quote) and _quote_in_text(quote, answer)

    # Um tópico só é dado como em falta quando o modelo o avaliou. Sem
    # avaliação (não veio na resposta, ou o nome não bateu certo), fica por
    # decidir: dizer "não encontrado" a um aluno que escreveu o que lhe pediram
    # é pior do que não dizer nada.
    topic_notes = []
    for note in all_notes:
        if _is_a_manner_note(note):
            # Fica à vista, sem veredicto: quem o julga é o critério.
            topic_notes.append({"note": note, "mentioned": None})
            continue
        key = _topic_key(note)
        if _topic_in_text(note, answer):
            # O texto mostra o tópico (o aluno escreveu o nome, a idade, de
            # onde é): conta, mesmo que o modelo diga que não.
            mentioned: bool | None = True
        else:
            mentioned = judged.get(key)
        topic_notes.append({"note": note, "mentioned": mentioned})
    result["notes"] = topic_notes + list(fact_coverage)

    by_name = {c: None for c in criteria}
    for item in data.get("criteria") or []:
        # Mesma guarda da volta dos tópicos: o modelo às vezes devolve a lista
        # com os nomes soltos em vez de objectos.
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip().lower().replace(" ", "_")
        if name in by_name and by_name[name] is None:
            by_name[name] = {
                "name": name,
                "met": bool(item.get("met")),
                "comment": str(item.get("comment", "")).strip(),
            }
    result["criteria"] = [by_name[c] or {"name": c, "met": False, "comment": ""} for c in criteria]

    for item in data.get("improvements") or []:
        quote = str(item.get("quote", "")).strip()
        advice = str(item.get("advice", "")).strip()
        if advice and _quote_in_text(quote, answer):
            if not _rewrite_keeps_the_learners_sentence(quote, advice):
                logger.info("[Practice writing] advice dropped, the rewrite replaces the learner's sentence")
                continue
            result["improvements"].append({"quote": quote, "advice": advice})
        if len(result["improvements"]) == MAX_IMPROVEMENTS:
            break

    strength = data.get("strength") or {}
    quote = str(strength.get("quote", "")).strip()
    comment = str(strength.get("comment", "")).strip()
    if comment and _quote_in_text(quote, answer):
        result["strength"] = {"quote": quote, "comment": comment}

    if stage == "rewrite":
        result["possible_answer"] = content.get("possible_answer") or None
    return result

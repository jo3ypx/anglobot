"""
api/services/lesson/script/open_checks.py

O que o código confere num momento aberto de uma lição ("open" no guião): a
resposta é livre, mas há um facto que tem de estar lá (um país, uma
nacionalidade). A verificação, a correcção e a fala do bot são determinísticas:
`praise` diz o que ficou bem ("Great! You're from **Portugal**.") e `reply`
junta a correcção ou a nota. O modelo não reage às respostas: uma reacção
livre a um facto que o código já conferiu sai sem sentido ("You're from a
different place!").

Tipos de `check`:
  {"kind": "country", "save_as": "country"}
      Um país. Escrito noutra língua ("Alemanha"), o código ensina o nome
      inglês e aceita. Guarda o nome inglês em facts[save_as].
  {"kind": "nationality", "from_fact": "country", "save_as": "nationality"}
      Uma nacionalidade. Com facts[from_fact], tem de ser a desse país; se não
      for, o código diz qual é e segue.
  {"kind": "sentence", "needs": "nationality", "subjects": ["He's", "She's"]}
      Uma frase com uma nacionalidade e o verbo be antes dela ("She's
      Colombian", "Shakira is Colombian"). Sem o verbo, o código mostra a frase
      com o 1.º sujeito de `subjects`.
      Com "people": [{"names": ["Ricky Rubio", "Rubio"], "nationality": "Spanish", "label"?}, …]
      e "min": 2, frases sobre essas pessoas: a nacionalidade de cada uma tem de
      estar certa (uma errada dá nova tentativa) e têm de ser `min` pessoas.
  {"kind": "countries", "save_as": "countries", "min": 1, "exclude": ["Japan"]}
      Uma lista de países ("Germany, France and Canada"). Os que vierem
      noutra língua recebem o nome inglês; guarda os nomes ingleses.
      `exclude` (opcional, nomes ingleses como em countries.py) são países
      que não contam, por exemplo os que já estão na imagem ("What OTHER
      countries do you know?"): só com esses, nova tentativa a pedir outros.
  {"kind": "contains", "any": ["I'm", "I am"], "example": "I'm from Brazil.",
   "hint": "Use *I'm* in your sentence.", "target": "form"}
      A resposta tem de ter uma das expressões de `any` (sem maiúsculas nem
      apóstrofo tipográfico). Guarda o texto em facts[save_as] quando há
      save_as.

      Um `contains` **nunca recusa uma resposta**. O `any` é um
      alvo de ensino, não uma cancela: a pergunta ("quem te faz rir? porquê?")
      já foi respondida, e o que falta é a forma. Quem responde com uma
      estrutura melhor do que a esperada (*as his jokes are ridiculous*, *so I
      always end up laughing*) não leva com "Say why, with *because*", que
      naquelas frases manda escrever pior inglês. Os três desfechos:
        - com o alvo: o elogio de sempre ("Good! You used *because*.");
        - sem o alvo mas com uma expressão **acima do nível** (above_level.py):
          congratula pela expressão que o aluno escreveu, e não diz mais nada —
          mandar usar *because* quem escreveu *seeing as* é condescendente;
        - sem o alvo: aceita e ensina, com o `example` como acrescento.
      `target` escolhe a fala da nota: "form" (por omissão, o alvo é a
      estrutura da lição) ou "content" (o alvo é o que a resposta menciona).
      `required: true` traz de volta a nova tentativa, para um step que precise
      mesmo da estrutura.
  {"kind": "free"}
      Qualquer resposta com texto.

      Uma mensagem que seja **só uma pergunta curta** ("what do you mean?",
      "can I write in Portuguese?") vai ao bot em vez de contar como a
      resposta, como nos outros tipos: a contar, o momento fecharia e a
      pergunta do aluno ficaria sem resposta.
      `answer_can_be_a_question: true` desliga isto nos momentos em que a
      resposta **é** uma pergunta: o B2 Unit 1 pede o que duas pessoas
      disseram uma à outra (*"Can I have a photo?"*) e o C1 Unit 1 pede o que
      se perguntaria a um animal. Quem sabe isso é o guião, não o texto do
      aluno — por isso é uma marca da fixture e não um detector.

`save_as` (opcional) vale em todos os tipos: guarda o que o aluno escreveu em
facts[save_as], para os blocos seguintes do guião lhe pegarem. O resumo do fim
não o mostra: devolver ao aluno o que ele escreveu não lhe ensina nada.

`suggestions` (opcional) são respostas curtas escritas no guião, mostradas em
botões por baixo da caixa de texto. Não passam por aqui — vão no evento do
bloco (engine) — mas vivem no mesmo `check` porque são a ajuda desta pergunta.
São fixas de propósito: uma ajuda vinda do modelo muda a cada sessão.

Nos tipos que precisam mesmo de um facto (`country`, `nationality`,
`countries`, `sentence` — o código guarda o país, ensina a nacionalidade), sem
o facto pedido a 1.ª resposta dá uma nova tentativa com um exemplo; à 2.ª o
código segue em frente (MAX_ATTEMPTS), para ninguém ficar preso, e a fala do
fim não soa a desistência.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .above_level import find_above_level, praise_line
from .countries import country_by_name, find_countries, find_country, find_nationality, normalize

# As verificações que um momento aberto pode pedir.
CHECK_KINDS = {"country", "countries", "nationality", "sentence", "contains", "free"}
# Tentativas antes de o bot desistir de obter o facto e seguir em frente.
MAX_ATTEMPTS = 2

# A fala de quem não deu o facto depois das tentativas. Diz que o assunto
# fica em aberto: um fecho seco soa a desistência e corta a conversa a quem
# ainda lá quer voltar.
MOVED_ON = "That's fine — we can come back to it later. Let's carry on."

# Mensagens que não são uma resposta ao momento aberto: o aluno cumprimentou o
# bot ou escreveu uma interjeição. O motor manda-as ao bot como mensagem — a
# mesma porta das perguntas —, o bot responde naturalmente e o momento continua
# à espera. Sem esta lista, e com o `contains` a aceitar sempre, um "hello"
# conta como resposta e vai parar ao resumo do fim debaixo do rótulo da
# pergunta. Só conta quando é a mensagem **inteira**: "hello, my brother
# makes me laugh" é uma resposta.
NOT_AN_ANSWER = {
    "hello", "hello there", "hi", "hi there", "hey", "hey there", "good morning",
    "good afternoon", "good evening", "hiya", "yo", "bye", "goodbye", "see you",
    "thanks", "thank you", "thanks a lot", "ok", "okay", "k", "sure", "hmm", "hm",
    "lol", "haha", "test", "testing", "asd", "asdf", "blah", "nothing",
}


# Quantas palavras pode ter uma pergunta para se aceitar que ela é sobre a
# tarefa e não a resposta. Uma pergunta ao bot a meio de uma lição é curta
# ("what do you mean?", "how long does it need to be?"); uma resposta que por
# acaso é uma pergunta costuma trazer conteúdo à volta. O limite só existe para
# um `free` sem a marca `answer_can_be_a_question`.
META_QUESTION_MAX_WORDS = 12


def _cleaned(text: str) -> str:
    """Só letras, apóstrofos e espaços, em minúsculas e sem espaços a mais."""
    lowered = (text or "").lower().replace(chr(0x2019), chr(39))
    return " ".join(re.sub(r"[^a-z' ]+", " ", lowered).split())


def _is_a_bare_question(text: str) -> bool:
    """A mensagem inteira é uma pergunta curta e mais nada.

    Uma frase só, a acabar em "?", até META_QUESTION_MAX_WORDS palavras. "My
    first day. Do you know that feeling?" não conta (são duas frases), e uma
    pergunta longa também não: quanto mais palavras, mais provável é que seja
    a resposta.
    """
    stripped = (text or "").strip()
    if not stripped.endswith("?") or len(stripped.split()) > META_QUESTION_MAX_WORDS:
        return False
    return len([part for part in re.split(r"[.!?]+", stripped) if part.strip()]) == 1


def is_not_an_answer(text: str, check: dict | None = None) -> bool:
    """
    A mensagem é só um cumprimento ou uma interjeição, sem resposta nenhuma.

    Com o `check` do momento, uma mensagem que seja **um alvo do próprio
    `any`** nunca conta como cumprimento: o momento de conteúdo do B1
    Unit 2 ("How does the girl feel?") aceita *ok* como maneira de o dizer, e
    *ok* também está na lista dos cumprimentos. Manda o guião daquele momento;
    nos outros, um "ok" solto continua a não ser uma resposta.
    """
    cleaned = _cleaned(text)
    if cleaned not in NOT_AN_ANSWER:
        return False
    return not any(_cleaned(item) == cleaned for item in (check or {}).get("any") or [])


@dataclass
class CheckResult:
    """O que o código decidiu sobre a resposta do aluno a um momento aberto."""

    # "ok": certo (ou corrigido pelo código) e segue; "retry": nova tentativa;
    # "moved_on": sem o facto depois de MAX_ATTEMPTS, segue na mesma.
    status: str
    # Fala do código (correcção, nova tentativa, nota).
    reply: str = ""
    facts: dict = field(default_factory=dict)
    # O que ficou bem, dito antes da nota (só nas respostas aceites).
    praise: str = ""
    # A mensagem conta como a resposta do aluno a este momento. É por este
    # campo, e não pelo status, que o motor decide se uma mensagem acabada em
    # "?" é uma pergunta ao bot: um `contains` devolve sempre "ok", por isso o
    # status não serve para esta decisão.
    #
    # Não é o mesmo que "o alvo estava lá". Num `free` é sempre verdadeiro, porque o
    # momento aceita tudo de propósito e a resposta pode ser uma pergunta
    # inteira — no B2 Unit 1 pede-se o que duas pessoas disseram uma à outra, e
    # "Can I have a photo?" é a resposta. No ramo do `nationality` que ensina a
    # nacionalidade certa também é verdadeiro: a fala do código já responde ao
    # que o aluno perguntou, melhor do que o modelo responderia.
    counts_as_answer: bool = True


def _capital_note(answer: str, word: str) -> str:
    """Nota sobre a maiúscula quando o aluno escreveu o nome/nacionalidade em minúsculas."""
    if word in answer or word[0].islower():
        return ""
    if word.lower() in answer or normalize(word) in normalize(answer):
        return f" Remember: it starts with a capital letter — **{word}**."
    return ""


def _saved(check: dict, text: str) -> dict:
    """O texto do aluno guardado em facts[save_as], quando o guião o pede.

    Serve o resumo do fim: sem `save_as`, uma resposta aberta que não seja um
    país nem uma nacionalidade fica na sessão e não aparece em lado nenhum.
    """
    name = check.get("save_as")
    return {name: text.strip()} if name else {}


def check_open(check: dict, answer: str, facts: dict, attempt: int, *, level: str = "") -> CheckResult:
    """
    Confere uma resposta a um momento aberto.

    Args:
        check:   o `check` do bloco.
        answer:  o que o aluno escreveu.
        facts:   factos já guardados na sessão (ex.: {"country": "Portugal"}).
        attempt: tentativa actual (1, 2, ...).
        level:   nível do step ("B1"), para reconhecer uma expressão acima dele
                 (above_level.py). Sem nível não há elogio, só a nota.

    `praise` no check (opcional) troca a fala de elogio de uma resposta aceite
    (ex.: "Good guess!" num palpite, em vez de "Great! That's one country.").
    """
    result = _check_open(check, answer, facts, attempt, level)
    # Uma nova tentativa ou um "segue na mesma" nunca são uma resposta dada:
    # nos tipos que continuam a pedir o facto, é isto que mantém a regra de uma
    # pergunta a meio ir ao bot.
    if result.status != "ok":
        result.counts_as_answer = False
    if check.get("praise") and result.status == "ok" and result.counts_as_answer:
        # Só troca o elogio de uma resposta que trouxe o que o momento pedia.
        # Na resposta aceite **sem** o alvo, o `praise` é a nota de ensino e
        # leva o `example` dentro: trocá-la por "Good guess!" apagaria o
        # modelo que o aluno tem a seguir.
        result.praise = str(check["praise"])
    return result


def _check_open(check: dict, answer: str, facts: dict, attempt: int, level: str = "") -> CheckResult:
    """
    Avalia a resposta a um momento aberto, segundo o tipo de verificação
    declarado no guião.

    Args:
        check: a verificação do bloco, com a sua `kind`.
        answer: o que o aluno escreveu.
        facts: os factos já recolhidos neste step.
        attempt: o número da tentativa; a partir de MAX_ATTEMPTS o momento segue
            em frente mesmo sem o facto.
        level: o nível CEFR do aluno.

    Returns:
        Um CheckResult com o estado, a fala do código e os factos a guardar.
    """
    kind = check.get("kind")
    text = answer.strip()
    last_try = attempt >= MAX_ATTEMPTS

    if kind == "free":
        # O momento aceita qualquer texto, por isso aceita também uma pergunta
        # — mas uma pergunta curta e sozinha é quase sempre sobre a tarefa, e
        # não a resposta: a contar como resposta, o momento fecharia e a
        # pergunta ficaria sem resposta. Vai ao bot pela mesma porta dos
        # outros tipos, e o momento continua à espera.
        #
        # Nos momentos em que a resposta **é** uma pergunta, o guião diz-lho
        # (`answer_can_be_a_question`): no B2 Unit 1 pede-se o que duas pessoas
        # disseram uma à outra e "Can I have a photo?" é a resposta. Isso
        # sabe-se do guião, não do texto do aluno.
        a_question = _is_a_bare_question(text) and not check.get("answer_can_be_a_question")
        return CheckResult(status="ok", facts=_saved(check, text), praise="Thank you!",
                           counts_as_answer=not a_question)

    if kind == "country":
        match = find_country(text)
        if match is None:
            if last_try:
                return CheckResult(status="moved_on", reply=MOVED_ON)
            return CheckResult(
                status="retry",
                reply="Write the name of your country in English. For example: *Brazil*.",
            )
        name = match.country.name
        facts = {check.get("save_as", "country"): name}
        display = name[0].upper() + name[1:]
        if not match.written_in_english:
            return CheckResult(status="ok", reply=f"In English, we say **{display}**.", facts=facts,
                               praise="Thank you!")
        return CheckResult(status="ok", reply=_capital_note(text, name.removeprefix("the ")).strip(), facts=facts,
                           praise=f"Great! You're from **{display}**.")

    if kind == "nationality":
        expected_country = country_by_name(facts.get(check.get("from_fact", ""), ""))
        found = find_nationality(text)
        save = {check.get("save_as", "nationality"): None}
        if expected_country is not None:
            nationality = expected_country.nationality
            save[check.get("save_as", "nationality")] = nationality
            if found is not None and found.nationality == nationality:
                return CheckResult(status="ok", reply=_capital_note(text, nationality).strip(), facts=save,
                                   praise=f"That's right! You're **{nationality}**.")
            place = expected_country.name
            place = place[0].upper() + place[1:]
            return CheckResult(
                status="ok",
                reply=f"People from {place} are **{nationality}**. So you're {nationality}!",
                facts=save,
            )
        if found is not None:
            save[check.get("save_as", "nationality")] = found.nationality
            return CheckResult(status="ok", reply=_capital_note(text, found.nationality).strip(), facts=save,
                               praise=f"Great! You're **{found.nationality}**.")
        if last_try:
            return CheckResult(status="moved_on", reply=MOVED_ON)
        return CheckResult(status="retry", reply="Write your nationality in English. For example: *I'm Brazilian.*")

    if kind == "sentence" and check.get("people"):
        return _people_sentences(check, text, last_try)

    if kind == "sentence":
        found = find_nationality(text)
        if found is None:
            if last_try:
                return CheckResult(status="moved_on", reply=MOVED_ON)
            return CheckResult(
                status="retry",
                reply="Use a nationality in your sentence. For example: *She's Brazilian.*",
            )
        # "She's Colombian", "Shakira is Colombian" e "They're Italian" servem:
        # o que conta é haver o verbo be antes da nacionalidade.
        subjects = check.get("subjects") or ["He's", "She's"]
        lowered = text.lower().replace("\u2019", "'")
        position = lowered.find(found.nationality.lower())
        has_be = re.search(r"(\bis\b|\bare\b|'s\b|'re\b|\bam\b|'m\b)", lowered[:position]) is not None
        notes = []
        if not has_be:
            notes.append(f"In a sentence, we say: *{subjects[0]} {found.nationality}.*")
        capital = _capital_note(text, found.nationality).strip()
        if capital:
            notes.append(capital)
        praise = f"Good! You used the nationality *{found.nationality}*." if has_be else "Good!"
        return CheckResult(status="ok", reply=" ".join(notes),
                           facts={"person_nationality": found.nationality, **_saved(check, text)},
                           praise=praise)

    if kind == "countries":
        found = find_countries(text)
        excluded = {name.lower() for name in check.get("exclude") or []}
        matches = [m for m in found if m.country.name.lower() not in excluded]
        if len(matches) < int(check.get("min", 1)):
            if last_try:
                return CheckResult(status="moved_on", reply=MOVED_ON)
            if found and excluded:
                # Só países que não contam (os da imagem): pede outros.
                shown = [m.country.name for m in found]
                verb = "is" if len(shown) == 1 else "are"
                return CheckResult(
                    status="retry",
                    reply=f"{_capital(_join(f'**{name}**' for name in shown))} {verb} in the picture. "
                          "Write **other** countries. For example: *Portugal, India and Peru.*",
                )
            return CheckResult(
                status="retry",
                reply="Write the names of some countries in English. For example: *Germany, France and Canada.*",
            )
        names = [m.country.name for m in matches]
        # O nome inglês ensina-se para todos, mesmo os que não contam ("Alemanha").
        translated = [m.country.name for m in found if not m.written_in_english]
        facts = {check.get("save_as", "countries"): names}
        reply = ""
        if translated:
            reply = "In English, we say " + _join(f"**{name}**" for name in translated) + "."
        count = len(names)
        praise = "Great! That's one country." if count == 1 else f"Great! That's {count} countries."
        return CheckResult(status="ok", reply=reply, facts=facts, praise=praise)

    if kind == "contains":
        lowered = f" {text.lower().replace(chr(0x2019), chr(39))} "
        wanted = [str(item).lower().replace(chr(0x2019), chr(39)) for item in check.get("any") or []]
        used = next(
            (original for original, item in zip(check.get("any") or [], wanted)
             if re.search(rf"(?<![a-z']){re.escape(item)}(?![a-z])", lowered)),
            None,
        )
        saved = _saved(check, text)
        # O acima do nível vem primeiro: quem escreve "seeing as he does
        # impressions" usou de facto o *as he* da lista, mas o que merece ser
        # dito é o *seeing as*. O `any` deste momento vai como `skip`: um alvo
        # da lição nunca é "um passo à frente do que a lição pede".
        better = find_above_level(text, level, skip=check.get("any") or [])
        if better is not None:
            return CheckResult(status="ok", facts=saved, praise=praise_line(better))
        if used is not None:
            return CheckResult(status="ok", facts=saved, praise=f"Good! You used *{used}*.")
        # `required` é a única maneira de um `contains` voltar a pedir outra
        # tentativa: sem ele, a resposta é sempre aceite.
        if check.get("required"):
            if last_try:
                return CheckResult(status="moved_on", reply=MOVED_ON)
            hint = check.get("hint") or "Try again."
            example = check.get("example")
            return CheckResult(status="retry", reply=f"{hint} For example: *{example}*" if example else hint)
        return CheckResult(status="ok", facts=saved, praise=_teaching_note(check), counts_as_answer=False)

    raise ValueError(f"unknown open check kind {kind!r}")


def _teaching_note(check: dict) -> str:
    """
    A fala de uma resposta aceite sem o alvo: aceita primeiro, ensina depois, e
    nunca diz que a resposta está errada. O `example` do guião é o modelo; sem
    ele, só o agradecimento.
    """
    example = check.get("example")
    if not example:
        return "Thanks!"
    if check.get("target") == "content":
        return f"Thanks! Here's one way to put it: *{example}*"
    return ("Good answer! Here's another way to say it, with the words from this lesson: "
            f"*{example}*")


def _people_sentences(check: dict, text: str, last_try: bool) -> CheckResult:
    """
    Frases sobre pessoas conhecidas (1B §2d: "Ricky Rubio is Spanish."): em cada
    frase, a pessoa (nome ou apelido, sem contar acentos) e a nacionalidade têm
    de bater certo com `people`. Uma nacionalidade errada dá nova tentativa com
    a pista de olhar outra vez; `min` pessoas diferentes certas (1 por omissão).
    """
    people = check["people"]
    wanted = int(check.get("min", 1))
    right: list[str] = []
    wrong: list[tuple[str, str]] = []
    for sentence in re.split(r"[.!?\n]+", text):
        padded = f" {normalize(sentence)} "
        person = next((p for p in people if any(f" {normalize(n)} " in padded for n in p["names"])), None)
        found = find_nationality(sentence)
        if person is None or found is None:
            continue
        label = person.get("label") or person["names"][0]
        if found.nationality.lower() == person["nationality"].lower():
            if label not in right:
                right.append(label)
        else:
            wrong.append((label, person["nationality"]))
    example = check.get("example", "Ricky Rubio is Spanish.")
    if wrong and not last_try:
        name, nationality = wrong[0]
        return CheckResult(status="retry", reply=f"Think again: what nationality is **{name}**?")
    if not right:
        if last_try:
            reply = " ".join(f"**{name}** is **{nationality}**." for name, nationality in wrong)
            return CheckResult(status="moved_on", reply=(reply + " Let's carry on.").strip())
        return CheckResult(status="retry", reply=f"Write about these people. For example: *{example}*")
    if len(right) < wanted and not last_try:
        return CheckResult(status="retry", reply="Good! Now write one more sentence, about another person.")
    notes = [f"**{name}** is **{nationality}**." for name, nationality in wrong]
    capital = " ".join(filter(None, (_capital_note(text, p["nationality"]).strip()
                                     for p in people if (p.get("label") or p["names"][0]) in right)))
    if capital:
        notes.append(capital)
    # "Javier Hernández and Guillermo Ochoa, and Ricky Rubio": vírgula quando um nome já tem "and".
    who = (", ".join(right[:-1]) + ", and " + right[-1]) if len(right) > 1 and any(" and " in n for n in right) \
        else _join(right)
    return CheckResult(status="ok", reply=" ".join(notes), facts=_saved(check, text),
                       praise=f"Good! You wrote about {who}.")


def _capital(text: str) -> str:
    """A primeira letra em maiúscula, mesmo dentro de negrito ("**the UK**" → "**The UK**")."""
    for index, char in enumerate(text):
        if char.isalpha():
            return text[:index] + char.upper() + text[index + 1:]
    return text


def _join(items) -> str:
    """Junta os itens numa enumeração em inglês: "a", "a and b", "a, b and c"."""
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]

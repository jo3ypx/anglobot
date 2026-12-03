"""
api/services/lesson/script/derived.py

O conteúdo ensinado num step com guião (\"engine\": 2), formatado como nos
cartões, para o modal do step no roadmap (selectors/lesson/step_content.py:
step_content_sections).

Funções puras sobre o guião resolvido (LessonStepContent.content).
"""
from __future__ import annotations

import re

from ...practice.bank_grading import LETTER_TYPES


# Título da secção dos Can do objectives, em inglês como o resto do material do
# livro (os títulos dos cartões também o são).
CAN_DO_TITLE = "By the end of this unit, you can:"

# Marca de trabalho numa secção: o ficheiro de áudio que o cartão declarou e
# não ficou com ele por já ter sido ouvido. Sai antes de a lista ser devolvida
# (_attach_lone_audio) e nunca chega à resposta HTTP.
_SAME_AUDIO = "_same_audio"


def step_content_sections(script: dict) -> list[dict]:
    """
    O **material de estudo** do step, para o aluno rever no roadmap: os *Can do
    objectives* da unidade quando o guião os traz (só a Introduction), os cartões
    (com o áudio do livro, quando há) e os textos de apoio dos exercícios, da
    escrita e da gravação de leitura — o texto do
    reading, as transcrições do listening, as conversas —, pela ordem do step e
    sem repetidos. Nunca inclui exercícios nem respostas.

    **As imagens de contexto ficam de fora**: os blocos `picture`, as
    fotografias por pergunta (`IMAGE:`) e as imagens de apoio de um exercício
    (o mapa-mundo, os balões, as turmas) só têm sentido ao lado da tabela e das
    perguntas a que pertencem, e aqui chegariam soltas. **Uma imagem dentro de
    um cartão fica**: foi escrita como material de estudo.

    Uma secção que vem de uma ficha leva `ref` ({"skill", "section"}), para o
    browser mostrar o *Guardar* (FLUXO 7.6); as outras não levam.

    Returns:
        [{"title", "blocks": [bloco de ficha], "audio": caminho | None, "ref"?}]
    """
    sections: list[dict] = []
    # O que se espera do aluno na unidade, em lista. É o único material de
    # consulta de uma Introduction: a fotografia dela é contexto do exercício
    # e não entra.
    can_do = [text for text in script.get("can_do") or [] if str(text).strip()]
    if can_do:
        sections.append({
            "title": CAN_DO_TITLE,
            "blocks": [{"type": "examples", "items": list(can_do)}],
            "audio": None,
        })
    # Cada peça (texto, conversa, chat, imagem) aparece uma vez: os textos de
    # apoio dos exercícios repetem muitas vezes um cartão já mostrado.
    seen_pieces: set[str] = set()
    seen_audio: set[str] = set()

    def add(title: str, pieces: list[dict], audio: str | None = None, ref: dict | None = None) -> None:
        """
        Acrescenta uma secção com as peças que ainda não apareceram.

        Peças e áudios repetidos são descartados; uma secção que fique sem nada
        de novo não é acrescentada.
        """
        fresh = [piece for piece in pieces if repr(piece) not in seen_pieces]
        declared = audio
        audio = audio if audio and audio not in seen_audio else None
        if not fresh and not audio:
            return
        seen_pieces.update(repr(piece) for piece in fresh)
        if audio:
            seen_audio.add(audio)
        section = {"title": title if fresh or audio else "", "blocks": fresh, "audio": audio}
        if declared and not audio:
            # O cartão escreve o mesmo áudio que já se ouviu antes dele, e por
            # isso não o leva: fica a marca para o _attach_lone_audio devolver
            # o áudio a esta secção, que é a que o livro lhe deu.
            section[_SAME_AUDIO] = declared
        if ref and fresh:
            section["ref"] = ref
        sections.append(section)

    # Áudios que um cartão do guião traz: o cartão é a transcrição, e é a ele
    # que o leitor pertence. Sem esta lista, o leitor fica no primeiro
    # exercício a usar o ficheiro e a transcrição sobra sem nada para ouvir.
    card_audio = {
        block["audioFile"]
        for block in script.get("blocks") or []
        if block.get("type") == "card" and block.get("audioFile")
    }

    for block in script.get("blocks") or []:
        kind = block.get("type")
        if kind == "card":
            card = block.get("card") or {}
            ref = {"skill": card["sheet"], "section": card.get("section_id", "")} if card.get("sheet") else None
            add(card.get("title", ""), list(card.get("blocks") or []), block.get("audioFile"), ref)
        elif (
            kind == "exercise"
            and block.get("audioFile")
            and block["audioFile"] not in seen_audio
            and block["audioFile"] not in card_audio
        ):
            # Um exercício de listening sem cartão com a transcrição (o Speaking):
            # o áudio com o texto completo, já com as respostas.
            add(str((block.get("content") or {}).get("topic") or ""), _completed_pieces(block), block["audioFile"])
            pieces = list(block.get("reference") or [])
            if pieces:
                add("", pieces)
        elif kind in ("exercise", "writing", "recording"):
            # O texto de apoio fica (é o do reading, a transcrição, o modelo do
            # writing), mas a **imagem** de apoio sai: a fotografia dos balões,
            # o mapa-mundo e a das turmas só têm sentido ao lado da tabela e
            # das perguntas, e aqui chegariam sozinhas.
            pieces = [piece for piece in block.get("reference") or [] if piece.get("type") != "image"]
            chat = next((piece for piece in pieces if piece.get("type") == "chat"), None)
            add((chat or {}).get("title", ""), pieces)
    return _attach_lone_audio(sections)


def _completed_pieces(block: dict) -> list[dict]:
    """
    O texto de um exercício com as respostas no sítio das lacunas: as falas
    (diálogo) ou as frases, pela ordem. Nos tipos de escolha, a resposta é o
    texto da opção.
    """
    content = block.get("content") or {}
    exercise_type = block.get("exercise_type", "")
    by_number = {q["number"]: q for q in content.get("questions") or []}
    example = content.get("example") or {}

    def answer(number: int) -> str:
        """
        Resposta da pergunta com este número; o número 0 é o exemplo já
        resolvido. Nos exercícios de escolha por letra devolve o texto da opção
        e não a letra.
        """
        if number == 0:
            return str(example.get("answer") or "")
        question = by_number.get(number) or {}
        value = str(question.get("answer", ""))
        options = question.get("options") or content.get("options") or {}
        return str(options[value]) if exercise_type in LETTER_TYPES and value in options else value

    def fill(text: str) -> str:
        """Substitui cada marca [[N]] do texto pela resposta da pergunta N."""
        return re.sub(r"\[\[(\d+)\]\]", lambda m: answer(int(m.group(1))), text)

    def as_piece(lines: list[dict]) -> dict:
        """
        Converte as linhas numa peça: um diálogo se alguma linha tiver falante,
        senão um bloco de texto. As lacunas ficam preenchidas.
        """
        if any(line.get("speaker") for line in lines):
            return {"type": "dialogue", "lines": [{"speaker": line.get("speaker") or "", "text": fill(line["text"])}
                                                  for line in lines]}
        return {"type": "text", "text": "\n".join(fill(line["text"]) for line in lines)}

    if content.get("lines"):
        return [as_piece(content["lines"])]
    pieces: list[dict] = []
    sentences: list[str] = []
    for question in content.get("questions") or []:
        if question.get("dialogue"):
            if sentences:
                pieces.append({"type": "text", "text": "\n".join(sentences)})
                sentences = []
            pieces.append(as_piece(question["dialogue"]))
        elif question.get("stem"):
            sentences.append(fill(question["stem"]))
    if sentences:
        pieces.append({"type": "text", "text": "\n".join(sentences)})
    return pieces


def _attach_lone_audio(sections: list[dict]) -> list[dict]:
    """
    Uma secção que ficou só com áudio — um cartão cujas peças já tinham todas
    aparecido antes — dá o áudio ao cartão que declara esse mesmo ficheiro, que
    é a transcrição que o livro lhe deu. Sem cartão nenhum a declará-lo, dá-o à
    conversa que se ouve (uma secção com um chat ou um diálogo, e sem áudio): a
    seguinte, ou a anterior; sem nenhuma, fica sozinha.
    """
    result = [dict(section) for section in sections]

    def spoken(section: dict) -> bool:
        """True numa secção com conversa ou chat e sem áudio próprio."""
        return not section["audio"] and any(piece.get("type") in ("chat", "dialogue") for piece in section["blocks"])

    index = 0
    while index < len(result):
        section = result[index]
        if section["blocks"] or not section["audio"]:
            index += 1
            continue
        target = next((other for other in result
                       if other is not section and not other["audio"]
                       and other.get(_SAME_AUDIO) == section["audio"]), None)
        if target is None:
            target = next((other for other in result[index + 1:] if spoken(other)), None)
        if target is None:
            target = next((other for other in reversed(result[:index]) if spoken(other)), None)
        if target is None:
            index += 1
            continue
        target["audio"] = section["audio"]
        result.pop(index)
    for section in result:
        section.pop(_SAME_AUDIO, None)
    return result


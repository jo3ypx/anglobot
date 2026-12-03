"""
api/services/lesson/script/engine.py

Máquina de estados de um step de lição com guião (script_format.py): o código
conduz, o modelo só fala. Funções puras sobre (guião, estado): não tocam na
base de dados nem chamam o modelo directamente — as falas do modelo (reacções,
respostas, a fala do bot na parte oral e o feedback do texto) chegam por um
`speaker` (speech.py), que em testes é substituído.

O estado (LessonStepSession.state):
    {
      "position": índice do bloco actual (len(blocks) quando acabou),
      "waiting": "card" | "recording" | "exercise" | "open" | "spoken" | "writing" | None,
      "rev": int                      conta as gravações do estado (concorrência),
      "events": [evento, ...]         o que a conversa mostra, por ordem,
      "next_event_id": int,
      "facts": {"country": "Portugal", ...}     o que o aluno disse de si,
      "attempts": {block_id: int}     tentativas num momento aberto / correcções,
      "scores": {block_id: {"correct", "total"}}   1.ª correcção de cada exercício,
      "misses": {block_id: [item a rever, ...]}  o que falhou à 1.ª (a frase com
                                      a resposta certa, ou "item: resposta"),
      "final": {block_id: true}       exercício com correcção final, parte oral
                                      com resumo, texto com feedback,
      "moderation": {"warnings": int, "meaning_asked": bool}  avisos de
                                      linguagem ofensiva neste step (sem bloqueio),
      "done": bool
    }

Eventos (o que o browser desenha):
    {"id", "kind": "bot", "text"}
    {"id", "kind": "user", "text"}
    {"id", "kind": "card", "block_id", "card", "audio"}
    {"id", "kind": "picture", "image", "alt"}
    {"id", "kind": "recording", "block_id", "reference"}
        gravação de leitura: o browser desenha os botões do microfone e o
        texto a ler; nada do áudio passa por aqui (vai por /api/recordings/).
    {"id", "kind": "exercise", "block_id", "exercise_type", "content", "result",
     "audio", "plays", "reference", "answers", "grade"}
        content já sem as respostas (content_for_learner); result = {"correct",
        "total"} da 1.ª correcção quando ficar final; answers e grade = as
        respostas do aluno e a correcção final, para o exercício feito ficar
        visível (só de leitura) na conversa.
    {"id", "kind": "spoken", "block_id", "exercise_type", "content", "summary"}
    {"id", "kind": "writing", "block_id", "exercise_type", "content", "reference",
     "text", "feedback"}
    {"id", "kind": "open", "block_id", "answered", "suggestions": [...]}
        suggestions: respostas curtas escritas no guião, mostradas em botões por
        baixo da caixa; lista vazia quando o guião não as traz;
    {"id", "kind": "moderation", "moderation": {"kind", "count", "limit"}}
        aviso de linguagem ofensiva (o browser escreve-o na língua da interface);
    {"id", "kind": "hint", "language", "english"}
        o aluno escreveu em português ou espanhol: como dizer em inglês;
    {"id", "kind": "summary", "text", "report"}
        report = summary_report (contagem à 1.ª, áreas por cartão e objectivo).
    Os eventos de uma pergunta livre (message: a pergunta, a resposta, o aviso e
    a pista) trazem "aside": true — ficam na conversa ao lado da tarefa, não no
    percurso da lição.

Acções: start, continue_block, grade, answer_open, message, spoken_turn,
spoken_finish, writing_feedback. Uma acção fora do
momento (outro bloco, bloco que não espera por isso, step acabado) levanta
ScriptStateError — o browser está desactualizado e recarrega o estado.
"""
from __future__ import annotations

import copy

from ....selectors.practice.practice_bank import content_for_learner
from ...practice.bank_grading import LETTER_TYPES, grade_exercise
from ...moderation.language import detect_language
from ...ai.engines.open_answer_judgement import judge_open_answer
from ...ai.reply_guards import exercise_sources, strip_copied_sentences
from .above_level import find_above_level
from .open_checks import check_open, is_not_an_answer
from .speech import ANSWER_FALLBACK, split_reply, without_gap_markers

# O que cada tipo de bloco espera do aluno antes de o guião avançar.
WAITS_FOR = {
    "card": "card", "recording": "recording",
    "exercise": "exercise", "open": "open", "spoken": "spoken", "writing": "writing",
}

# Blocos que o aluno faz (contam na barra de progresso).
INTERACTIVE = tuple(WAITS_FOR)

# Momentos que só passam com "Continuar" depois de terminados.
FINISHABLE = ("exercise", "spoken", "writing")

# Frases a rever guardadas no estado, no máximo. Não vão para o resumo: servem
# a analítica de conteúdo (selectors/analytics.py:lesson_activity_get).
MAX_MISSES_SHOWN = 4


class ScriptStateError(ValueError):
    """Acção que não corresponde ao momento do step."""


def new_state() -> dict:
    """Estado de um step ainda não começado."""
    return {
        "position": 0,
        "waiting": None,
        "events": [],
        "next_event_id": 1,
        "facts": {},
        "attempts": {},
        "scores": {},
        "misses": {},
        "final": {},
        "moderation": {"warnings": 0, "meaning_asked": False},
        "rev": 0,
        "done": False,
        # O resumo do fim, escrito quando o bloco de resumo é emitido. Fica
        # guardado para a conclusão do step (completion.py) e o histórico do
        # perfil mostrarem o mesmo texto que o aluno viu, sem o recalcular.
        "report": None,
    }


def _emit(state: dict, event: dict, new_events: list[dict]) -> dict:
    """
    Acrescenta um evento à conversa: numera-o, guarda-o no estado e junta-o à
    lista de eventos novos deste turno, que é o que vai na resposta.
    """
    event = {"id": state["next_event_id"], **event}
    state["next_event_id"] += 1
    state["events"].append(event)
    new_events.append(event)
    return event


def _current_block(script: dict, state: dict) -> dict | None:
    """Bloco do guião em que o aluno está, ou None se o guião já acabou."""
    blocks = script["blocks"]
    return blocks[state["position"]] if state["position"] < len(blocks) else None


# Fracção de itens certos à primeira a partir da qual uma secção entra em "o
# que correu bem"; até AREA_WEAK, entra em "a trabalhar". Entre as duas, a
# secção não aparece: um resultado a meio não é nem um domínio nem um problema.
AREA_STRONG = 0.8
AREA_WEAK = 0.5
# Itens corrigidos que uma secção precisa de ter para ser nomeada. Com um só,
# o acerto ou o erro podem ser acaso.
MIN_AREA_ITEMS = 2
# Secções nomeadas de cada lado, no máximo, para o modal não virar inventário.
MAX_AREAS = 2


def _section_of_each_exercise(script: dict) -> dict[str, str]:
    """
    A secção da ficha que cada exercício pratica, por id de bloco.

    Dois sinais, e o primeiro ganha:

      1. o ficheiro do exercício tem o nome da secção (`noun_forms.txt` para a
         secção `noun_forms`);
      2. há um cartão de ficha acima, sem nenhum outro cartão pelo meio. É
         assim na Gramática, no Vocabulário, na Fala e na Escrita, onde a
         ficha ensina e os exercícios que se lhe seguem praticam.

    Um cartão escrito no guião (sem `sheet`: a transcrição do áudio, as
    conversas do livro) é contexto e não matéria: não dá nome a nada e corta a
    atribuição de quem vier a seguir.

    Um cartão de ficha que resume um exercício já feito — a secção tem o nome
    de um ficheiro que apareceu acima dele — não reclama os exercícios
    seguintes: é um fecho, não uma introdução. Sem esta regra, o exercício das
    décadas do C1 cai debaixo de "Noun forms".
    """
    titles: dict[str, str] = {}
    for block in script["blocks"]:
        card = block.get("card") or {}
        if block.get("type") == "card" and card.get("sheet") and card.get("section_id"):
            titles[card["section_id"]] = card.get("title") or ""

    sections: dict[str, str] = {}
    seen_files: set[str] = set()
    current: str | None = None
    for block in script["blocks"]:
        if block.get("type") == "card":
            card = block.get("card") or {}
            section_id = card.get("section_id") if card.get("sheet") else None
            # Um cartão de contexto, ou um que feche uma secção já praticada,
            # deixa o que vier a seguir sem secção.
            current = section_id if section_id and section_id not in seen_files else None
            continue
        file_name = str(block.get("file") or "")
        stem = file_name[: -len(".txt")] if file_name.endswith(".txt") else file_name
        if stem:
            seen_files.add(stem)
        block_id = block.get("id")
        if not block_id:
            continue
        if stem in titles:
            sections[block_id] = titles[stem]
        elif current:
            sections[block_id] = titles[current]
    return sections


def _areas_by_card(script: dict, state: dict) -> dict[str, list[str]]:
    """
    As secções que o step ensinou, repartidas entre o que correu bem e o que
    fica a trabalhar, a partir dos acertos à primeira de cada exercício.

    Os nomes são os títulos das secções da ficha, tal como o aluno os leu no
    cartão. Vêm de `block["card"]["title"]`, que o script_format resolve da
    ficha da variante do aluno — por isso sai "Capital letters and full stops"
    numa edição e "Capital letters and periods" na outra, sem nada aqui saber
    de variantes.

    A repartição é aritmética, e não um juízo do modelo: os nomes só podem sair
    dos cartões deste step, e o mesmo step dá sempre o mesmo resultado. A lista
    fechada do config/cefr_topics.py não serve aqui porque acumula de A1 até ao
    nível — a C1 e C2 são 128 e 145 nomes, com os de A1 lá dentro, nenhum deles
    preso ao que o step ensinou.

    Um step sem secções atribuíveis fica com as duas listas vazias, e o modal
    mostra só a contagem e o objectivo.
    """
    scores = state.get("scores") or {}
    sections = _section_of_each_exercise(script)
    order: list[str] = []
    totals: dict[str, list[int]] = {}
    for block in script["blocks"]:
        title = sections.get(block.get("id"))
        score = scores.get(block.get("id"))
        if not title or not score:
            continue
        if title not in totals:
            totals[title] = [0, 0]
            order.append(title)
        totals[title][0] += score["correct"]
        totals[title][1] += score["total"]

    strong: list[str] = []
    to_work_on: list[str] = []
    # Pela ordem do guião, que é a ordem por que o aluno as viu.
    for title in order:
        correct, total = totals[title]
        if total < MIN_AREA_ITEMS:
            continue
        ratio = correct / total
        if ratio >= AREA_STRONG:
            strong.append(title)
        elif ratio <= AREA_WEAK:
            to_work_on.append(title)
    return {"strong": strong[:MAX_AREAS], "to_work_on": to_work_on[:MAX_AREAS]}


def summary_report(script: dict, state: dict) -> dict:
    """
    O resumo do fim: quantos itens ficaram certos à 1.ª, as secções que
    correram bem e as que ficam a trabalhar, e o objectivo do step.

    As secções vêm de `_areas_by_card`, pelos nomes dos cartões do guião. Sem
    cartões antes dos exercícios, ou sem nenhuma secção acima nem abaixo dos
    limiares, `feedback` vem None e o modal fica com a contagem e o objectivo.

    SECURITY: o relatório leva contagens e nomes de cartões, e nada do que o
    aluno escreveu. O estado também já não guarda os enunciados e as respostas
    por item — guardava-os em `state["items"]`, que nada lia (ver o comentário
    do `_grade_exercise_block`).
    """
    correct = sum(score["correct"] for score in state["scores"].values())
    total = sum(score["total"] for score in state["scores"].values())
    areas = _areas_by_card(script, state)
    feedback = areas if (areas["strong"] or areas["to_work_on"]) else None
    return {
        "first_try": {"correct": correct, "total": total} if total else None,
        "feedback": feedback,
        "objective": script["objective"],
        # A mesma frase nas línguas da interface, quando o guião a traz: o
        # resumo mostra-a na língua do aluno em vez de misturar as duas.
        "objective_i18n": script.get("objective_i18n") or {},
    }


def _advance(script: dict, state: dict, new_events: list[dict]) -> None:
    """
    Emite os blocos a partir de `position` até um que espere pelo aluno (ou o
    fim). O bloco de resumo é montado aqui pelo `summary_report`, a partir do
    guião e do estado, e sem o `speaker`: as áreas saem dos cartões do próprio
    step e não de uma chamada ao modelo.
    """
    blocks = script["blocks"]
    while state["position"] < len(blocks):
        block = blocks[state["position"]]
        kind = block["type"]
        _emit(state, {"kind": "bot", "text": block["text"]}, new_events)
        if kind == "say":
            state["position"] += 1
            continue
        if kind == "summary":
            report = summary_report(script, state)
            state["report"] = report
            _emit(state, {"kind": "summary", "text": block["text"], "report": report}, new_events)
            state["position"] = len(blocks)
            state["waiting"] = None
            state["done"] = True
            return
        if kind == "picture":
            _emit(state, {"kind": "picture", "image": block["image"], "alt": block["alt"]}, new_events)
            state["position"] += 1
            continue
        if kind == "card":
            _emit(state, {
                "kind": "card", "block_id": block["id"], "card": block["card"],
                "audio": block.get("audioFile"),
            }, new_events)
        elif kind == "recording":
            # A gravação em si nunca passa pelo motor: o browser fala com
            # /api/recordings/ e o step só precisa de saber que chegou aqui.
            _emit(state, {"kind": "recording", "block_id": block["id"],
                          "reference": block.get("reference")}, new_events)
        elif kind == "exercise":
            _emit(state, {
                "kind": "exercise", "block_id": block["id"], "exercise_type": block["exercise_type"],
                "content": content_for_learner(block["content"]), "result": None,
                "audio": block.get("audioFile"), "plays": block.get("plays", 0),
                "reference": block.get("reference"), "answers": None, "grade": None,
            }, new_events)
        elif kind == "spoken":
            _emit(state, {
                "kind": "spoken", "block_id": block["id"], "exercise_type": block["exercise_type"],
                "content": content_for_learner(block["content"]), "summary": None,
            }, new_events)
        elif kind == "writing":
            _emit(state, {
                "kind": "writing", "block_id": block["id"], "exercise_type": block["exercise_type"],
                "content": content_for_learner(block["content"]), "reference": block.get("reference"),
                "text": None, "feedback": None,
            }, new_events)
        elif kind == "open":
            # As sugestões vão no evento, não são pedidas a lado nenhum: são
            # texto do guião e têm de ser as mesmas em todas as sessões.
            _emit(state, {
                "kind": "open", "block_id": block["id"], "answered": False,
                "suggestions": list((block.get("check") or {}).get("suggestions") or []),
            }, new_events)
        state["waiting"] = WAITS_FOR[kind]
        return
    state["done"] = True
    state["waiting"] = None


def _require(script: dict, state: dict, block_id: str, waiting: str) -> dict:
    """
    Devolve o bloco actual depois de confirmar que a acção pedida é a esperada.

    Raises:
        ScriptStateError: se o guião já acabou, se o bloco pedido não é o
        actual, ou se o bloco não está à espera desta acção. É o que impede um
        pedido repetido ou fora de ordem de mexer no estado.
    """
    block = _current_block(script, state)
    if state["done"] or block is None or block["id"] != block_id or state["waiting"] != waiting:
        raise ScriptStateError(f"block {block_id!r} is not waiting for {waiting}")
    return block


def correct_sentence(exercise_type: str, content: dict, question: dict) -> str:
    """
    A frase da pergunta com a resposta certa no sítio da lacuna ("I'm from the
    UK."; nos tipos com o texto à parte, a linha do texto com a lacuna:
    "Letter g: Italy"), para o resumo dizer o que rever; uma pergunta sem lacuna dá o item e
    a resposta ("Brazil: No"); sem frase, só a resposta. Nos tipos de escolha,
    a resposta é o texto da opção, não a letra.
    """
    answer = str(question.get("answer", ""))
    options = question.get("options") or (content.get("options") if exercise_type == "matching" else None) or {}
    if exercise_type in LETTER_TYPES and answer in options:
        answer = str(options[answer])
    stem = question.get("stem")
    marker = f"[[{question.get('number')}]]"
    if not stem:
        # Tipos com o texto à parte (gap_verb_form, …): a linha que tem a lacuna.
        stem = next((line.get("text") for line in content.get("lines") or []
                     if isinstance(line, dict) and marker in str(line.get("text", ""))), None)
    if isinstance(stem, str) and marker in stem:
        return " ".join(stem.replace(marker, answer).split())
    if isinstance(stem, str) and stem.strip():
        # Sem lacuna (Sim/Não, ligar): o item e a resposta — "Brazil: No".
        return f"{' '.join(stem.split()).rstrip(':')}: {answer}"
    return answer


def start(script: dict, state: dict, speaker=None) -> list[dict]:
    """Começa o step (só da primeira vez). Devolve os eventos novos ([] ao retomar)."""
    new_events: list[dict] = []
    if not state["events"]:
        _advance(script, state, new_events)
    return new_events


def continue_block(script: dict, state: dict, block_id: str, speaker=None) -> list[dict]:
    """
    Passa ao bloco seguinte depois de um cartão lido ou de um exercício com a
    correcção final.
    """
    block = _current_block(script, state)
    if block is None or block["id"] != block_id or state["done"]:
        raise ScriptStateError(f"block {block_id!r} is not the current block")
    if state["waiting"] in FINISHABLE and not state["final"].get(block_id):
        raise ScriptStateError(f"{state['waiting']} {block_id!r} is not finished")
    if state["waiting"] not in ("card", "recording", *FINISHABLE):
        raise ScriptStateError(f"block {block_id!r} cannot be skipped")
    state["position"] += 1
    state["waiting"] = None
    new_events: list[dict] = []
    _advance(script, state, new_events)
    return new_events


def grade(script: dict, state: dict, block_id: str, answers: dict[str, str], attempt: str) -> tuple[dict, list[dict]]:
    """
    Corrige o exercício do bloco actual com bank_grading (a mesma correcção do
    Practice, em duas fases). A 1.ª correcção fica nos `scores` e o que falhou
    em `misses`; quando fica final, o evento do exercício ganha `result`.

    Returns:
        (resultado da correcção, [evento do exercício actualizado] quando fica
        final — o browser recebe a pontuação da 1.ª correcção do servidor, mesmo
        depois de um refresh a meio da nova tentativa).
    """
    block = _require(script, state, block_id, "exercise")
    if state["final"].get(block_id):
        raise ScriptStateError(f"exercise {block_id!r} is already finished")
    # Uma 1.ª correcção repetida (o browser recarregou a meio da nova
    # tentativa) conta como nova tentativa: a pontuação guardada fica a da 1.ª.
    is_retry = attempt == "retry" or block_id in state["scores"]
    if attempt == "retry" and block_id not in state["scores"]:
        raise ScriptStateError(f"exercise {block_id!r} has no first attempt yet")
    result = grade_exercise(block["exercise_type"], block["content"], answers, reveal=is_retry)
    state["attempts"][block_id] = state["attempts"].get(block_id, 0) + 1
    if not is_retry:
        state["scores"][block_id] = {"correct": result["correct_count"], "total": result["total"]}
        by_number = {q["number"]: q for q in block["content"].get("questions") or []}
        state["misses"][block_id] = [
            correct_sentence(block["exercise_type"], block["content"], by_number[r["number"]])
            for r in result["results"]
            if not r["correct"] and r["number"] in by_number
        ]
        # Aqui era também gravado um `state["items"][block_id]` com o
        # enunciado, a resposta certa e a resposta do aluno de cada item
        # (bank_grading.py:item_context). Nada o lia: o relatório do fim sai
        # das contagens e dos nomes dos cartões (summary_report), a exportação
        # de dados pessoais lê `state["events"]`, e o juízo por área com
        # modelo é do Practice, que calcula os itens no momento e não os grava
        # (services/practice/area_feedback.py). Guardar respostas do aluno que
        # nada consome é dívida com custo de privacidade e sem uso, e deixou
        # de ser escrito. Um estado antigo que ainda os traga é descartado ao
        # ser lido (script/service.py).
    updated = []
    if result["final"]:
        state["final"][block_id] = True
        event = _block_event(state, "exercise", block_id)
        if event is not None:
            event["result"] = dict(state["scores"][block_id])
            event["answers"] = {str(key): str(value) for key, value in (answers or {}).items()}
            event["grade"] = copy.deepcopy(result)
            updated.append(copy.deepcopy(event))
    return result, updated


def _block_event(state: dict, kind: str, block_id: str) -> dict | None:
    """O evento (o último) de um bloco."""
    return next(
        (event for event in reversed(state["events"]) if event["kind"] == kind and event.get("block_id") == block_id),
        None,
    )


def spoken_turn(script: dict, state: dict, block_id: str, phase: int, transcript: str, history: list[dict],
                speaker) -> dict:
    """
    Fala do bot numa fase da parte oral (spoken_roleplay do Practice). Não muda
    o estado: as fases vivem no browser até ao resumo (spoken_finish).
    """
    block = _require(script, state, block_id, "spoken")
    if state["final"].get(block_id):
        raise ScriptStateError(f"spoken {block_id!r} is already finished")
    try:
        return speaker.spoken_turn(content=block["content"], phase=phase, transcript=transcript, history=history)
    except ValueError as exc:  # fase que não existe neste exercício
        raise ScriptStateError(str(exc)) from exc


def spoken_finish(script: dict, state: dict, block_id: str, transcripts: dict, speaker) -> tuple[dict, list[dict]]:
    """
    Fecha a parte oral: o resumo é contado pelo código (as expressões ditas);
    fica no evento e nos factos para o resumo do step.
    """
    block = _require(script, state, block_id, "spoken")
    by_phase = {int(number): str(text or "") for number, text in (transcripts or {}).items() if str(number).isdigit()}
    summary = speaker.spoken_summary(content=block["content"], transcripts=by_phase)
    summary = {**summary, "by_phase": {str(k): v for k, v in (summary.get("by_phase") or {}).items()}}
    state["final"][block_id] = True
    state["facts"]["spoken_said"] = list(summary.get("said") or [])
    state["facts"]["spoken_total"] = len(block["content"].get("targets") or [])
    event = _block_event(state, "spoken", block_id)
    updated = []
    if event is not None:
        event["summary"] = summary
        updated.append(copy.deepcopy(event))
    return summary, updated


def writing_feedback(script: dict, state: dict, block_id: str, text: str, stage: str, speaker) -> tuple[dict, list[dict]]:
    """
    Feedback do texto do aluno (guided_writing do Practice: critérios e
    citações verificadas no servidor). O 1.º feedback já deixa continuar; a
    reescrita é opcional e só substitui o texto e o feedback guardados.
    """
    block = _require(script, state, block_id, "writing")
    if stage not in ("first", "rewrite"):
        raise ScriptStateError(f"unknown writing stage {stage!r}")
    if stage == "rewrite" and not state["final"].get(block_id):
        raise ScriptStateError(f"writing {block_id!r} has no first feedback yet")
    feedback = speaker.writing_feedback(content=block["content"], answer=text, stage=stage)
    state["final"][block_id] = True
    state["facts"]["writing"] = text
    event = _block_event(state, "writing", block_id)
    updated = []
    if event is not None:
        event["text"] = text
        event["feedback"] = feedback
        updated.append(copy.deepcopy(event))
    return feedback, updated


def _guard(state: dict, moderation: dict | None, new_events: list[dict], aside: bool = False) -> bool:
    """
    Linguagem ofensiva, antes de tudo o resto: o texto do aluno não entra na
    conversa nem vai ao modelo, e fica o aviso.

    Quem decide é o serviço (services/lesson/script/service.py), que tem o
    utilizador: a contagem das ofensas é da conta, a mesma do free talk e da
    aula do Practice, e é lá que a terceira ofensa bloqueia as conversas. O
    motor corre sem base de dados e por isso não conta nada — só desenha o
    aviso que lhe entregam.

    Devolve True quando a mensagem não deve seguir.
    """
    if moderation is None:
        return False
    _emit(state, {"kind": "moderation", "moderation": moderation, "aside": aside}, new_events)
    return True


def _hint(state: dict, text: str, new_events: list[dict], speaker, aside: bool = False) -> bool:
    """A pista de voltar ao inglês, quando o aluno escreveu noutra língua."""
    language = detect_language(text)
    if language == "en":
        return False
    english = ""
    try:
        english = speaker.to_english(text=text, language=language) or ""
    except Exception:  # noqa: BLE001 — sem tradução, a pista aparece sem o exemplo
        english = ""
    _emit(state, {"kind": "hint", "language": language, "english": english, "aside": aside}, new_events)
    return True


def answer_open(
    script: dict, state: dict, block_id: str, text: str, speaker, moderation: dict | None = None,
) -> list[dict]:
    """
    Resposta do aluno a um momento aberto: o código confere (open_checks) e
    responde com uma fala fixa (o que ficou bem e a nota de correcção), e o step
    segue — ou pede outra tentativa. Uma pergunta que não responde ao momento
    vai para `message` (o browser envia sempre "answer" enquanto há um momento
    aberto). Uma resposta em português ou espanhol não conta como tentativa: o
    aluno vê como dizer em inglês e responde outra vez.
    """
    block = _require(script, state, block_id, "open")
    new_events: list[dict] = []
    if _guard(state, moderation, new_events):
        return new_events
    # Um cumprimento ("Hi!") não é uma resposta: vai ao bot como mensagem, ele
    # responde naturalmente e o momento continua à espera. Sem isto contaria
    # como resposta e ia parar ao resumo do fim, debaixo do rótulo da pergunta.
    #
    # Só nos momentos que aceitam tudo (`contains` e
    # `free`): nos que ainda pedem um facto, a nova tentativa do código já diz
    # o que falta ("Write the name of your country in English"), e é uma
    # resposta melhor do que a que o modelo daria.
    #
    # O `check` vai junto: um "ok" é um cumprimento em quase todos
    # os momentos, mas é um alvo do `any` no momento do B1 Unit 2 que pergunta
    # como a rapariga se sente. Onde o guião o pede, é resposta.
    if block["check"].get("kind") in ("contains", "free") and is_not_an_answer(text, block["check"]):
        return message(script, state, text, speaker)
    attempt = state["attempts"].get(block_id, 0) + 1
    # O nível vem do speaker (o mesmo que fala pelo modelo): serve para
    # reconhecer uma expressão acima do nível da lição (above_level.py).
    result = check_open(block["check"], text, state["facts"], attempt,
                        level=getattr(speaker, "level", "") or "")
    # Uma pergunta ("What is a nationality?") que não responde ao momento
    # aberto é uma pergunta ao bot: responde-lhe, sem contar como tentativa, e
    # o momento aberto continua à espera. Decide o `counts_as_answer`, não o
    # status: um `contains` devolve sempre "ok", e sem esta condição uma
    # pergunta a meio conta como a resposta do aluno.
    if not result.counts_as_answer and text.strip().endswith("?"):
        return message(script, state, text, speaker)
    _emit(state, {"kind": "user", "text": text}, new_events)
    if detect_language(text) != "en":
        _hint(state, text, new_events, speaker)
        return new_events
    state["attempts"][block_id] = attempt
    state["facts"].update({k: v for k, v in result.facts.items() if v is not None})

    reply = " ".join(part for part in (result.praise.strip(), result.reply.strip()) if part) or "Great!"
    bot_event = _emit(state, {"kind": "bot", "text": reply}, new_events)
    judgement = _judge_open(block, text, result, speaker)
    if judgement is not None:
        # O juízo vai em dados, não em texto: o browser escreve a nota na
        # língua da interface (components/chat/lesson/OpenAnswerNote.tsx). O
        # modelo local não escreve português de confiança.
        bot_event["judgement"] = judgement

    if result.status == "retry":
        return new_events
    for event in state["events"]:
        if event["kind"] == "open" and event["block_id"] == block_id:
            event["answered"] = True
    state["position"] += 1
    state["waiting"] = None
    _advance(script, state, new_events)
    return new_events


def _normalised(text: str) -> str:
    """
    O texto reduzido ao que serve para comparar com o guião: minúsculas, sem
    pontuação à volta das palavras e com os espaços encostados. O travessão
    dos exemplos (*Messages, easily — I can…*) fica a vazio e desaparece.
    """
    cleaned = (text or "").replace("\u2019", "'")
    words = [word.strip(".,!?;:\"'()[]—–-").lower() for word in cleaned.split()]
    return " ".join(word for word in words if word)


def _is_the_scripts_own_answer(text: str, check: dict) -> bool:
    """
    O aluno mandou de volta uma resposta que o próprio momento lhe deu: o
    `example` do enunciado ou uma das `suggestions` dos botões.

    Compara-se com o `check` do bloco que o aluno está a correr, e nunca com
    uma lista escrita aqui: há momentos abertos com o exemplo ou os botões
    diferentes entre as variantes (*holiday*/*vacation*, *maths*/*math*,
    *the USA*/*the U.S.*), e uma lista central diria a verdade numa variante e
    mentiria na outra.
    """
    answer = _normalised(text)
    if not answer:
        return False
    example = _normalised(check.get("example") or "")
    if example and (answer == example or example in answer):
        return True
    return any(answer == _normalised(suggestion) for suggestion in (check.get("suggestions") or []))


def _judge_open(block: dict, text: str, result, speaker) -> dict | None:
    """
    O juízo da resposta a um momento aberto, ou None quando não há nada a
    dizer.

    Só se pede numa resposta aceite: numa nova tentativa o código já diz o que
    falta, e juntar-lhe uma correcção de forma era carregar em cima de quem
    ainda não passou. Uma expressão acima do nível (above_level.py) também
    trava a correcção — corrigir a forma de quem escreveu acima do que a lição
    pede é o falso positivo que mais custa.
    """
    if result.status == "retry" or not result.counts_as_answer:
        return None
    # O guião já disse que isto responde. O `example` e as `suggestions` são
    # respostas escritas por quem fez o momento, e os botões põem-nas na caixa
    # com um toque; mandá-las ao modelo era deixá-lo contradizer a fixture, e
    # era o que acontecia — o aluno tocava no botão *for a competition* e lia
    # "isso ainda não responde à pergunta", ou copiava o exemplo do enunciado
    # e ouvia que lhe faltava dizer o porquê que o exemplo dava. Também poupa
    # as duas chamadas ao modelo.
    if _is_the_scripts_own_answer(text, block.get("check") or {}):
        return None
    # Sem nível não corre o above_level, e é ele que trava a correcção de quem
    # escreveu acima do que a lição pede. Sem o travão, não se julga.
    level = getattr(speaker, "level", "") or ""
    if not level or find_above_level(text, level):
        return None
    judgement = judge_open_answer(
        question=block.get("text") or "",
        answer=text,
        # O momento pede a razão quando o `check` aponta ao conteúdo da
        # resposta e não à estrutura ("...and why?").
        wants_reason=(block.get("check") or {}).get("target") == "content",
    )
    return judgement if any(judgement.values()) else None


def block_context(script: dict, state: dict) -> str:
    """
    O que o aluno tem à frente agora, em texto, para o modelo responder a uma
    pergunta dele: a fala do bloco e o conteúdo do cartão, ou o enunciado e as
    frases do exercício **sem respostas**.
    """
    block = _current_block(script, state)
    if block is None:
        return ""
    parts = [block["text"]]
    if block["type"] == "card":
        parts.append(f"Card: {block['card']['title']}")
        for piece in block["card"]["blocks"]:
            parts.append(_sheet_block_text(piece))
    elif block["type"] == "recording":
        # O texto que o aluno está a ler em voz alta: sem ele, o modelo não
        # sabe responder a uma pergunta sobre uma palavra do texto.
        for piece in block.get("reference") or []:
            parts.append(_sheet_block_text(piece))
    elif block["type"] in ("exercise", "spoken", "writing"):
        visible = content_for_learner(block["content"])
        for key in ("situation", "task"):
            if visible.get(key):
                parts.append(str(visible[key]))
        # O que o aluno tem de fazer, em palavras: sem isto, o modelo respondia
        # a "o que é para fazer?" com uma conversa inventada, em vez de
        # explicar a tarefa que está no ecrã.
        parts.append(f"The learner has to {_exercise_in_words(block)}.")
        parts.append(f"Exercise: {visible.get('instructions', '')}")
        for question in visible.get("questions") or []:
            # As lacunas vão como "___": com "[[2]]" à vista, o modelo copiava
            # o marcador para a resposta ("which is ((2))").
            parts.append(without_gap_markers(str(question.get("stem") or "")))
    return "\n".join(part for part in parts if part)


def _exercise_in_words(block: dict) -> str:
    """O que o aluno tem de fazer neste bloco, em linguagem corrente."""
    from ...practice.lesson_turn import TYPE_IN_WORDS

    if block["type"] == "spoken":
        return "have a conversation out loud with the bot, phase by phase"
    if block["type"] == "writing":
        return "write a short text following the task on screen"
    return TYPE_IN_WORDS.get(block.get("exercise_type", ""), "answer the questions on screen")


def _cell_text(cell) -> str:
    """Texto de uma célula de ficha, que tanto pode ser uma string como um dicionário com "text"."""
    return cell if isinstance(cell, str) else str(cell.get("text", ""))


def _sheet_block_text(piece: dict) -> str:
    """Texto de uma peça de ficha, para a fala do bot: o formato depende do tipo da peça."""
    kind = piece.get("type")
    if kind in ("text", "tip"):
        return piece["text"]
    if kind in ("words", "examples"):
        return ", ".join(_cell_text(item) for item in piece["items"])
    if kind == "not":
        return "; ".join(f"{i['right']} (not: {i['wrong']})" for i in piece["items"])
    if kind == "dialogue":
        return "\n".join(f"{line['speaker']}: {line['text']}" for line in piece["lines"])
    if kind == "chat":
        return "\n".join(f"{m['name']}: {m['text']}" for m in piece["messages"])
    if kind == "posts":
        lines = [piece["title"]] if piece.get("title") else []
        return "\n".join(lines + [f"{p['name']}: {p['text']}" for p in piece["posts"]])
    if kind == "table":
        rows = piece.get("rows") or [row for group in piece.get("groups", []) for row in group["rows"]]
        return "; ".join(" — ".join(_cell_text(cell) for cell in row) for row in rows)
    return ""


# Depois de responder a uma pergunta livre, o bot aponta sempre para o que o
# aluno tem de fazer a seguir (fala fixa do código, pelo momento do step).
BACK_TO_TASK = {
    "card": "When you're ready, press **Continue**.",
    "recording": "Read the text out loud and record yourself, then press **Continue**.",
    "exercise": "Now go back to the exercise.",
    "open": "Now answer my question.",
    "spoken": "Now go back to the conversation.",
    "writing": "Now go back to your message.",
}


def message(
    script: dict, state: dict, text: str, speaker, moderation: dict | None = None,
) -> list[dict]:
    """
    Pergunta livre do aluno: o modelo responde com o contexto do step (sem as
    respostas), sem perguntas nem exercícios novos, e o código junta a frase que
    leva de volta à tarefa; o step não avança. Os eventos vêm marcados
    "aside": o browser mostra-os na conversa ao lado da tarefa, fora do
    percurso da lição.
    """
    if state["done"]:
        raise ScriptStateError("the step is finished")
    new_events: list[dict] = []
    if _guard(state, moderation, new_events, aside=True):
        return new_events
    _emit(state, {"kind": "user", "text": text, "aside": True}, new_events)
    reply = speaker.answer(
        question=text, context=block_context(script, state), objective=script["objective"],
        reference=step_reference(script, state),
    )
    # O exercício está no bloco dele, no ecrã: se o modelo o copiar para a
    # resposta, essas frases saem (reply_guards.py). Sem nada para dizer, fica
    # a frase fixa.
    if reply:
        reply = strip_copied_sentences(reply, _exercise_sources_now(script, state)) or ANSWER_FALLBACK
    back = BACK_TO_TASK.get(state["waiting"] or "", "")
    # Uma resposta longa vai em mensagens curtas, e a frase que leva de volta à
    # tarefa fica na última: um parágrafo só era difícil de ler na conversa ao
    # lado da tarefa.
    messages = split_reply(reply)
    if back:
        messages = (messages or []) + [back] if len(messages) > 1 else [
            " ".join(part for part in ((messages[0] if messages else ""), back) if part)
        ]
    for text_out in messages:
        _emit(state, {"kind": "bot", "text": text_out, "aside": True}, new_events)
    _hint(state, text, new_events, speaker, aside=True)
    return new_events


def _exercise_sources_now(script: dict, state: dict) -> list[str]:
    """Os textos do exercício que o aluno tem à frente, ou [] fora de um exercício."""
    block = _current_block(script, state)
    if block is None or block["type"] not in ("exercise", "spoken", "writing"):
        return []
    return exercise_sources(content_for_learner(block["content"]))


def step_reference(script: dict, state: dict) -> str:
    """
    O que o step já ensinou até agora (os cartões mostrados), em texto: a única
    fonte que o modelo pode usar para explicar — para não inventar regras.
    """
    parts = []
    for block in script["blocks"][: state["position"] + 1]:
        if block["type"] == "card":
            parts.append(f"{block['card']['title']}:")
            parts += [_sheet_block_text(piece) for piece in block["card"]["blocks"]]
    return "\n".join(part for part in parts if part)


def events_for_learner(state: dict) -> list[dict]:
    """Cópia dos eventos para o browser, sem as respostas."""
    return copy.deepcopy(state["events"])

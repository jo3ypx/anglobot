"""
api/services/lesson/script/script_format.py

Forma do guião de um step de lição conduzido pelo código ("engine": 2) e a sua
validação e resolução, feitas por load_lessons ao importar `<step>.json`.

Ficheiro de origem (fixtures/dashboard/roadmap/lesson/<NÍVEL>/<var>/unit_<N>/<step>.json):

    {
      "engine": 2,
      "objective": "I can say where people are from and their nationality.",
      "can_do": ["talk about where you're from", ...],
      "blocks": [<bloco>, ...]
    }

"can_do" é opcional e só a Introduction o traz: são os *Can do objectives* da
unidade, os mesmos que o bot diz em lista no primeiro bloco. Ficam à parte do
texto porque o modal do step no roadmap os mostra formatados — é o único
material de consulta que uma Introduction tem (a fotografia é contexto do
exercício e não entra).

Blocos, por ordem; todos têm "id" (único no step) e "type". "text" é a fala
fixa do bot que abre o bloco (obrigatória, excepto em "say", onde é o bloco
todo):
  {"type": "say", "text": "..."}
      Fala do bot, sem esperar pelo aluno.
  {"type": "card", "text": "...", "sheet": "vocabulary", "section": "countries",
   "audioFile": "01_09.mp3"}
      Cartão de ensino: uma secção da ficha da skill `sheet` da mesma unidade
      e variante (_sheets/<sheet>.json). audioFile é opcional (faixa do livro,
      na pasta do step). Espera que o aluno toque em "Continuar".
  {"type": "exercise", "text": "...", "file": "world_map.txt"}
      Exercício no formato do Practice (o mesmo parser e a mesma correcção),
      no ficheiro indicado na pasta do step. Espera pela correcção final.
  {"type": "open", "text": "Where are you from?", "check": {...}}
      Momento aberto: o aluno escreve na caixa do chat. `check` diz o que o
      código confere (open_checks.CHECK_KINDS) e responde com falas fixas.
      Duas chaves opcionais do `check`, ambas escritas no guião:
        "suggestions": ["at work", "on holiday", "never"]
            Botões por baixo da caixa; tocar põe o texto no campo. 2 a 4,
            curtos, sem markdown. Ajuda fixa, nunca vinda do modelo.
        "save_as": "meeting"
            Guarda a resposta do aluno em facts["meeting"], para os blocos
            seguintes do guião lhe pegarem. O resumo do fim não a mostra.
  {"type": "card", "text": "...", "title": "Three conversations",
   "blocks": [<bloco de ficha>, ...], "audioFile": "01_02.mp3"}
      Cartão escrito no guião (o contexto de um ponto: as conversas do livro,
      o chat do reading), com os mesmos blocos das fichas (sheets.py).
  {"type": "exercise", ..., "audioFile": "01_07.mp3", "plays": 3,
   "reference": [<bloco de ficha>, ...]}
      audioFile: leitor por cima das perguntas (plays = reproduções, 0 ou sem
      valor = sem limite); reference: texto de apoio ao lado das perguntas.
  {"type": "picture", "text": "...", "image": "balloons.png", "alt": "..."}
      Imagem na conversa, sem esperar pelo aluno.
  {"type": "spoken", "text": "...", "file": "greetings.txt"}
      Parte oral no formato spoken_roleplay do Practice (fases, microfone e
      resumo contado pelo código). Espera pelo resumo.
  {"type": "recording", "text": "...", "reference": [<bloco de ficha>, ...]}
      Gravação do aluno a ler o texto em voz alta, para ouvir depois (uma por
      unidade e variante, encriptada em repouso, nunca avaliada —
      services/user/audio_recordings.py). `reference` é o texto que ele lê,
      mostrado pelo mesmo botão dos exercícios para não aparecer inline uma
      segunda vez. Gravar é opcional: \"Continuar\" está sempre activo, porque
      um aluno sem microfone não pode ficar preso. Só um bloco destes por step.
  {"type": "writing", "text": "...", "file": "message.txt", "reference": [...]}
      Texto do aluno no formato guided_writing do Practice (caixa com
      contador, feedback por critérios); reference é o modelo ao lado.
      Espera pelo 1.º feedback.
  {"type": "summary", "text": "..."}
      Fecho do step (o último bloco, e só um): o código conta o que aconteceu
      e escreve o resumo; `text` é a última fala do bot.

Resolução (o que fica em LessonStepContent.content): cada "card" ganha
"card" = {"sheet", "section_id", "title", "blocks"} e cada "exercise",
"spoken" e "writing" ganha "exercise_type" e "content" (com as respostas; o
browser só recebe content_for_learner). Os ficheiros de media (audioFile,
image, e as imagens dos blocos escritos no guião) têm de existir na pasta do
step; load_lessons prefixa-os com o caminho da media.
"""
from __future__ import annotations

from pathlib import Path

from .countries import COUNTRIES
from .open_checks import CHECK_KINDS
from .sheets import SheetError, sheet_section, validate_blocks

# A versão do motor que um guião tem de declarar para ser aceite.
ENGINE_VERSION = 2
# Nomes ingleses dos países (countries.py), para validar check.exclude.
COUNTRY_NAMES = {country.name.lower() for country in COUNTRIES}
BLOCK_TYPES = {"say", "card", "exercise", "open", "picture", "recording", "spoken", "writing", "summary"}

# Tipo do ficheiro do Practice que cada bloco de parte oral ou de escrita lê.
FILE_TYPES = {"spoken": "spoken_roleplay", "writing": "guided_writing"}


class ScriptError(ValueError):
    """Guião que não segue o formato."""


def is_script(content) -> bool:
    """True se o conteúdo de um step é um guião do motor novo."""
    return isinstance(content, dict) and content.get("engine") == ENGINE_VERSION


def validate_and_resolve(
    raw: dict,
    *,
    step_dir: Path,
    sheets: dict[str, dict],
    read_exercise,
    gradable_types: set[str],
) -> dict:
    """
    Valida um guião e resolve os cartões e os exercícios.

    Args:
        raw:            o JSON do ficheiro.
        step_dir:       pasta do step (onde estão os .txt dos exercícios).
        sheets:         fichas da mesma unidade e variante, por skill.
        read_exercise:  função (path) -> (exercise_type, content): o leitor dos
                        ficheiros do Practice (load_practice_exercises).
        gradable_types: tipos com correcção automática (bank_grading).

    Returns:
        O guião resolvido.

    Raises:
        ScriptError: com o id do bloco em causa.
    """
    if not is_script(raw):
        raise ScriptError(f"'engine' tem de ser {ENGINE_VERSION}")
    if not str(raw.get("objective", "")).strip():
        raise ScriptError("falta 'objective'")
    _check_objective_i18n(raw.get("objective_i18n"))
    _check_can_do(raw.get("can_do"))
    blocks = raw.get("blocks")
    if not isinstance(blocks, list) or not blocks:
        raise ScriptError("falta 'blocks'")

    seen: set[str] = set()
    # Id do bloco de gravação já encontrado (só pode haver um no step).
    recording_id: str | None = None
    resolved_blocks = []
    for position, block in enumerate(blocks):
        block_id = block.get("id") if isinstance(block, dict) else None
        if not block_id or block_id in seen:
            raise ScriptError(f"bloco {position + 1}: sem 'id' ou com id repetido ({block_id!r})")
        seen.add(block_id)
        kind = block.get("type")
        if kind not in BLOCK_TYPES:
            raise ScriptError(f"{block_id}: tipo desconhecido {kind!r}")
        if not str(block.get("text", "")).strip():
            raise ScriptError(f"{block_id}: falta 'text'")
        is_last = position == len(blocks) - 1
        if (kind == "summary") != is_last:
            raise ScriptError(f"{block_id}: o bloco 'summary' é o último e só há um")

        resolved = dict(block)
        if kind == "card" and "sheet" in block:
            sheet = sheets.get(block.get("sheet", ""))
            if sheet is None:
                raise ScriptError(f"{block_id}: não há ficha {block.get('sheet')!r} nesta unidade")
            section = sheet_section(sheet, block.get("section", ""))
            if section is None:
                raise ScriptError(f"{block_id}: a ficha {block['sheet']!r} não tem a secção {block.get('section')!r}")
            resolved["card"] = {
                "sheet": block["sheet"],
                "section_id": section["id"],
                "title": section["title"],
                "blocks": section["blocks"],
            }
        elif kind == "card":
            if not str(block.get("title", "")).strip():
                raise ScriptError(f"{block_id}: um cartão sem 'sheet' tem 'title' e 'blocks'")
            _check_blocks(block.get("blocks"), block_id, step_dir)
            resolved["card"] = {"sheet": "", "section_id": block_id, "title": block["title"], "blocks": block["blocks"]}
            resolved.pop("blocks", None)
            resolved.pop("title", None)
        if kind == "card" and block.get("audioFile"):
            _check_media(block["audioFile"], block_id, step_dir)
        if kind in ("exercise", "spoken", "writing"):
            file_name = block.get("file", "")
            path = step_dir / file_name
            if not file_name or not path.is_file():
                raise ScriptError(f"{block_id}: ficheiro de exercício não encontrado: {path}")
            try:
                exercise_type, content = read_exercise(path)
            except ValueError as exc:
                raise ScriptError(f"{block_id}: {file_name}: {exc}") from exc
            if kind == "exercise" and exercise_type not in gradable_types:
                raise ScriptError(f"{block_id}: o tipo {exercise_type!r} não tem correcção automática")
            if kind != "exercise" and exercise_type != FILE_TYPES[kind]:
                raise ScriptError(f"{block_id}: um bloco {kind!r} lê um ficheiro {FILE_TYPES[kind]!r}, não {exercise_type!r}")
            resolved["exercise_type"] = exercise_type
            resolved["content"] = content
            if "reference" in block:
                _check_blocks(block["reference"], block_id, step_dir)
            # Fotografias por pergunta (IMAGE: no ficheiro do exercício).
            for question in content.get("questions") or []:
                if question.get("image"):
                    _check_media(question["image"], block_id, step_dir)
            if kind == "exercise" and block.get("audioFile"):
                _check_media(block["audioFile"], block_id, step_dir)
                plays = block.get("plays", 0)
                if not isinstance(plays, int) or plays < 0:
                    raise ScriptError(f"{block_id}: 'plays' é um inteiro >= 0")
        elif kind == "picture":
            if not str(block.get("alt", "")).strip():
                raise ScriptError(f"{block_id}: a imagem precisa de 'alt'")
            _check_media(block.get("image", ""), block_id, step_dir)
        elif kind == "recording":
            # Uma gravação de leitura por unidade e variante (o modelo
            # AudioRecording tem order=1 e unique_together): dois blocos destes
            # no mesmo step escreviam um por cima do outro sem aviso.
            if recording_id is not None:
                raise ScriptError(f"{block_id}: já há um bloco 'recording' neste step ({recording_id})")
            recording_id = block_id
            if "reference" in block:
                _check_blocks(block["reference"], block_id, step_dir)
        elif kind == "open":
            check = block.get("check")
            if not isinstance(check, dict) or check.get("kind") not in CHECK_KINDS:
                raise ScriptError(f"{block_id}: 'check.kind' tem de ser um de {sorted(CHECK_KINDS)}")
            # Um nome mal escrito em `exclude` deixaria passar esse país sem aviso.
            unknown = [name for name in check.get("exclude") or [] if name.lower() not in COUNTRY_NAMES]
            if unknown:
                raise ScriptError(f"{block_id}: 'check.exclude' tem países desconhecidos: {unknown}")
            _check_suggestions(check.get("suggestions"), block_id)
        resolved_blocks.append(resolved)

    return {**raw, "blocks": resolved_blocks}


def _check_media(file_name, block_id: str, step_dir: Path) -> None:
    """O ficheiro de media existe na pasta do step."""
    if not isinstance(file_name, str) or not file_name.strip() or not (step_dir / file_name).is_file():
        raise ScriptError(f"{block_id}: ficheiro de media não encontrado: {step_dir / str(file_name)}")


def _check_blocks(blocks, block_id: str, step_dir: Path) -> None:
    """Blocos de ficha escritos no guião, com as imagens e os clips na pasta do step."""
    try:
        validate_blocks(blocks, block_id)
    except SheetError as exc:
        raise ScriptError(str(exc)) from exc
    for piece in blocks:
        if piece.get("type") == "image":
            _check_media(piece["image"], block_id, step_dir)


# ─── OBJECTIVO TRADUZIDO ──────────────────────────────────────────────────────
# O resumo do step diz "Agora já consegues: …". O objectivo do guião está em
# inglês (é também o que vai para o modelo como "Lesson goal") e, dentro de
# uma frase na língua do aluno, misturaria as duas línguas. "objective_i18n"
# traz a mesma frase escrita à mão nas línguas da interface; sem ela, fica o
# inglês.

# As línguas em que o objectivo do step pode vir traduzido.
OBJECTIVE_I18N_LANGUAGES = ("en-GB", "en-US", "pt-PT", "pt-BR", "es")


def _check_objective_i18n(value) -> None:
    """Valida o 'objective_i18n' do guião; None ou ausente é válido."""
    if value is None:
        return
    if not isinstance(value, dict):
        raise ScriptError("'objective_i18n' tem de ser um objecto língua → frase")
    for language, text in value.items():
        if language not in OBJECTIVE_I18N_LANGUAGES:
            raise ScriptError(f"'objective_i18n': língua desconhecida ({language!r})")
        if not isinstance(text, str) or not text.strip():
            raise ScriptError(f"'objective_i18n[{language}]': falta a frase")


# ─── CAN DO OBJECTIVES DA UNIDADE ─────────────────────────────────────────────
# O que o aluno fica a saber fazer no fim da unidade, palavra por palavra do
# livro. Escritos à parte da fala do bot para o modal do roadmap os poder
# mostrar em lista — sem isto, a Introduction não tem material nenhum para
# rever. Curtos e sem markdown, porque são itens de uma lista, não frases.

# Quantos "can do" um step pode listar, e o comprimento de cada um.
MAX_CAN_DO = 8
MAX_CAN_DO_CHARS = 80


def _check_can_do(value) -> None:
    """Valida 'can_do'; None ou ausente é válido."""
    if value is None:
        return
    if not isinstance(value, list) or not 2 <= len(value) <= MAX_CAN_DO:
        raise ScriptError(f"'can_do' tem de ser uma lista de 2 a {MAX_CAN_DO}")
    seen: set[str] = set()
    for text in value:
        if not isinstance(text, str) or not text.strip():
            raise ScriptError("'can_do' tem um objectivo vazio")
        if len(text) > MAX_CAN_DO_CHARS:
            raise ScriptError(f"'can_do': objectivo com mais de {MAX_CAN_DO_CHARS} caracteres: {text!r}")
        if any(mark in text for mark in ("*", "_", "[[", "]]")):
            raise ScriptError(f"'can_do': objectivo com markdown ou marcador de lacuna: {text!r}")
        key = text.strip().lower()
        if key in seen:
            raise ScriptError(f"'can_do': objectivo repetido: {text!r}")
        seen.add(key)


# ─── SUGESTÕES DE RESPOSTA ────────────────────────────────────────────────────
# Botões por baixo da caixa de texto num momento aberto: o aluno toca e o texto
# entra no campo, para rever ou enviar. São escritas no guião de propósito — uma
# ajuda que venha do modelo muda de sessão para sessão e já deu frases erradas.
# Curtas, porque são botões, e sem markdown nem marcadores de lacuna, que
# chegariam ao campo em cru.

# Quantas sugestões de resposta um momento aberto pode oferecer, e o
# comprimento de cada uma.
MAX_SUGGESTIONS = 4
MAX_SUGGESTION_CHARS = 40


def _check_suggestions(value, block_id: str) -> None:
    """Valida 'check.suggestions'; None ou ausente é válido."""
    if value is None:
        return
    if not isinstance(value, list) or not 2 <= len(value) <= MAX_SUGGESTIONS:
        raise ScriptError(f"{block_id}: 'check.suggestions' tem de ser uma lista de 2 a {MAX_SUGGESTIONS}")
    seen: set[str] = set()
    for text in value:
        if not isinstance(text, str) or not text.strip():
            raise ScriptError(f"{block_id}: 'check.suggestions' tem uma sugestão vazia")
        if len(text) > MAX_SUGGESTION_CHARS:
            raise ScriptError(
                f"{block_id}: sugestão com mais de {MAX_SUGGESTION_CHARS} caracteres: {text!r}"
            )
        if any(mark in text for mark in ("*", "_", "[[", "]]")):
            raise ScriptError(f"{block_id}: sugestão com markdown ou marcador de lacuna: {text!r}")
        key = text.strip().lower()
        if key in seen:
            raise ScriptError(f"{block_id}: sugestão repetida: {text!r}")
        seen.add(key)



"""
api/services/translation/translation.py

As traduções da aplicação, nos dois sentidos.

De inglês para a língua do aluno (`translate`): usa o Argos Translate, com um
pacote por língua de destino. Em português europeu, o texto traduzido passa
ainda por uma camada de substituições (_PTPT_RULES), como rede de segurança
para as frases em que o modelo ainda escreve à brasileira.

Da língua do aluno para inglês (`translate_to_english`): serve a pista
"Podes dizer: …" quando o aluno escreve em português ou espanhol.

Toda a lógica de tradução vive aqui: o browser não faz tratamento nenhum ao
texto que recebe.
"""

from __future__ import annotations

import re
import logging

from .learner_phrases import canned_english, looks_like_usable_english

logger = logging.getLogger("anglobot.translation")

# ─── CÓDIGOS DE LÍNGUA DO ARGOS ───────────────────────────────────────────────
# Os códigos de língua da aplicação e os códigos do Argos correspondentes. As
# línguas aqui são as três que o perfil do aluno aceita
# (models/user/user.py:NATIVE_LANGUAGE_CHOICES).
#
# O Argos tem pacotes separados para as duas variantes do português: "pt" é o
# europeu e "pb" o brasileiro. As _PTPT_RULES abaixo são só uma rede de
# segurança para as frases que o pacote europeu ainda escreva à brasileira.
ARGOS_LANG_MAP: dict[str, str] = {
    "pt-PT": "pt",
    "pt-BR": "pb",
    "es":    "es",
}


# ─── CORRECÇÕES PARA PORTUGUÊS EUROPEU ────────────────────────────────────────
# Substituições aplicadas ao texto depois de traduzido, para o passar a
# português europeu nas palavras em que o modelo ainda escreve à brasileira.
#
# As regras correm pela ordem em que estão escritas: as mais específicas vêm
# antes das mais gerais. Cada entrada é (padrão, substituição, é expressão
# regular).
#
# Estão agrupadas por tipo de diferença: vocabulário, pronomes e colocação,
# possessivos, formas verbais, preposições, ortografia e registo.

_PTPT_RULES: list[tuple[str, str, bool]] = [

    # ── Vocabulário ───────────────────────────────────────────────────────────

    # Transportes
    (r"\bônibus\b",         "autocarro",        True),
    (r"\bmetrô\b",          "metro",            True),
    (r"\btrem\b",           "comboio",          True),
    (r"\bcaminhão\b",       "camião",           True),
    (r"\bcaminhões\b",      "camiões",          True),

    # Tecnologia
    (r"\bcelular\b",        "telemóvel",        True),
    (r"\bcomputador portátil\b", "computador portátil", True),  # igual nas duas
    (r"\bnotebook\b",       "computador portátil", True),
    (r"\bdownload\b",       "transferência",    True),  # o estrangeirismo também se usa em PT-PT
    (r"\bupload\b",         "carregamento",     True),

    # Comida e bebida
    (r"\bsuco\b",           "sumo",             True),
    (r"\bbiscoito\b",       "bolacha",          True),
    (r"\bbiscoitos\b",      "bolachas",         True),
    (r"\bsorvete\b",        "gelado",           True),
    (r"\bcafezinho\b",      "bica",             True),
    (r"\bpipoca\b",         "pipocas",          True),
    (r"\bbebê\b",           "bebé",             True),       # só muda o acento

    # Casa e dia-a-dia
    (r"\bapartamento\b",    "apartamento",      True),       # igual nas duas
    (r"\bgeladeira\b",      "frigorífico",      True),
    (r"\bfogão\b",          "fogão",            True),       # igual nas duas
    (r"\bsofá\b",           "sofá",             True),       # igual nas duas
    (r"\bfaxineira\b",      "empregada de limpeza", True),
    (r"\bfaxineiro\b",      "empregado de limpeza", True),
    (r"\bbanheiro\b",       "casa de banho",    True),
    (r"\bbanheiros\b",      "casas de banho",   True),
    (r"\btoalete\b",        "casa de banho",    True),
    (r"\bprestação\b",      "prestação",        True),       # igual nas duas

    # Compras
    (r"\bloja\b",           "loja",             True),       # igual nas duas
    (r"\bshopping\b",       "centro comercial", True),
    (r"\bfila\b",           "fila",             True),       # igual nas duas

    # Trabalho
    (r"\bchefe\b",          "chefe",            True),       # igual nas duas
    (r"\bempresa\b",        "empresa",          True),       # igual nas duas
    (r"\bestágio\b",        "estágio",          True),       # igual nas duas
    (r"\bestagiário\b",     "estagiário",       True),       # igual nas duas
    (r"\bcargo\b",          "cargo",            True),       # igual nas duas

    # Escola
    (r"\bcolégio\b",        "escola",           True),
    (r"\bvestibular\b",     "exame de admissão", True),
    (r"\bfaculdade\b",      "faculdade",        True),       # igual nas duas

    # Palavras comuns
    (r"\blegal\b",          "fixe",             True),       # no registo coloquial
    (r"\bbackpack\b",       "mochila",          True),
    (r"\bmochila\b",        "mochila",          True),       # igual nas duas
    (r"\bpessoal\b",        "pessoal",          True),       # igual nas duas

    # ── Pronomes e colocação ──────────────────────────────────────────────────
    #
    # Não há regras aqui. A colocação do pronome átono ("me dá" contra
    # "dá-me") e a omissão do sujeito são diferenças de sintaxe que uma
    # substituição por expressão regular não distingue dos casos em que a
    # forma brasileira também é correcta em português europeu.

    # ── Possessivos ───────────────────────────────────────────────────────────
    #
    # Também sem regras: o artigo antes do possessivo ("a minha casa" contra
    # "minha casa") é opcional em vários contextos, e forçá-lo daria frases
    # erradas.

    # ── Formas verbais ────────────────────────────────────────────────────────
    #
    # Sem regras: "você" existe nas duas variantes, com registos diferentes.
    # Substituí-lo por "tu" destruiria o tratamento formal.

    # ── Preposições ───────────────────────────────────────────────────────────
    #
    # "em frente de" contrai-se ou muda de preposição conforme o que vem a
    # seguir; as regras mais específicas vêm primeiro.
    (r"\bem frente de suas casas\b",    "em frente das suas casas",     True),
    (r"\bem frente de sua\b",           "em frente da sua",             True),
    (r"\bem frente de seu\b",           "em frente do seu",             True),
    (r"\bem frente de um\b",            "em frente a um",               True),
    (r"\bem frente de uma\b",           "em frente a uma",              True),
    (r"\bem frente de o\b",             "em frente do",                 True),
    (r"\bem frente de a\b",             "em frente da",                 True),
    (r"\bem frente de\b",               "em frente a",                  True),

    # ── Ortografia ────────────────────────────────────────────────────────────
    #
    # Depois do Acordo Ortográfico as duas variantes partilham quase toda a
    # grafia. Ficam as consoantes que o português europeu pronuncia e por isso
    # mantém.

    (r"\bcontato\b",        "contacto",         True),
    (r"\bcontatos\b",       "contactos",        True),
    (r"\bfato\b",           "facto",            True),
    (r"\bfatos\b",          "factos",           True),
    (r"\bato\b",            "acto",             True),
    (r"\batos\b",           "actos",            True),
    (r"\bexato\b",          "exacto",           True),
    (r"\bexatos\b",         "exactos",          True),
    (r"\bexata\b",          "exacta",           True),
    (r"\bexatas\b",         "exactas",          True),
    (r"\bexatamente\b",     "exactamente",      True),
    (r"\bdireto\b",         "directo",          True),
    (r"\bdireta\b",         "directa",          True),
    (r"\bdirectamente\b",   "directamente",     True),  # já é a forma europeia
    (r"\bobjetivo\b",       "objectivo",        True),
    (r"\bobjetivos\b",      "objectivos",       True),
    (r"\bprojeto\b",        "projecto",         True),
    (r"\bprojetos\b",       "projectos",        True),
    (r"\brespeitável\b",    "respeitável",      True),  # igual nas duas
    (r"\bsuspeito\b",       "suspeito",         True),  # igual nas duas

    # ── Registo ───────────────────────────────────────────────────────────────
    #
    # Sem regras: "tá" e "né" existem também no registo informal português, e
    # substituí-los mudaria o tom do texto.
]


def _apply_ptpt_fixes(text: str) -> str:
    """O texto traduzido depois de lhe passarem todas as regras de português europeu."""
    for pattern, replacement, use_regex in _PTPT_RULES:
        if use_regex:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        else:
            text = text.replace(pattern, replacement)
    return text


# ─── LISTAS ───────────────────────────────────────────────────────────────────
# O Argos traduz ao nível da frase: um texto de várias linhas entregue numa só
# chamada é tratado como prosa contínua, e os marcadores de lista acabam a
# apontar para o conteúdo errado ou desaparecem. Por isso cada linha é
# traduzida em separado, com o marcador retirado antes e reposto depois: o
# modelo só vê o texto de cada item.

# O marcador no início de uma linha de lista: •, -, * ou um número seguido de
# ponto ou de parêntese.
_BULLET_PREFIX_RE = re.compile(r"^(\s*(?:[•\-\*]|\d+[.)])\s+)")


def _translate_line(text: str, argos_code: str, target_language: str) -> str:
    """
    Uma linha traduzida, com o marcador de lista, se o houver, intocado antes
    e depois da tradução.
    """
    import argostranslate.translate as _argos

    if not text.strip():
        return text

    m = _BULLET_PREFIX_RE.match(text)
    prefix = m.group(1) if m else ""
    content = text[len(prefix):]

    if not content.strip():
        return text

    translated = _argos.translate(content, "en", argos_code)
    if not translated:
        translated = content

    if target_language == "pt-PT":
        translated = _apply_ptpt_fixes(translated)

    return f"{prefix}{translated}"


# ─── DE INGLÊS PARA A LÍNGUA DO ALUNO ─────────────────────────────────────────

def translate(text: str, target_language: str) -> str:
    """
    O texto traduzido de inglês para a língua pedida ("pt-PT", "pt-BR" ou "es").

    Devolve o texto original, sem levantar excepção, quando a língua não é
    suportada, o tradutor não está instalado, o pedido falha ou a tradução vem
    vazia.
    """
    if not text or not text.strip():
        return text

    argos_code = ARGOS_LANG_MAP.get(target_language)
    if not argos_code:
        logger.warning("Unsupported target language: %s", target_language)
        return text

    try:
        # Importado aqui só para falhar cedo se o Argos não estiver instalado.
        import argostranslate.translate as _argos  # noqa: F401

        lines = text.split("\n")
        translated_lines = [
            _translate_line(line, argos_code, target_language) for line in lines
        ]
        translated = "\n".join(translated_lines)

        if not translated.strip():
            logger.warning("Argos returned empty translation for lang=%s", target_language)
            return text

        return translated

    except Exception as exc:
        logger.error("Translation error (lang=%s): %s", target_language, exc)
        return text

# ─── TO ENGLISH (pista "Podes dizer: ...") ─────────────────────────────────────
# Quando o aluno escreve em português ou espanhol, a app mostra-lhe como dizer
# o mesmo em inglês (services/moderation/language.py decide a língua). Usa o
# pacote do Argos da língua do aluno para inglês, se estiver instalado; sem
# ele, pede ao modelo uma tradução curta. Nunca levanta excepção: "" quando
# não há tradução (a pista aparece sem o exemplo).
TO_ENGLISH_MAX_CHARS = 300


def translate_to_english(text: str, source_language: str, variant: str = "UK") -> str:
    """
    Tradução para inglês de uma mensagem curta do aluno ("pt" ou "es").

    Por esta ordem: as frases feitas (learner_phrases.py), o modelo e só depois
    o Argos, que traduz à letra e dava frases erradas ("o que é para fazer?" →
    *What is it to do?*). O que vier do modelo ou do Argos ainda passa por
    `looks_like_usable_english`: se não passar, devolve "" e a pista aparece
    sem exemplo — melhor do que ensinar um erro.
    """
    text = (text or "").strip()[:TO_ENGLISH_MAX_CHARS]
    if not text or source_language not in ("pt", "es"):
        return ""

    canned = canned_english(text, variant)
    if canned:
        return canned

    source_is_question = text.rstrip().endswith(("?", "؟"))

    model = _to_english_with_model(text, source_language)
    if model and looks_like_usable_english(model, source_is_question=source_is_question):
        return model

    argos = _to_english_with_argos(text, source_language)
    if argos and looks_like_usable_english(argos, source_is_question=source_is_question):
        return argos

    return ""


def _to_english_with_model(text: str, source_language: str) -> str:
    """Tradução pelo modelo; "" se não houver modelo ou o pedido falhar."""
    try:
        from ..ai.engines.ollama_client import ollama_text

        language = {"pt": "Portuguese", "es": "Spanish"}[source_language]
        reply = ollama_text(
            call="to_english",
            messages=[{"role": "user", "content": (
                f"Translate this {language} message from an English learner into simple, natural English. "
                "Keep it as one short sentence or question, correct in grammar. "
                "Reply with the English sentence only, no quotes, no explanation.\n\n" + text
            )}],
            temperature=0.0,
            top_p=1.0,
        )
    except Exception as exc:  # noqa: BLE001 — sem modelo, tenta o Argos
        logger.info("to_english model unavailable: %s", exc)
        return ""
    reply = (reply or "").strip().strip('"').strip("“”").strip()
    return reply.splitlines()[0].strip() if reply else ""


def _to_english_with_argos(text: str, source_language: str) -> str:
    """Tradução pelo Argos; "" se o pacote não estiver instalado ou falhar."""
    try:
        import argostranslate.translate as _argos

        installed = {language.code: language for language in _argos.get_installed_languages()}
        source = installed.get(source_language)
        target = installed.get("en")
        if source is None or target is None or source.get_translation(target) is None:
            return ""
        translated = (_argos.translate(text, source_language, "en") or "").strip()
        if translated and translated.lower() != text.lower():
            return translated
    except Exception as exc:  # noqa: BLE001 — sem Argos, fica sem exemplo
        logger.info("Argos %s->en unavailable: %s", source_language, exc)
    return ""

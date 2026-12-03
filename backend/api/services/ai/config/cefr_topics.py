"""
api/services/ai/config/cefr_topics.py

Lista de referência de áreas gramaticais e vocabulares por nível do CEFR
(A1-C2), para o feedback dizer em que área o aluno está bem ou mal.

PROPÓSITO: o modelo recebe as perguntas, as respostas certas e as do
aluno, mas em vez de inventar livremente o nome da área linguística em
causa escolhe de uma lista fechada — reduz o risco de um modelo pequeno
(o modelo local, ver ollama_client.py) alucinar terminologia gramatical
incorrecta.

TRÊS CONSUMIDORES, e cada área entra no nível em que é ENSINADA:
  - o exame de nível (pattern_feedback.py), com conteúdo dos livros
    oficiais de preparação;
  - o Progress Check (progress_check.py), com o conteúdo da unit 1 do
    nível;
  - o Practice (practice/area_feedback.py), pelo lesson_area_feedback.py.

O fim de um step de lição não lê estas listas: as áreas são os títulos
dos cartões do próprio step (lesson/script/engine.py, _areas_by_card).
A acumulação abaixo põe os nomes do A1 ao alcance de um step de C1 ou
C2, sem nada que os prenda ao que o step ensinou.

As listas são ACUMULADAS até ao nível pedido (_up_to), porque nenhum dos
três avalia só o que o nível introduz: um exame de C1 tem itens de formas
verbais perfeitas, que são do B1, e a unidade revê os níveis anteriores
antes de avançar. Com a lista isolada, a área certa pode não estar lá
para ser escolhida, e o modelo escreve um nome de fora.

NÃO mexe em nenhum fixture de conteúdo (.txt/.json) — isto é consultado
só no momento da avaliação, não na criação de perguntas.

FONTES (todas oficiais Cambridge English / programa English Profile):
  - English Grammar Profile (EGP) e English Vocabulary Profile (EVP) —
    englishprofile.org, desenvolvido por Cambridge University Press &
    Assessment com Anne O'Keeffe e Geraldine Mark (autoras também de
    "English Grammar Today", CUP), a partir do Cambridge Learner
    Corpus — a referência académica standard para "que estrutura
    gramatical/vocabulário é típico de que nível do CEFR".
  - Handbooks oficiais Cambridge por exame: A2 Key, B1 Preliminary,
    B2 First, C1 Advanced, C2 Proficiency (cambridgeenglish.org) — a
    lista de "grammar/vocabulary" de cada exame já reflecte o EGP/EVP
    aplicado ao formato de prova real.

NOTA IMPORTANTE (limite honesto): isto NÃO é uma extracção literal da
base de dados completa do EGP (que tem >3000 "structures" catalogadas
com granularidade tipo "can use 'll for real-time decisions" — demasiado
fino para este uso). É uma curadoria PRÁTICA das áreas mais amplas e
reconhecíveis dentro de cada nível, adequada para um LLM classificar um
padrão de erros — não um substituto do EGP para investigação linguística
a sério.
"""
from __future__ import annotations

# ─────────────────────────────────────────────────────────────────────
# GRAMMAR_TOPICS — estruturas gramaticais tipicamente introduzidas em
# cada nível (cumulativo na prática: um aluno de B2 já deve dominar as
# do A1-B1, mas listamos só as que são "novas"/criteriais nesse nível,
# tal como o EGP as classifica — repetir tudo em cada nível tornaria a
# lista inútil para apontar ONDE está a dificuldade actual do aluno).
# ─────────────────────────────────────────────────────────────────────
GRAMMAR_TOPICS: dict[str, list[str]] = {
    "A1": [
        "verb 'to be' (am/is/are)",
        "present simple (affirmative, negative, questions)",
        "articles (a/an/the) and basic plurals",
        "possessive adjectives and 's (my, your, John's)",
        "demonstratives (this/that/these/those)",
        "there is / there are",
        "basic prepositions of place and time (in/on/at)",
        "subject and object pronouns",
        "can for ability and simple requests",
        "imperatives",
        "cardinal and ordinal numbers, dates and time",
        "have got / has got",
        "present continuous for actions happening now",
        "past simple of 'to be' (was/were)",
        "past simple, regular verbs and common irregular verbs",
        "basic question words (what/where/who/when/how)",
        "some / any / a lot of",
    ],
    "A2": [
        "present continuous for future arrangements",
        "going to for future plans and predictions",
        "past continuous",
        "comparative and superlative adjectives",
        "adverbs of frequency and manner",
        "countable and uncountable nouns, much/many/a few/a little",
        "modals: must/mustn't, have to/don't have to, should",
        "prepositions of movement",
        "verb + -ing vs verb + to-infinitive (common patterns, like/want/would like)",
        "present perfect (basic, with ever/never/just/already/yet)",
        "first conditional",
        "will for spontaneous decisions and predictions",
        "question tags (basic)",
        "reflexive pronouns",
        "phrasal verbs (very common, e.g. get up, turn on)",
        "so / because / but / although (basic linkers)",
        "question formation (word order, auxiliaries, subject questions)",
        "present simple vs present continuous (contrast)",
    ],
    "B1": [
        "present perfect vs past simple",
        "present perfect continuous",
        "past perfect (basic)",
        "second conditional",
        "future forms review (will/going to/present continuous contrast)",
        "modals of deduction and speculation (must/might/could/can't be)",
        "passive voice (present and past simple)",
        "reported speech: statements and questions",
        "defining relative clauses (who/which/that/where)",
        "used to for past habits and states",
        "gerunds and infinitives (extended patterns, verb + preposition + -ing)",
        "quantifiers (both, neither, either, none)",
        "linking words of contrast and cause/result (however, so, therefore)",
        "phrasal verbs (extended range, separable/inseparable)",
        "question tags (extended, all tenses)",
    ],
    "B2": [
        "third conditional",
        "mixed conditionals (basic)",
        "past perfect continuous",
        "future perfect and future continuous",
        "passive voice (extended: modals + passive, causative have/get something done)",
        "reported speech (extended: commands, advanced tense back-shift, reporting verbs)",
        "non-defining relative clauses, whose/whom",
        "modals of obligation and permission in the past (had to, was allowed to, needn't have)",
        "wish / if only for regret and hypothetical situations",
        "advanced gerund/infinitive contrasts (stop/remember/try + -ing vs to-infinitive)",
        "participle clauses (basic, -ing/-ed as adjectives)",
        "articles and determiners (advanced/exception cases)",
        "linking words and cohesive devices (despite, in spite of, whereas, provided that)",
        "emphatic structures (do/does/did for emphasis)",
        "indirect and embedded questions (Could you tell me where...)",
    ],
    "C1": [
        "mixed conditionals (extended, all combinations)",
        "inversion after negative/limiting adverbials (Not only..., Rarely..., No sooner...)",
        "cleft sentences (It was X that..., What I need is...)",
        "advanced passive constructions (reporting structures: it is said that / he is thought to have)",
        "participle clauses (advanced, reduced relative and time/reason clauses)",
        "subjunctive in formal contexts (It is essential that he be informed)",
        "advanced modals of speculation about the past (should have, needn't have, might have)",
        "ellipsis and substitution in connected speech/writing",
        "advanced collocation and dependent prepositions",
        "hedging language and discourse markers for academic/formal register",
        "nominalisation (turning verbs/adjectives into abstract nouns for formal style)",
        "advanced comparative structures (the more..., the more...; as/though inversion)",
        "adverb position in the sentence (front, mid and end position)",
    ],
    "C2": [
        "rare/literary inversion (Strange as it may seem..., Were it not for...)",
        "advanced cleft and pseudo-cleft sentences for rhetorical emphasis",
        "fronting for information structure and emphasis",
        "subjunctive and formal/archaic structures in appropriate register",
        "complex nominalisation and abstraction in academic/formal writing",
        "fine-grained modality and hedging (nuanced degrees of certainty, distancing language)",
        "advanced cohesion and discourse organisation across long, complex texts",
        "idiomatic and figurative language used with precision (collocation, connotation)",
        "register-switching and stylistic control (formal/informal/ironic register in context)",
        "reduced clauses and dense syntactic compression typical of formal written English",
    ],
}

# ─────────────────────────────────────────────────────────────────────
# VOCABULARY_TOPICS — domínios/temas de vocabulário tipicamente
# associados a cada nível (também cumulativo na prática; cada nível
# lista o que é tipicamente NOVO nesse nível segundo o EVP e os
# handbooks oficiais).
# ─────────────────────────────────────────────────────────────────────
VOCABULARY_TOPICS: dict[str, list[str]] = {
    "A1": [
        "personal information (name, age, nationality)",
        "countries and nationalities",
        "family members",
        "everyday objects and classroom items",
        "numbers, colours, days, months",
        "food and drink (basic)",
        "daily routines",
        "places in a town",
        "clothes",
        "basic weather",
        "telling the time",
    ],
    "A2": [
        "hobbies and free-time activities",
        "travel and holidays (basic)",
        "shopping and money",
        "health and illness (basic)",
        "jobs and workplaces (basic)",
        "describing people and appearance",
        "narrating past events",
        "giving directions",
        "technology and devices (basic)",
        "houses and furniture",
    ],
    "B1": [
        "education and school life",
        "environment and nature (basic)",
        "feelings and relationships",
        "media: TV, films, music",
        "sport",
        "travel experiences and booking",
        "food and cooking",
        "festivals and celebrations",
        "work and careers (basic)",
        "common adjectives and degree adverbs for describing and grading",
    ],
    "B2": [
        "news and current affairs",
        "environment and sustainability",
        "technology and social media",
        "education systems",
        "health and lifestyle",
        "culture and the arts",
        "business and the workplace",
        "relationships and society",
        "science (general)",
    ],
    "C1": [
        "business and economics",
        "politics and society",
        "science and technology (advanced)",
        "arts and literature",
        "academia and research",
        "environmental and global issues",
        "psychology and human behaviour",
        "media and communication (advanced)",
        "law and ethics (general)",
        "language learning and language change",
    ],
    "C2": [
        "specialised/academic vocabulary across disciplines",
        "abstract and philosophical concepts",
        "idiomatic and figurative expressions",
        "literary and rhetorical vocabulary",
        "nuanced socio-political discourse",
        "professional and formal register vocabulary",
        "connotation and precise synonym choice",
    ],
}


# Os níveis por ordem, para as listas se acumularem de A1 até ao nível pedido.
LEVEL_ORDER = ("A1", "A2", "B1", "B2", "C1", "C2")


def _up_to(topics: dict[str, list[str]], level: str) -> list[str]:
    """
    As áreas de todos os níveis até `level`, inclusive, pela ordem dos níveis.

    Acumula porque nenhum dos três consumidores avalia só o que o nível
    introduz: um exame de C1 tem itens de formas verbais perfeitas, que são do
    B1; o Progress Check e o exercício do Practice olham para a unidade, que
    revê os níveis anteriores antes de avançar. Com a lista isolada, a área
    certa pode não estar lá para ser escolhida.
    """
    upper = level.upper()
    if upper not in topics:
        return []
    names: list[str] = []
    for name in LEVEL_ORDER:
        names.extend(topics.get(name, []))
        if name == upper:
            break
    return names


def grammar_topics_for(level: str) -> list[str]:
    """Devolve as áreas gramaticais de referência até ao nível dado, inclusive.
    Níveis desconhecidos devolvem lista vazia (o chamador deve cair num
    fallback genérico, nunca inventar um nível)."""
    return _up_to(GRAMMAR_TOPICS, level)


def vocabulary_topics_for(level: str) -> list[str]:
    """Devolve os domínios de vocabulário de referência até ao nível dado,
    inclusive. Mesma regra de fallback que grammar_topics_for."""
    return _up_to(VOCABULARY_TOPICS, level)

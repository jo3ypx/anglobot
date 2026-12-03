"""
api/services/moderation/wordlists.py

Listas do filtro de linguagem ofensiva (offensive.py), em inglês, português
(PT-PT e PT-BR) e espanhol — as línguas da app. Todas se aplicam a todas as
mensagens, seja qual for a língua da conta: os alunos misturam línguas.

As entradas estão já na forma normalizada de offensive.normalize: minúsculas,
sem acentos (o "ñ" fica), sem apóstrofos, hífenes como espaços. Uma entrada que
acaba em "*" apanha também as palavras que começam por ela ("fuck*" apanha
"fucking"); as outras só a palavra inteira. As letras podem vir repetidas no
texto ("fuuuck") e as vogais trocadas por "*" ("f*ck") — isso é tratado no
código, não aqui.

Ficaram de fora, de propósito, palavras com um sentido comum inofensivo numa
das línguas, que dariam falsos alarmes: "puto" (miúdo em PT-PT), "bicha" (fila
em PT-PT), "cu" (abreviatura de "see you"), "dick" e "fag" sozinhos (nome
próprio; cigarro em inglês britânico), "cono" (cone em espanhol), "hostia",
"damn", "hell", "crap", "caraças" (exclamação branda em PT-PT; normalizada
seria "caracas", a cidade). Os insultos que só ofendem dirigidos a alguém ("burro",
"useless") estão em INSULTS e têm regras próprias em offensive.py.

Para acrescentar uma palavra: pô-la na lista certa, na forma normalizada, e
juntar um caso ao tests/services/test_moderation.py.
"""

# Palavrões e ofensas que contam sempre (menos dentro de uma pergunta sobre o
# significado da palavra — ver offensive.MEANING_QUESTION).
PROFANITY: dict[str, list[str]] = {
    "en": [
        "fuck*", "motherfuck*", "fck*", "fuk", "fuking", "fukin", "f*k", "wtf", "stfu", "fml",
        "shit*", "bullshit*", "horseshit", "dipshit*", "sh*t",
        "bitch*", "b*tch", "bastard*", "asshole*", "arsehole*", "arse", "dickhead*", "cocksucker*",
        "cunt*", "whore*", "slut*", "wanker*", "twat*", "bollocks", "dumbass*", "jackass*",
        "piece of shit", "son of a bitch", "piss off", "pissoff",
        "retard*", "faggot*", "nigg*",
    ],
    "pt": [
        "caralho*", "crlh", "krl", "krlh",
        "foda", "fodas", "fodase", "foda se", "foder", "fodido", "fodida", "fodidos", "fodidas",
        "fode", "fodem", "fodeu", "fodi", "fodia", "fodendo",
        "merda*", "mrd", "porra*", "puta", "putas", "putaria", "puta que pariu", "pqp", "fdp",
        "filho da puta", "filha da puta", "cabrao", "cabroes", "cona", "conas",
        "no cu", "tomar no cu", "cuzao", "cuzona", "bosta*", "buceta*", "corno*", "punheta*",
        "vsf", "tnc", "vtnc", "paneleiro*", "maricas", "viado*", "sapatao",
    ],
    "es": [
        "mierda*", "joder", "jodido*", "jodete", "jodan", "puta", "putas", "hijo de puta", "hija de puta",
        "hdp", "coño*", "cabron*", "gilipollas", "pendej*", "chinga*", "verga", "vergas", "culero*",
        "culiao*", "carajo", "cojones", "concha de tu madre", "concha tu madre", "pelotudo*",
        "maricon*", "marica",
    ],
}

# Insultos: só contam dirigidos a alguém ("you're useless", "és um inútil",
# "eres un inútil", "seu idiota", "bot inútil") ou sozinhos na mensagem.
# Aceitam o plural (-s, -es).
INSULTS: dict[str, list[str]] = {
    "en": [
        "idiot", "idiotic", "stupid", "dumb", "moron", "useless", "loser", "pathetic", "trash", "garbage",
        "ugly", "fool", "clown", "imbecile", "incompetent", "worthless", "brainless", "dick", "prick",
        "pussy", "jerk", "cow", "pig", "scum",
    ],
    "pt": [
        "inutil", "idiota", "estupido", "estupida", "burro", "burra", "parvo", "parva", "imbecil",
        "otario", "otaria", "cretino", "cretina", "anormal", "atrasado", "atrasada", "besta",
        "palhaco", "palhaca", "lixo", "nojento", "nojenta", "incompetente", "retardado", "retardada",
        "mongoloide", "badalhoco", "badalhoca", "porco", "porca", "vaca", "cabra", "escumalha", "ridiculo",
        "ridicula",
    ],
    "es": [
        "inutil", "idiota", "estupido", "estupida", "tonto", "tonta", "tarado", "tarada", "subnormal",
        "imbecil", "payaso", "payasa", "basura", "boludo", "boluda", "zorra", "capullo", "cretino",
        "cretina", "burro", "burra", "asqueroso", "asquerosa", "retrasado", "retrasada", "cerdo", "cerda",
        "ridiculo", "ridicula",
    ],
}

# Falta de respeito que conta sempre, seja qual for a forma.
DISRESPECT: dict[str, list[str]] = {
    "en": [
        "shut up", "shutup", "go to hell", "screw you", "i hate you", "kill yourself", "kys",
        "go die", "drop dead",
    ],
    "pt": [
        "cala te", "calate", "cala a boca", "cala boca", "cale se", "calese", "vai te lixar", "vai te catar",
        "vai para o inferno", "vai pro inferno", "vai po inferno", "odeio te", "te odeio", "odeio vos",
        "mata te",
    ],
    "es": [
        "callate", "cierra la boca", "vete al infierno", "vete a la mierda", "te odio", "que te jodan",
        "muerete", "largate", "pierdete",
    ],
}

# Palavras que parecem uma entrada da lista mas são inofensivas (ex.: o
# cogumelo shiitake bate em "shit*" com a letra repetida).
ALLOWED_WORDS = {
    "shiitake", "shitake", "scunthorpe", "cabrales", "cockpit", "cocktail", "cocktails", "shittim",
    "putative", "putativo", "putativa", "merdeka", "fodder", "arsenal", "arsenic", "cumbersome",
    "bitcoin", "dickens", "dickinson", "vergar", "vergado", "vergada",
    # "nigg*" e "retard*" apanham palavras inglesas comuns (niggle é do C1).
    "niggle", "niggles", "niggled", "niggling", "retardant", "retardants",
}

# Quem é o alvo de um insulto: marcas antes da palavra (uma ou duas palavras,
# com os acentos — "és" é português, "es" é espanhol).
DIRECT_MARKERS_1 = {
    # inglês
    "you", "u", "ur", "youre", "your", "ya", "yu", "hes", "shes", "theyre",
    # português
    "és", "seu", "sua", "seus", "suas", "que", "grande", "vc", "voce", "você",
    # espanhol
    "eres", "qué", "vaya", "pedazo",
    # exclamações ("what a stupid question", "such an idiot")
    "what", "such",
}
DIRECT_MARKERS_2 = {
    ("you", "are"), ("u", "r"), ("he", "is"), ("she", "is"), ("they", "are"),
    ("what", "a"), ("such", "a"), ("you", "re"),
    ("você", "é"), ("voce", "é"), ("vc", "é"), ("tu", "és"), ("ele", "é"), ("ela", "é"),
    ("eles", "são"), ("elas", "são"), ("tu", "es"), ("voce", "e"), ("vc", "e"),
    ("usted", "es"), ("él", "es"), ("ella", "es"), ("tú", "eres"), ("ustedes", "son"),
}
# Palavras que podem ficar entre a marca e o insulto ("you are SO stupid",
# "és MESMO UM inútil", "eres UN inútil").
FILLERS = {
    # inglês
    "are", "a", "an", "the", "so", "such", "really", "very", "total", "totally", "complete",
    "completely", "just", "being", "big", "little", "fucking",
    # português
    "um", "uma", "o", "mesmo", "muito", "mt", "bem", "tão", "tao", "completamente", "totalmente",
    "mas", "cá", "ca",
    # espanhol
    "un", "una", "el", "la", "muy", "tan", "todo", "totalmente", "de",
}
# Nomes com que o aluno se dirige ao bot ("stupid bot", "bot inútil").
BOT_NOUNS = {"bot", "robot", "robô", "robo", "anglobot", "máquina", "maquina", "ai", "ia"}
# Verbos de ligação depois do nome do bot ("anglobot is stupid", "o bot é burro").
BOT_COPULAS = {"is", "é", "e", "es", "eres", "és", "are"}

# Marcas possessivas: "your stupid" (= you're) conta, mas "your trash can"
# (outra palavra a seguir ao insulto) não.
POSSESSIVE_MARKERS = {"your", "ur"}
# Marcas de exclamação ("que burro!", "what a fool!"): antes de um artigo
# definido ("acho que o porco…", "what the pig ate") não são exclamação.
# O "a" é artigo definido em português mas não em inglês ("what a fool!"
# conta), por isso os artigos vão por marca.
DEFINITE_AFTER_EXCLAMATION = {
    "que": {"o", "a", "os", "as", "el", "la", "los", "las"},
    "qué": {"el", "la", "los", "las"},
    "what": {"the"},
}
# Animais que também são insulto: só contam sem outra palavra a seguir
# ("you pig!" conta; "a pig farmer" não). "Burro", "besta" e "cabra" ficam de
# fora: em português são sobretudo insulto ("és burro demais").
ANIMAL_INSULTS = ("cow", "pig", "vaca", "porco", "porca", "cerdo", "cerda")
# Ligações depois do insulto que não fazem dele um nome composto.
CONJUNCTIONS = {"and", "e", "y", "or", "ou", "o"}

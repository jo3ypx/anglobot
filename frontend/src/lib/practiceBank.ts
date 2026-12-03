/**
 * src/lib/practiceBank.ts
 *
 * Tipos e funções puras dos exercícios do banco do Practice (sem React):
 * formas do conteúdo que o backend envia (selectors/practice/practice_bank.py,
 * sem respostas), forma do resultado da correcção
 * (services/practice/bank_grading.py) e montagem das respostas escritas.
 */
import { API_BASE_URL, LESSON_MEDIA_PATH, PRACTICE_MEDIA_PATH } from "./api";

/** Separador do Practice a que um exercício do banco pertence. */
export type BankSkill = "vocabulary" | "grammar" | "reading" | "listening" | "writing" | "speaking";

/** Os seis skills, pela ordem em que o hub do Practice os mostra. */
export const BANK_SKILLS: BankSkill[] = ["vocabulary", "grammar", "reading", "listening", "writing", "speaking"];

/** Opções de uma pergunta de escolha: letra ("a", "b", ...) → texto da opção. */
export type Options = Record<string, string>;

/** Uma fala de um diálogo do enunciado ou de uma resposta possível. */
export interface DialogueLine {
  /** Quem fala; null numa linha sem falante nomeado. */
  speaker: string | null;
  /** Texto da fala, já com os marcadores de lacuna quando os houver. */
  text: string;
  /** gap_verb_form: conversa a que a linha pertence (mini-diálogos separados, a contar de 0). */
  conversation?: number;
}

/** Campo de uma ficha pessoal (FACT FILE). */
export interface FactFileEntry {
  /** Nome do campo ("Name", "Age", ...). */
  label: string;
  /** Valor do campo. */
  value: string;
}

/**
 * Exercício do banco devolvido por GET /api/practice/bank/next/, já sem as
 * chaves de correcção e feedback (respostas, pistas, definições, transcrição).
 */
export interface BankExercise {
  /** Identificador do exercício; vai em todos os pedidos que lhe dizem respeito. */
  id: number;
  /** Código da unidade do currículo de onde o exercício vem. */
  unit_code: string;
  /** Nível CEFR da unidade ("A1" a "C2"). */
  level: string;
  /** Separador do Practice em que o exercício aparece. */
  skill: BankSkill;
  /** Tipo do exercício; decide o componente que o desenha e como se corrige. */
  exercise_type: string;
  /** Pasta da media do exercício; vazia quando a media é a das lições. */
  media_folder: string;
  /**
   * Secção da ficha que este exercício trata. null (ou ausente) quando não há
   * matéria para mostrar — a skill não tem ficha, ou a ficha da unidade não
   * tem a secção —, e aí o botão do material de estudo não aparece.
   */
  study_section?: string | null;
  /** Enunciado, perguntas e tudo o que o ecrã mostra. */
  content: BankContent;
}

/**
 * Conteúdo de um exercício do banco. Só `topic`, `instructions` e `questions`
 * existem em todos os tipos: os restantes campos são de tipos concretos e o
 * comentário de cada um diz de quais.
 */
export interface BankContent {
  /** Tema do exercício, mostrado por cima do enunciado. */
  topic: string;
  /** Enunciado tal como o aluno o lê. */
  instructions: string;
  /** guided_writing: tarefa, tópicos, comprimento pedido e resposta possível da chave. */
  task?: string;
  /** guided_writing: tópicos que o texto tem de cobrir. */
  notes?: string[] | null;
  /** guided_writing: comprimento pedido ("100–120 words"). */
  word_count?: string;
  /** guided_writing: resposta possível da chave; só chega com o feedback da reescrita. */
  possible_answer?: string | null;
  /** guided_writing: ficha que a tarefa dá para o aluno transformar em texto. */
  fact_file?: FactFileEntry[] | null;
  /** gap_verb_form: verbo dado pelo enunciado, quando as lacunas não o repetem. */
  verb?: string | null;
  /** gap_verb_box: itens (frase ou diálogo) e as lacunas de cada um. */
  items?: BankItem[];
  /** excerpt_order: excertos pela ordem impressa. */
  excerpts?: BankExcerpt[];
  /** excerpt_order: o excerto já numerado e a posição que ocupa. */
  given?: { number: number; position: number } | null;
  /** spoken_roleplay: situação, papéis, expressões a dizer, conversa modelo e fases. */
  situation?: string;
  /** spoken_roleplay: papel que o bot faz na conversa. */
  role_bot?: string;
  /** spoken_roleplay: papel que o aluno faz na conversa. */
  role_student?: string;
  /** spoken_roleplay: expressões que o aluno tem de dizer ao longo das fases. */
  targets?: string[];
  /** spoken_roleplay: conversa modelo. */
  model?: DialogueLine[];
  /** spoken_roleplay e spoken_long_turn: fases da parte oral, pela ordem. */
  phases?: SpokenPhase[];
  /** Exemplo resolvido antes das perguntas; null quando não há. */
  example?: {
    /** Frase do exemplo, com a lacuna onde ela está. */
    stem?: string;
    /** gap_word_box: fala do balão por cima da frase. */
    bubble?: string;
    /** gap_verb_box: verbo da caixa que o exemplo usa, riscado de início. */
    box_verb?: string;
    /** Opções do exemplo, quando o tipo é de escolha. */
    options?: Options;
    /** Resposta do exemplo (a única resposta que o conteúdo traz). */
    answer?: string;
    /** gap_verb_form: verbo que o exemplo põe na forma certa. */
    verb?: string;
    /** word_order: blocos do exemplo, baralhados. */
    words?: string[];
    /** word_order: pontuação com que a frase do exemplo acaba. */
    punctuation?: string;
    /** letter_order: letras do exemplo. */
    letters?: string[];
    /** letter_order: forma da resposta ("aaa AA"), com as maiúsculas e os espaços. */
    shape?: string;
    /** sentence_correction e word_insertion: frase de partida do exemplo. */
    sentence?: string;
    /** word_insertion: palavra que o exemplo insere na frase. */
    word?: string;
    /** word_formation: palavra-base do exemplo. */
    base?: string;
  } | null;
  /** Perguntas do exercício. */
  questions: BankQuestion[];
  /** Diálogo comum a todas as perguntas (dialogue_multiple_choice, gap_verb_form). */
  lines?: DialogueLine[];
  /** Caixa de palavras ou verbos de onde saem as respostas de todas as lacunas. */
  box?: string[];
  /** Texto de partida do exercício: carta, artigo, perfil ou conjunto de textos. */
  source?: {
    /** Que género de texto é ("letter", "article", "articles", "profile", ...). */
    type: string;
    /** Carta ou email: quem escreve. */
    from?: string;
    /** Carta ou email: a quem se dirige. */
    to?: string;
    /** Texto corrido, quando não vem partido em parágrafos nem em secções. */
    text?: string;
    /** Título do texto; null quando não existe título. */
    title?: string | null;
    /** Texto partido em secções com cabeçalho (heading a null numa secção sem ele). */
    sections?: Array<{ heading: string | null; text: string }>;
    /** Carta ou artigo do reading: parágrafos numerados. */
    paragraphs?: Array<{ number: number | null; text: string }>;
    /** Perfil do writing: a ficha pessoal do modelo. */
    fact_file?: FactFileEntry[];
    /** Reading com vários textos (type "articles"): cada texto com o seu título. */
    texts?: Array<{ title: string; text: string; paragraphs?: Array<{ number: number | null; text: string }> }>;
  };
  /**
   * Partes do exercício: uma cadeia de caracteres quando a parte é só um
   * enunciado, ou um objecto quando tem exemplo, áudio ou regras próprias.
   */
  parts?: Array<
    | string
    | {
        /** Enunciado desta parte. */
        instructions: string;
        /** Numa parte de caixa de um listening, o exemplo não tem opções. */
        example: { stem: string; options?: Options; answer: string } | null;
        /** listening com um áudio por parte: o ficheiro desta parte. */
        audio_file?: string;
        /** listening: parte de caixa (as perguntas completam-se com estas palavras). */
        box?: string[];
        /** reading: parte de correspondência em que cada letra serve um só item. */
        each_once?: boolean;
        /** reading com vários textos: índice do texto a que a parte se refere. */
        text?: number;
        /** listening: parte de escrita (o aluno escreve o que ouve na lacuna). */
        write?: boolean;
      }
  >;
  /** listening: `file` é null quando cada parte tem o seu áudio (`audio_file`). */
  audio?: { file: string | null; plays_allowed: number };
  /** statement_choice e matching: opções comuns a todas as frases ou itens. */
  heading?: string;
  /** As opções, quando são as mesmas para todos os itens. */
  options?: Options;
  /** matching: cada item e a sua opção são uma troca de falas (A/B no fim). */
  exchange?: boolean;
  /** guided_writing: post de fórum a que o aluno responde num comentário. */
  forum_post?: ForumPost | null;
  /** guided_writing: excerto a que a tarefa responde (cartão de citação), em parágrafos. */
  task_text?: string[] | null;
  /** matching: diálogos de onde vêm as opções; as partes sublinhadas (__…__) são as opções, pela ordem. */
  dialogues?: DialogueLine[][] | null;
  /** key_word_transformation: número mínimo e máximo de palavras na lacuna. */
  word_limits?: [number, number];
  /** word_formation: título e texto, com as lacunas [[N:BASE]]. */
  title?: string;
  /** word_formation: texto com as lacunas [[N:BASE]]. */
  text?: string;
  /** spoken_long_turn: cartão (pergunta e ideias) e o tempo do long turn, em segundos. */
  card?: { title: string; bullets: string[] };
  /** spoken_long_turn: tempo de fala pedido, em segundos. */
  speaking_seconds?: number;
}

/** Post de um fórum (guided_writing): o aluno escreve no campo de comentário. */
export interface ForumPost {
  /** Título do post. */
  title: string;
  /** Número de gostos mostrado no cartão do post. */
  likes: number;
  /** Número de comentários mostrado no cartão do post. */
  comments: number;
  /** Parágrafos do post, pela ordem. */
  paragraphs: string[];
}

/** excerpt_order: um excerto da explicação, pela ordem. */
export interface BankExcerpt {
  /** Número do excerto na ordem impressa (a ordem baralhada que o aluno vê). */
  number: number;
  /** Texto do excerto. */
  text: string;
}

/** spoken_roleplay: uma fase da conversa, com a tarefa e as expressões pedidas. */
export interface SpokenPhase {
  /** Número da fase, a contar de 1. */
  number: number;
  /** O que o aluno tem de fazer nesta fase. */
  task: string;
  /** Expressões que esta fase pede. */
  targets: string[];
}

/** Resposta de POST /api/practice/speaking/turn/. */
export interface SpokenTurn {
  /** Exercício a que o turno pertence. */
  exercise_id: number;
  /** Fala do bot neste turno. */
  reply: string;
  /** Fase em que o turno decorreu. */
  phase: number;
  /** null quando esta era a última fase. */
  next_phase: number | null;
  /** Expressões-alvo que o aluno disse neste turno. */
  said: string[];
  /** A fala do bot é a de recurso: o modelo não respondeu. */
  model_failed: boolean;
}

/** Resposta de POST /api/practice/speaking/finish/ (resumo contado pelo código). */
export interface SpokenSummary {
  /** Exercício a que o resumo pertence. */
  exercise_id: number;
  /** "first" fica registada como tentativa; "retry" é repetição e não conta. */
  attempt: "first" | "retry";
  /** Número de fases com fala do aluno. */
  phases_done: number;
  /** Fases que o exercício tem. */
  phases_total: number;
  /** Expressões-alvo ditas em qualquer fase. */
  said: string[];
  /** Expressões-alvo que ficaram por dizer. */
  missing: string[];
  /** Expressões ditas em cada fase, com o número da fase como chave. */
  by_phase: Record<string, string[]>;
  /** O áudio foi percebido; null quando a análise não correu. */
  clear: boolean | null;
}

/** gap_verb_box: uma frase ou diálogo do exercício, com as suas lacunas. */
export interface BankItem {
  /** Número do item no livro. */
  number: number;
  /** Frase do item, com os marcadores das lacunas. */
  stem?: string;
  /** Falas do item, quando ele é um mini-diálogo em vez de uma frase. */
  dialogue?: DialogueLine[];
  /** Números das perguntas cujas lacunas estão dentro deste item. */
  gaps: number[];
}

/**
 * Uma pergunta do exercício, tal como chega ao browser: sem resposta, sem
 * pista e sem explicação das opções erradas. Como em BankContent, quase todos
 * os campos são de tipos concretos.
 */
export interface BankQuestion {
  /** Número da pergunta; é a chave das respostas e dos resultados. */
  number: number;
  /** Índice da parte a que a pergunta pertence, quando o exercício tem partes. */
  part?: number;
  /** Texto da pergunta ou frase com a lacuna; null quando a pergunta não tem texto próprio. */
  stem?: string | null;
  /** Opções desta pergunta, nos tipos de escolha. */
  options?: Options;
  /** Falas desta pergunta, quando ela é um mini-diálogo. */
  dialogue?: DialogueLine[];
  /** gap_verb_form: verbo a pôr na forma certa nesta lacuna. */
  verb?: string;
  /** word_order: blocos baralhados desta frase. */
  words?: string[];
  /** word_order: pontuação com que esta frase acaba. */
  punctuation?: string;
  /** letter_order: letras trocadas do item, pela ordem. */
  letters?: string[];
  /** letter_order: forma da resposta ("aaa AA"), com as maiúsculas e os espaços. */
  shape?: string;
  /** gap_word_box: número da pergunta em cuja frase ou diálogo está esta lacuna. */
  part_of?: number;
  /** gap_word_box: fala do balão por cima da frase. */
  bubble?: string;
  /** gap_word_box: fotografia por cima desta pergunta (e das seguintes, até à próxima). */
  image?: string;
  /** Texto alternativo da imagem. */
  image_alt?: string;
  /** gap_word_box: letras à volta da lacuna ("b…t"), mostradas na lacuna vazia. */
  hint?: string;
  /** sentence_correction e word_insertion: frase de partida desta pergunta. */
  sentence?: string;
  /** word_insertion: palavra a inserir nesta frase. */
  word?: string;
  /** key_word_transformation: palavra-chave e frase-modelo com a lacuna "...........". */
  keyword?: string;
  /** key_word_transformation: frase-modelo com a lacuna a preencher. */
  template?: string;
  /** word_formation: palavra-base (em maiúsculas) da lacuna. */
  base?: string;
  /** gapped_sentences: as três frases com a mesma lacuna [[N]]. */
  sentences?: string[];
}

/** Resposta de POST /api/practice/speaking/finish/ num long turn (contada pelo código). */
export interface LongTurnSummary {
  /** Exercício a que o resumo pertence. */
  exercise_id: number;
  /** "first" fica registada como tentativa; "retry" é repetição e não conta. */
  attempt: "first" | "retry";
  /** Número de fases com fala do aluno. */
  phases_done: number;
  /** Fases que o exercício tem. */
  phases_total: number;
  /** Duração das gravações do long turn; null quando não foi possível medir. */
  seconds: number | null;
  /** Tempo de fala pedido pelo exercício, em segundos. */
  target_seconds: number;
  /** Ideias do cartão que o aluno referiu no long turn. */
  ideas_mentioned: string[];
  /** Ideias do cartão que ficaram por referir. */
  ideas_missing: string[];
  /** O áudio foi percebido; null quando a análise não correu. */
  clear: boolean | null;
  /** Resposta possível (falas), só no fim. */
  possible_answer: DialogueLine[] | null;
}

/** Resultado de uma pergunta, dentro da correcção de um exercício. */
export interface ItemResult {
  /** Número da pergunta a que o resultado pertence. */
  number: number;
  /** A resposta está certa. */
  correct: boolean;
  /** O que o aluno respondeu, como foi enviado. */
  given: string;
  /** O aluno ainda pode alterar esta resposta e mandar corrigir outra vez. */
  retry_allowed: boolean;
  /** Resposta certa; null enquanto houver nova tentativa por fazer. */
  correct_answer: string | null;
  /** Pista para a nova tentativa; null quando a resposta está certa ou não há pista. */
  clue: string | null;
  /**
   * Certa pela forma longa num exercício que pede a curta ("is not" por
   * "isn't"): conta como certa e o aluno vê uma nota.
   */
  other_form?: boolean;
  /**
   * Transformação certa mas fora do intervalo de palavras do exercício: o
   * [mínimo, máximo] anunciado, para o ecrã explicar porque é que a resposta
   * não contou (regra do Cambridge — api/core/word_limit.py).
   */
  word_limit?: [number, number] | null;
}

/** Resposta de POST /api/practice/bank/check/: a correcção de um exercício. */
/**
 * Juízo por área da 1.ª correcção: nomes de áreas de gramática e de vocabulário
 * escolhidos pelo servidor, com que o browser compõe as frases do fim. O mesmo
 * formato do resumo de um step de lição (lib/lessonScript.ts).
 */
export interface AreaFeedback {
  /** O que o aluno dominou neste exercício. */
  strong: string[];
  /** O que tem a trabalhar. */
  to_work_on: string[];
}

export interface GradeResult {
  /** Exercício corrigido. */
  exercise_id: number;
  /** "first" é a 1.ª correcção e fica registada; "retry" é a nova tentativa. */
  attempt: "first" | "retry";
  /** Resultado de cada pergunta. */
  results: ItemResult[];
  /** Quantas perguntas ficaram certas. */
  correct_count: number;
  /** Quantas perguntas foram corrigidas. */
  total: number;
  /** Todas as perguntas ficaram certas. */
  all_correct: boolean;
  /** Não sobra nada por tentar: o exercício está fechado. */
  final: boolean;
  /**
   * Juízo por área, só na 1.ª correcção (é essa que diz o que o aluno sabia) e
   * só quando há alguma coisa firme a dizer; null nos outros casos.
   */
  feedback?: AreaFeedback | null;
  /** Definições do exercício; só vêm quando nada fica por tentar. */
  glosses: Record<string, string> | null;
  /** Com um áudio por parte, cada fala traz o índice da parte (`part`). */
  transcript: Array<{ speaker: string; text: string; part?: number }> | null;
  /** gap_verb_box: verbo da caixa de cada item, só no fim do exercício. */
  item_verbs: Record<string, string> | null;
  /** excerpt_order: falante de cada fala de uma conversa, só no fim do exercício. */
  speakers?: Record<string, string> | null;
}

/**
 * Ordem por que os formatos aparecem nas listas do Practice: dos que pedem uma
 * escolha para os que pedem escrita, e os orais no fim. É uma ordem fixa, e não
 * a dos dados, para o aluno encontrar sempre o mesmo formato no mesmo sítio ao
 * passar de uma unidade para a outra. Um formato que falte aqui vai para o fim.
 */
export const BANK_TYPE_ORDER: readonly string[] = [
  "gap_multiple_choice",
  "dialogue_multiple_choice",
  "reading_multiple_choice",
  "reading_open_response",
  "listening_multiple_choice",
  "statement_choice",
  "matching",
  "gap_word_box",
  "gap_verb_box",
  "gap_verb_form",
  "word_insertion",
  "word_formation",
  "gapped_sentences",
  "key_word_transformation",
  "word_order",
  "letter_order",
  "excerpt_order",
  "sentence_correction",
  "guided_writing",
  "spoken_roleplay",
  "spoken_long_turn",
];

/** Chave de tradução do nome de um formato (i18n/dashboard/practice/exercise_types.ts). */
export const bankTypeLabelKey = (exerciseType: string): string => `exerciseType_${exerciseType}`;

/** Tipos com correcção automática que o bloco do Practice mostra. */
export const SUPPORTED_BANK_TYPES = new Set([
  "gap_multiple_choice",
  "dialogue_multiple_choice",
  "reading_multiple_choice",
  "listening_multiple_choice",
  "gap_word_box",
  "gap_verb_box",
  "word_order",
  "letter_order",
  "sentence_correction",
  "excerpt_order",
  "statement_choice",
  "matching",
  "word_insertion",
  "gap_verb_form",
  "guided_writing",
  "spoken_roleplay",
  "key_word_transformation",
  "word_formation",
  "gapped_sentences",
  "spoken_long_turn",
]);

/** Lacuna com palavra-base [[N:BASE]] de um texto de formação de palavras. */
export const BASE_GAP_PATTERN = /\[\[(\d+):([A-Z]+)\]\]/g;

/**
 * Parte um texto de formação de palavras em texto e lacunas
 * ({number, base}), pela ordem.
 */
export function splitBaseGaps(text: string): Array<string | { number: number; base: string }> {
  const parts: Array<string | { number: number; base: string }> = [];
  let last = 0;
  for (const match of text.matchAll(BASE_GAP_PATTERN)) {
    if (match.index! > last) parts.push(text.slice(last, match.index));
    parts.push({ number: Number(match[1]), base: match[2] });
    last = match.index! + match[0].length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return parts;
}

/** Marcador de lacuna [[N]] num texto. */
export const GAP_PATTERN = /\[\[(\d+)\]\]/g;

/** Divide um texto em partes de texto e números de lacuna, pela ordem. */
export function splitGaps(text: string): Array<string | number> {
  const parts: Array<string | number> = [];
  let last = 0;
  for (const match of text.matchAll(GAP_PATTERN)) {
    const index = match.index ?? 0;
    if (index > last) parts.push(text.slice(last, index));
    parts.push(Number(match[1]));
    last = index + match[0].length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return parts;
}

/**
 * Uma resposta que começa por apóstrofo ('m reading, 's) cola à palavra
 * anterior: tira o espaço antes da lacuna.
 */
export function attachesToPreviousWord(answer: string): boolean {
  return answer.startsWith("'") || answer.startsWith("\u2019");
}

/**
 * Respostas com que um exercício começa: no sentence_correction, cada caixa já
 * traz a frase a corrigir (uma frase certa pode ser enviada tal como está).
 */
export function initialAnswers(type: string, content: BankContent): Record<string, string> {
  if (type !== "sentence_correction") return {};
  return Object.fromEntries((content.questions ?? []).map((q) => [String(q.number), q.sentence ?? ""]));
}

/**
 * Palavra montada no letter_order: as letras escolhidas, pela ordem.
 *
 * Com `shape` (a forma da resposta que o servidor envia: "A" maiúscula, "a"
 * minúscula e os outros caracteres tal como são), a palavra sai com as
 * maiúsculas e os espaços certos — "the UK" aparecia como "theuk" dentro da
 * frase. Sem `shape`, ou com menos letras escolhidas do que a forma pede,
 * junta as letras como estão.
 */
export function joinLetters(letters: string[], order: number[], shape?: string): string {
  const chosen = order.map((index) => letters[index]);
  if (!shape) return chosen.join("");

  let next = 0;
  let word = "";
  for (const slot of shape) {
    if (slot === "a" || slot === "A") {
      const letter = chosen[next];
      if (letter === undefined) return chosen.join("");
      word += slot === "A" ? letter.toUpperCase() : letter.toLowerCase();
      next += 1;
    } else {
      word += slot;
    }
  }
  // Letras a mais (a forma não bate certo): fica o que o aluno escolheu.
  return next === chosen.length ? word : chosen.join("");
}

/** Frase montada no word_order: blocos pela ordem, primeira letra maiúscula e pontuação. */
export function joinWordOrder(blocks: string[], punctuation = ""): string {
  const sentence = blocks.join(" ");
  if (!sentence) return "";
  return sentence.charAt(0).toUpperCase() + sentence.slice(1) + punctuation;
}

/** Palavras de uma frase do word_insertion (o texto separado por espaços). */
export function insertionTokens(sentence: string): string[] {
  return sentence.split(/\s+/).filter(Boolean);
}

/**
 * Frase com a palavra inserida antes do token `position` (0 = início; igual ao
 * número de tokens = fim, antes da pontuação final).
 */
export function insertWord(sentence: string, word: string, position: number): string {
  const tokens = insertionTokens(sentence);
  if (position >= tokens.length) {
    const last = tokens[tokens.length - 1] ?? "";
    const match = last.match(/^(.*?)([.?!]+)$/);
    if (match) {
      return [...tokens.slice(0, -1), match[1], word].join(" ") + match[2];
    }
    return [...tokens, word].join(" ");
  }
  return [...tokens.slice(0, position), word, ...tokens.slice(position)].join(" ");
}

/** Números das perguntas ainda sem resposta. */
export function missingAnswers(questions: BankQuestion[], answers: Record<string, string>): number[] {
  return questions
    .map((q) => q.number)
    .filter((n) => !(answers[String(n)] ?? "").trim());
}

/**
 * Pergunta que o aluno ainda pode alterar: antes da 1.ª correcção todas; depois
 * só as que o backend deixa tentar outra vez; no fim nenhuma.
 */
export function isEditable(number: number, result: GradeResult | null): boolean {
  if (!result) return true;
  if (result.final) return false;
  return result.results.some((r) => r.number === number && r.retry_allowed);
}

/** Resultado de uma pergunta, se já houver correcção. */
export function resultFor(number: number, result: GradeResult | null): ItemResult | undefined {
  return result?.results.find((r) => r.number === number);
}

/**
 * As perguntas de uma parte têm todas as mesmas opções (mesmas letras e mesmos
 * textos)? É o caso das partes de correspondência ("match 1–3 with a–c"), que a
 * interface mostra em grelha em vez de repetir as frases em cada pergunta.
 */
export function sameOptions(questions: BankQuestion[]): boolean {
  if (questions.length < 2) return false;
  const first = JSON.stringify(questions[0].options ?? {});
  return questions.every((question) => JSON.stringify(question.options ?? {}) === first);
}

/** Resultado do feedback do writing (services/practice/writing_feedback.py). */
export interface WritingFeedback {
  /** Exercício a que o feedback pertence. */
  exercise_id: number;
  /** Feedback ao primeiro texto ou ao texto reescrito. */
  stage: "first" | "rewrite";
  /** Palavras contadas no texto do aluno. */
  word_count: number;
  /** Comprimento pedido pela tarefa. */
  word_count_target: string;
  /**
   * Tópicos que a tarefa pede. `mentioned` a null é "por decidir": o servidor
   * não conseguiu confirmar nem desmentir, e o ecrã não diz nada — dizer "não
   * encontrado" a quem escreveu o que lhe pediram é pior do que não dizer.
   */
  notes: Array<{ note: string; mentioned: boolean | null }>;
  /** Critérios de avaliação: nome, se foi cumprido e o comentário. */
  criteria: Array<{ name: string; met: boolean; comment: string }>;
  /** Trechos a melhorar: a citação do texto do aluno e o conselho. */
  improvements: Array<{ quote: string; advice: string }>;
  /** Um ponto forte do texto; null quando não foi apontado nenhum. */
  strength: { quote: string; comment: string } | null;
  /** Resposta possível da chave; null enquanto a reescrita não estiver feita. */
  possible_answer: string | null;
  /** O feedback é o de recurso: o modelo não respondeu. */
  model_failed: boolean;
}

/**
 * Palavras de um texto do aluno, com a contagem do backend
 * (services/practice/writing_feedback.py:count_words): letras de qualquer
 * alfabeto (também acentuadas), algarismos, "_", apóstrofos e hífenes.
 */
export function countWords(text: string): number {
  return (text.match(/[\p{L}\p{N}_'\u2019-]+/gu) ?? []).length;
}

/**
 * Palavras contadas como o Cambridge as conta numa key word transformation:
 * as formas contraídas valem **duas** ("I'd" = I + would, "don't" = do + not)
 * e o genitivo vale uma (o `'s` fica sempre a valer uma — é o lado que não
 * penaliza o aluno). Igual a answer_word_count em api/core/word_limit.py: o
 * contador que o aluno vê tem de dizer o mesmo que a correcção do servidor.
 * O countWords normal continua a servir o texto escrito do guided_writing,
 * onde esta regra não se aplica.
 */
export function countExamWords(text: string): number {
  const tokens = text.match(/[\p{L}\p{N}_'\u2019-]+/gu) ?? [];
  return tokens.reduce(
    (total, token) => total + (/(?:n['\u2019]t|['\u2019](?:m|re|ve|ll|d))$/i.test(token) ? 2 : 1),
    0,
  );
}

/**
 * Frases de um texto, contadas como o backend (count_sentences em
 * services/practice/writing_feedback.py): pedaços entre pontos finais, de
 * exclamação, de interrogação ou reticências com pelo menos uma letra ou
 * algarismo.
 */
export function countSentences(text: string): number {
  return text.split(/[.!?\u2026]+/u).filter((part) => /[\p{L}\p{N}_]/u.test(part)).length;
}

/**
 * A lacuna começa uma frase? Sim quando o texto antes dela, na mesma linha,
 * está vazio ou acaba em ponto final, de exclamação, de interrogação ou
 * reticências (ignorando espaços e aspas ou parênteses de abertura).
 */
export function startsSentence(before: string): boolean {
  const trimmed = before.replace(/[\s\u201c"\u2018'(]+$/u, "");
  return trimmed === "" || /[.!?\u2026]$/u.test(trimmed);
}

/**
 * Palavra da caixa como aparece na lacuna: com maiúscula quando a
 * lacuna começa a frase (\"unfortunately\" → \"Unfortunately\"), como na chave
 * do livro. A resposta enviada ao backend é sempre a palavra da caixa.
 */
export function gapDisplayForm(word: string, before: string): string {
  if (!word || !startsSentence(before)) return word;
  return word.charAt(0).toUpperCase() + word.slice(1);
}

/** Segundos em "m:ss" (o relógio-guia e o resumo do long turn). */
export function formatSeconds(seconds: number): string {
  const whole = Math.max(0, Math.round(seconds));
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}

/**
 * Endereço de uma imagem de um exercício: no Practice, na pasta do exercício
 * (media_folder); numa lição (media_folder vazio), o caminho já completo pelo
 * load_lessons, na media das lições.
 */
export function exerciseMediaUrl(exercise: Pick<BankExercise, "media_folder">, file: string): string {
  return exercise.media_folder
    ? `${API_BASE_URL}${PRACTICE_MEDIA_PATH}/${exercise.media_folder}/${file}`
    : `${API_BASE_URL}${LESSON_MEDIA_PATH}/${file}`;
}

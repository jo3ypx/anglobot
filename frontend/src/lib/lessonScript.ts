/**
 * src/lib/lessonScript.ts
 *
 * Tipos e funções puras dos steps de lição com guião (backend
 * services/lesson/script/), sem React. O código conduz, o modelo só fala: o
 * browser desenha os eventos que o servidor devolve (POST
 * /api/lesson/script/) e envia as acções do aluno.
 *
 * Também tem a forma das fichas de conteúdo (services/lesson/script/sheets.py),
 * que os cartões de ensino mostram e o painel de referência do Practice usa.
 */
import type { LessonContext } from "../types";
import type { SupportedLanguage } from "../i18n/language";
import type { BankContent, GradeResult, SpokenSummary, WritingFeedback } from "./practiceBank";

/* ─── Fichas ──────────────────────────────────────────────────────────────── */

/** Palavra (ou célula de tabela) de uma ficha. */
export interface SheetWord {
  /** A palavra ou o conteúdo da célula, tal como se lê. */
  text: string;
  /** Sílabas separadas por "|" ("A|mer|i|can"), com `stress` o índice da acentuada. */
  syllables?: string;
  /** Índice da sílaba acentuada em `syllables`, a contar de 0. */
  stress?: number;
  /** Código ISO da bandeira (FlagIcon). */
  flag?: string;
  /** Clip do livro, relativo à raiz da media das lições. */
  audio?: string;
}

/** Célula de uma ficha: texto simples, ou uma palavra com sílabas, bandeira ou áudio. */
export type SheetCell = string | SheetWord;

/**
 * Um bloco de uma ficha de referência. O campo `type` escolhe a forma do
 * bloco e, com ela, o componente que o desenha.
 */
export type SheetBlock =
  | { type: "text"; text: string }
  | { type: "tip"; text: string }
  | { type: "words"; items: SheetCell[] }
  | { type: "examples"; items: SheetCell[] }
  | { type: "not"; items: Array<{ wrong: string; right: string }> }
  | { type: "dialogue"; lines: Array<{ speaker: string; text: string }> }
  | {
      type: "chat";
      title?: string;
      messages: Array<{ name: string; text: string; time?: string; flag?: string }>;
    }
  | {
      /** Perfis de uma rede social, como no livro: o nome e o texto de cada pessoa. */
      type: "posts";
      title?: string;
      posts: Array<{ name: string; text: string }>;
    }
  | { type: "image"; image: string; alt: string }
  | {
      type: "table";
      columns: string[];
      rows?: SheetCell[][];
      groups?: Array<{ label: string; rows: SheetCell[][] }>;
    };

/**
 * O texto corrido de um conjunto de blocos de ficha — o que se pode ler em voz
 * alta e traduzir no modal do roadmap (a transcrição de um listening, o texto
 * de um reading, uma conversa).
 *
 * Os blocos que são frases: `text`, `examples`, `dialogue`, `chat` e `posts`.
 * Uma tabela ou uma caixa de palavras lida de enfiada não se percebe, e o bloco
 * `words` já tem o botão de TTS em cada palavra.
 */
export function readableText(blocks: SheetBlock[]): string {
  const parts: string[] = [];
  for (const block of blocks) {
    if (block.type === "text") parts.push(block.text);
    // Os `examples` são frases inteiras (os Can do objectives da Introduction,
    // as frases de exemplo de uma ficha), e por isso leem-se e traduzem-se. Um
    // bloco `words` fica de fora: são palavras soltas, cada uma com o seu
    // botão de ouvir.
    else if (block.type === "examples")
      parts.push(block.items.map((item) => (typeof item === "string" ? item : item.text)).join("\n"));
    else if (block.type === "dialogue")
      parts.push(block.lines.map((line) => `${line.speaker}: ${line.text}`).join("\n"));
    else if (block.type === "chat")
      parts.push(block.messages.map((message) => `${message.name}: ${message.text}`).join("\n"));
    else if (block.type === "posts") parts.push(block.posts.map((post) => `${post.name}: ${post.text}`).join("\n"));
  }
  return parts.join("\n\n").trim();
}

/** Uma secção de uma ficha. */
export interface SheetSection {
  /** Identificador da secção; é por ele que um cartão do guião a vai buscar. */
  id: string;
  /** Título da secção. */
  title: string;
  /** Blocos da secção, pela ordem em que se lêem. */
  blocks: SheetBlock[];
}

/** Uma ficha de referência inteira, como o roadmap a mostra. */
export interface ReferenceSheet {
  /** Título da ficha. */
  title: string;
  /** Secções da ficha, pela ordem. */
  sections: SheetSection[];
}

/** A célula como palavra (texto simples vira `{ text }`). */
export function asWord(cell: SheetCell): SheetWord {
  return typeof cell === "string" ? { text: cell } : cell;
}

/** Sílabas de uma palavra, com a acentuada marcada; null sem `syllables`. */
export function stressedSyllables(word: SheetWord): Array<{ text: string; stressed: boolean }> | null {
  if (!word.syllables || word.stress === undefined) return null;
  const syllables = word.syllables.split("|");
  // As sílabas não trazem os espaços nem a pontuação da expressão
  // ("Good|mor|ning" de "Good morning"): repõem-se a partir do texto, como
  // pedaços sem acento, para não aparecer "Goodmorning".
  const pieces: Array<{ text: string; stressed: boolean }> = [];
  let position = 0;
  for (const [index, syllable] of syllables.entries()) {
    let gap = "";
    while (position < word.text.length && word.text.slice(position, position + syllable.length) !== syllable) {
      gap += word.text[position];
      position += 1;
    }
    if (position >= word.text.length) {
      // As sílabas não batem com o texto: mostra-as como vêm.
      return syllables.map((text, i) => ({ text, stressed: i === word.stress }));
    }
    if (gap) pieces.push({ text: gap, stressed: false });
    pieces.push({ text: syllable, stressed: index === word.stress });
    position += syllable.length;
  }
  if (position < word.text.length) pieces.push({ text: word.text.slice(position), stressed: false });
  return pieces;
}

/* ─── Eventos e estado do step ────────────────────────────────────────────── */

/** Uma secção de ficha mostrada dentro da lição, como cartão. */
export interface ScriptCard {
  /** Ficha de onde a secção vem. */
  sheet: string;
  /** Identificador da secção dentro dessa ficha. */
  section_id: string;
  /** Título mostrado no topo do cartão. */
  title: string;
  /** Blocos da secção, pela ordem. */
  blocks: SheetBlock[];
}

/**
 * Um acontecimento do guião, tal como o servidor o envia. O campo `kind`
 * escolhe a forma do evento e, com ela, o componente que o desenha; o `id` é
 * único dentro do step e serve de chave.
 */
export type ScriptEvent =
  | { id: number; kind: "bot"; text: string; aside?: boolean; judgement?: OpenAnswerJudgement }
  | { id: number; kind: "user"; text: string; aside?: boolean }
  | { id: number; kind: "card"; block_id: string; card: ScriptCard; audio: string | null }
  | { id: number; kind: "picture"; image: string; alt: string }
  | {
      id: number;
      kind: "recording";
      block_id: string;
      /** O texto que o aluno lê em voz alta, pelo mesmo botão dos exercícios. */
      reference?: SheetBlock[] | null;
    }
  | {
      id: number;
      kind: "exercise";
      block_id: string;
      exercise_type: string;
      content: BankContent;
      result: { correct: number; total: number } | null;
      /** Leitor por cima das perguntas (relativo à media das lições) e reproduções (0 = sem limite). */
      audio?: string | null;
      plays?: number;
      /** Texto de apoio ao lado das perguntas (blocos de ficha). */
      reference?: SheetBlock[] | null;
      /** Depois da correcção final: as respostas do aluno e a correcção, para o exercício ficar à vista. */
      answers?: Record<string, string> | null;
      grade?: GradeResult | null;
    }
  | {
      id: number;
      kind: "spoken";
      block_id: string;
      exercise_type: string;
      content: BankContent;
      summary: SpokenSummary | null;
    }
  | {
      id: number;
      kind: "writing";
      block_id: string;
      exercise_type: string;
      content: BankContent;
      reference?: SheetBlock[] | null;
      text: string | null;
      feedback: WritingFeedback | null;
    }
  | {
      id: number;
      kind: "open";
      block_id: string;
      answered: boolean;
      /**
       * Respostas curtas escritas no guião, em botões por baixo da caixa:
       * tocar põe o texto no campo, para rever ou enviar. Vêm do guião e não
       * do modelo, para serem as mesmas em todas as sessões. Lista vazia ou
       * ausente quando o guião não as traz.
       */
      suggestions?: string[];
    }
  | { id: number; kind: "moderation"; moderation: ModerationNotice; aside?: boolean }
  | { id: number; kind: "hint"; language: string; english: string; aside?: boolean }
  | { id: number; kind: "summary"; text: string; report: SummaryReport };

/** Aviso de linguagem ofensiva (o texto é da interface: i18n `moderation*`). */
export interface ModerationNotice {
  /** "warning": aviso; "meaning": 1.ª pergunta sobre o significado de um palavrão. */
  kind: "warning" | "meaning" | "blocked";
  /** Avisos até agora e o limite antes do bloqueio (0 = sem bloqueio, nas lições). */
  count: number;
  /** Avisos permitidos antes do bloqueio; 0 nas lições, onde não há bloqueio. */
  limit: number;
  /** Data ISO do fim do bloqueio; só vem com `kind` a "blocked". */
  blocked_until?: string;
}

/**
 * O juízo de uma resposta aberta (engine._judge_open): o que o servidor decidiu
 * sobre a resposta, em dados. As frases escrevem-se no browser
 * (components/chat/lesson/OpenAnswerNote.tsx) — um campo a null é "não se
 * sabe" e não dá linha nenhuma.
 */
export interface OpenAnswerJudgement {
  /** A resposta respondeu à pergunta; null quando o juízo não foi de confiança. */
  answered: "yes" | "partly" | "no" | null;
  /** Deu a razão; null nos momentos que não a pedem. */
  gave_reason: boolean | null;
  /** Tipo do erro de forma, ou null sem erro que valha a pena corrigir. */
  error_type: string | null;
  /** A frase do aluno com esse erro corrigido; anda sempre com `error_type`. */
  fixed: string | null;
}

/** O resumo do fim, escrito pelo servidor (engine.summary_report). */
export interface SummaryReport {
  /** Acertos à primeira e total de perguntas; null num step sem exercícios corrigidos. */
  first_try: { correct: number; total: number } | null;
  /**
   * As secções do step que correram bem e as que ficam a trabalhar
   * (services/lesson/script/engine.py, _areas_by_card): os títulos dos cartões
   * de ficha do próprio step, repartidos pela fracção de acertos à primeira de
   * cada um. Os nomes ficam em inglês, que é como o cartão os mostrou; as
   * frases à volta são escritas pelo StepReport na língua da interface. null
   * sem exercícios corrigidos ou sem nenhuma secção acima nem abaixo dos
   * limiares.
   */
  feedback: { strong: string[]; to_work_on: string[] } | null;
  /** Objectivo do step em inglês, tal como o guião o escreve. */
  objective: string;
  /**
   * O objectivo nas línguas da interface, quando o guião o traz. Sem a língua
   * activa, fica o inglês do `objective` — misturar as duas línguas na mesma
   * frase é o que se quer evitar.
   */
  objective_i18n?: Partial<Record<SupportedLanguage, string>>;
}

/** O que o step está à espera que o aluno faça para avançar. */
export type ScriptWaiting = "card" | "recording" | "exercise" | "open" | "spoken" | "writing";

/** Onde o step está, depois de aplicados os eventos que vieram com ele. */
export interface ScriptState {
  /** O que falta ao aluno fazer; null quando nada trava o step. */
  waiting: ScriptWaiting | null;
  /** Bloco do guião em que o step está; null fora de um bloco. */
  block_id: string | null;
  /** O exercício em curso está fechado: não sobra nada por tentar. */
  exercise_final: boolean;
  /** O step chegou ao fim. */
  done: boolean;
  /** Blocos do guião já passados e blocos que o step tem. */
  progress: { done: number; total: number };
  /** Objectivo do step em inglês, o mesmo que o resumo do fim traz. */
  objective: string;
}

/** O que cada pedido ao guião devolve. */
export interface ScriptResponse {
  /** Eventos novos desde o pedido anterior, pela ordem em que se mostram. */
  events: ScriptEvent[];
  /** Onde o step fica depois destes eventos. */
  state: ScriptState;
}

/**
 * O que o pedido ao guião pede ao servidor. "begin" abre o step e, se ele
 * estiver por concluir, recomeça-o do zero; "start" arranca sem o recomeçar.
 * "continue" avança para o bloco seguinte. "grade", "answer", "message" e
 * "writing" entregam, respectivamente, um exercício, uma resposta aberta, uma
 * mensagem livre e um texto escrito. "spoken_turn" e "spoken_finish" são as
 * falas da parte oral.
 */
export type ScriptAction =
  | "begin"
  | "start"
  | "continue"
  | "grade"
  | "answer"
  | "message"
  | "spoken_turn"
  | "spoken_finish"
  | "writing";

/** Versão do motor que marca um step com guião no conteúdo do step. */
export const SCRIPT_ENGINE = 2;

/** O step actual é um guião do motor novo (o conteúdo traz `engine: 2`). */
export function isScriptContext(context: LessonContext | null | undefined): boolean {
  return !!context && context.engine === SCRIPT_ENGINE;
}

/**
 * Os eventos de uma pergunta livre do aluno (a pergunta, a resposta do bot, o
 * aviso e a pista) vêm marcados `aside`: ficam na conversa ao lado da tarefa
 * (AsideConversation), fora do percurso da lição.
 */
export function isAsideEvent(event: ScriptEvent): boolean {
  return "aside" in event && event.aside === true;
}

/** Pausa antes de mostrar um evento novo (ms): as falas do bot pelo tamanho. */
export function revealDelay(event: ScriptEvent): number {
  if (event.kind === "user") return 0;
  if (event.kind === "bot") return Math.min(500 + event.text.length * 12, 1600);
  return 450;
}

/**
 * O objectivo do step na língua pedida, ou o inglês do guião quando não há
 * tradução. Evita a mistura de línguas em "Agora já consegues: …".
 */
export function objectiveFor(report: SummaryReport, language: SupportedLanguage): string {
  return report.objective_i18n?.[language]?.trim() || report.objective;
}

/** Junta eventos novos aos que já existem, sem repetir ids (resposta repetida, retomar). */
export function mergeEvents(current: ScriptEvent[], incoming: ScriptEvent[]): ScriptEvent[] {
  const byId = new Map(current.map((event) => [event.id, event]));
  for (const event of incoming) byId.set(event.id, event);
  return [...byId.values()].sort((a, b) => a.id - b.id);
}

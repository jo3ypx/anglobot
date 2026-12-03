/**
 * src/lib/speechText.ts
 *
 * Prepara o texto de uma bolha do chat para a leitura em voz alta (lib/tts.ts):
 * tira o que se vê mas não se diz, sem mudar as palavras da mensagem.
 */

// Emojis e os caracteres que os compõem (selector de variação, junção de
// emojis, tons de pele, bandeiras e tecla).
const EMOJI =
  /\p{Extended_Pictographic}|[\u{1F3FB}-\u{1F3FF}]|[\u{1F1E6}-\u{1F1FF}]|\u{FE0F}|\u{200D}|\u{20E3}/gu;

// Rótulos que a formatação das mensagens põe no início de uma linha
// (chatMessageParsing.ts:formatLLMResponse); o conteúdo a seguir fica.
const LINE_LABEL = /^(?:definition|example sentence|example|note)\s*:\s*/gim;

// Link de markdown: fica só o texto.
const MARKDOWN_LINK = /\[([^\]]+)\]\([^)]*\)/g;

// Lacuna de exercício (três ou mais underscores, ou [[N]]): lida como uma pausa.
const GAP = /_{3,}|\[\[\d+\]\]/g;

// Separadores que só se veem: a seta entre a forma de partida e a de chegada
// ("*I am* → **I'm**", "Australia → Australian") e o ponto médio entre dois
// itens da mesma linha ("**this** = one person · **these** = two or more
// people"). Lidos como uma pausa, para a voz não dizer o nome do símbolo.
const VISUAL_SEPARATOR = /[ \t]*[→⇒➔➜←⇐·][ \t]*/g;

// Marcador de lista no início de uma linha ("- ", "* ", "+ ").
const LIST_BULLET = /^\s*[-*+]\s+/gm;

// Linha só com traços, asteriscos ou underscores (separador de markdown).
const RULE_LINE = /^\s*[-*_]{3,}\s*$/gm;

// Símbolos de formatação de markdown.
const MARKDOWN_SYMBOLS = /[*_`~#]/g;

// Nome do falante no início de uma fala de diálogo: em maiúsculas (uma ou mais
// palavras, como "SAM" ou "MARY ANN") ou uma só letra ("A"), seguido de dois
// pontos e do texto. É a convenção dos diálogos das fixtures.
const SPEAKER_LINE = /^([A-Z][A-Z'-]*(?: [A-Z][A-Z'-]*)*):[ \t]+(?=\S)/gm;

/** "JACKIE" → "Jackie", "MARY ANN" → "Mary Ann"; uma letra fica igual. */
function speakerName(name: string): string {
  return name
    .split(" ")
    .map((word) => word.charAt(0) + word.slice(1).toLowerCase())
    .join(" ");
}

// Barra entre duas alternativas ("the UK / Britain", "he/she"): lida como
// "or". Sem isto, a voz dizia "slash" ou saltava a segunda alternativa.
const ALTERNATIVE_SLASH = /(?<=\p{L})[ \t]*\/[ \t]*(?=\p{L})/gu;

// Hífen que não está entre duas letras ou algarismos (os de "follow-up" ficam).
const LOOSE_HYPHEN = /(?<![\p{L}\p{N}])-|-(?![\p{L}\p{N}])/gu;

/**
 * Texto de uma mensagem pronto para o TTS.
 *
 * Tira emojis, os rótulos "Definition:", "Example:", "Example sentence:" e
 * "Note:" no início das linhas, a formatação de markdown (negrito, itálico,
 * títulos, código, separadores e marcadores de lista), o endereço dos links e
 * os hífenes soltos; mantém os hífenes dentro das palavras. As lacunas passam
 * a pausa (vírgula). Numa fala de diálogo ("SAM: Hi!"), o nome do falante é
 * lido primeiro, sem maiúsculas, e seguido de uma pausa ("Sam. Hi!"). A seta
 * e o ponto médio, que separam duas formas ou dois itens na mesma linha,
 * passam também a pausa. Os espaços ficam normalizados e as linhas vazias
 * saem. A barra entre alternativas ("the UK / Britain") é lida como "or".
 *
 * @param text Texto da bolha, em markdown.
 * @returns Texto a ler; vazio se não sobrar nada para dizer.
 */
export function textForSpeech(text: string): string {
  const cleaned = text
    .replace(EMOJI, "")
    .replace(MARKDOWN_LINK, "$1")
    .replace(GAP, ",")
    .replace(VISUAL_SEPARATOR, ", ")
    .replace(RULE_LINE, "")
    .replace(LIST_BULLET, "")
    .replace(MARKDOWN_SYMBOLS, "")
    .replace(LINE_LABEL, "")
    .replace(SPEAKER_LINE, (_match, name: string) => `${speakerName(name)}. `)
    .replace(LOOSE_HYPHEN, " ")
    .replace(ALTERNATIVE_SLASH, " or ");

  return cleaned
    .split("\n")
    .map((line) =>
      line
        .replace(/[ \t]+/g, " ")
        .replace(/ +([,.!?;:])/g, "$1")
        .replace(/,(?:\s*,)+/g, ",")
        .trim()
        .replace(/^[,;:]\s*/, ""),
    )
    .filter((line) => line !== "" && !/^[,.;:]+$/.test(line))
    .join("\n");
}

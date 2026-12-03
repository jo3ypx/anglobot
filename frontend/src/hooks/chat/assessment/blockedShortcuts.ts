/**
 * src/hooks/chat/assessment/blockedShortcuts.ts
 *
 * Atalhos de teclado bloqueados durante uma avaliação, em Windows, Linux e
 * Mac: F12, F5 e os atalhos de recarregar (Ctrl/Cmd+R), das ferramentas de
 * programador, do código-fonte, de guardar, imprimir, copiar, cortar, colar e
 * seleccionar tudo.
 */

/** Teclas bloqueadas sozinhas. */
const BLOCKED_KEYS = new Set(["F12", "F5"]);

/**
 * Combinação bloqueada. `key` é a letra em minúsculas. A tecla principal é
 * Ctrl (Windows e Linux) ou Cmd (Mac); `shift` e `alt` (Option no Mac) têm
 * de coincidir exactamente com o estado dessas teclas.
 */
interface BlockedCombo {
  /** Letra da combinação, em minúsculas. */
  key: string;
  /** Shift tem de estar premido; ausente ou false, tem de estar solto. */
  shift?: boolean;
  /** Alt (Option no Mac) tem de estar premido; ausente ou false, tem de estar solto. */
  alt?: boolean;
}

/**
 * As combinações bloqueadas, todas com Ctrl ou Cmd. Os comentários de cada
 * grupo dizem em que browser e em que sistema é que cada variante existe.
 */
const BLOCKED_COMBOS: BlockedCombo[] = [
  // Ferramentas de programador. Windows e Linux: Ctrl+Shift+I/J/C/K/E.
  // Mac: Cmd+Option+I/J/C/K/E, e Cmd+Shift+C no Chrome.
  ...["i", "j", "c", "k", "e"].flatMap((key) => [
    { key, shift: true },
    { key, alt: true },
  ]),
  // Código-fonte: Ctrl+U e Cmd+U; Cmd+Option+U no Chrome e no Safari.
  { key: "u" },
  { key: "u", alt: true },
  // Recarregar a página (equivalente a F5): Ctrl+R e Cmd+R, com ou sem Shift.
  { key: "r" },
  { key: "r", shift: true },
  // Guardar e imprimir
  { key: "s" },
  { key: "p" },
  // Copiar, cortar, colar e seleccionar tudo
  { key: "c" },
  { key: "x" },
  { key: "v" },
  { key: "a" },
];

/**
 * Letra da tecla premida, em minúsculas. No Mac, com Option, `e.key` é um
 * carácter especial (Option+I dá "ˆ"), por isso usa-se também `e.code`
 * ("KeyI"), que indica a tecla física.
 */
function pressedLetters(e: KeyboardEvent): string[] {
  const letters = [e.key.toLowerCase()];
  const codeMatch = /^Key([A-Z])$/.exec(e.code);
  if (codeMatch) letters.push(codeMatch[1].toLowerCase());
  return letters;
}

/** true quando o evento corresponde a uma das combinações bloqueadas. */
export function isBlockedShortcut(e: KeyboardEvent): boolean {
  if (BLOCKED_KEYS.has(e.key)) return true;
  if (!e.ctrlKey && !e.metaKey) return false;
  const letters = pressedLetters(e);
  return BLOCKED_COMBOS.some(
    (combo) =>
      letters.includes(combo.key) &&
      !!combo.shift === e.shiftKey &&
      !!combo.alt === e.altKey,
  );
}

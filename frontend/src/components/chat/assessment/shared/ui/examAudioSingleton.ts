/**
 * src/components/chat/assessment/shared/ui/examAudioSingleton.ts
 *
 * Estado partilhado pelos `ExamAudioPlayer` montados no exame e no
 * Progress Check:
 * - o leitor de áudio a tocar, para que só um toque de cada vez;
 * - a função que pede confirmação antes de trocar de leitor com um áudio
 *   a tocar, registada pelo ChatInterface.
 *
 * Um módulo não pode reatribuir uma variável `let` importada, por isso o
 * estado é lido e escrito através das funções exportadas.
 */

/** Leitor activo: função que pára o áudio em reprodução, ou null. */
type ActiveExamAudio = { stop: () => void } | null;

/** Leitor de áudio a tocar neste momento. */
let _activeExamAudio: ActiveExamAudio = null;

/** Devolve o leitor de áudio a tocar, ou null. */
export function getActiveExamAudio(): ActiveExamAudio {
  return _activeExamAudio;
}

/** Regista o leitor de áudio a tocar (null quando nenhum toca). */
export function setActiveExamAudio(value: ActiveExamAudio): void {
  _activeExamAudio = value;
}

/**
 * Indica se há um áudio a tocar. O ChatInterface usa-o para avisar antes
 * de mudar de exercício.
 */
export function isExamAudioPlaying(): boolean {
  return _activeExamAudio !== null;
}

/**
 * Esquece o leitor activo sem o parar. Chamado quando começa um módulo
 * (`useAudioPlays.resetAudioPlays`), para que um estado de "áudio a tocar"
 * do módulo anterior não bloqueie a navegação.
 */
export function resetExamAudioState(): void {
  _activeExamAudio = null;
}

/**
 * Função que mostra o modal de confirmação ao trocar de leitor com um áudio
 * a tocar e chama `onConfirm` se o candidato confirmar.
 */
let _requestAudioSwitchConfirm: ((onConfirm: () => void) => void) | null =
  null;

/** Devolve a função de confirmação registada, ou null. */
export function getAudioSwitchConfirmHandler():
  | ((onConfirm: () => void) => void)
  | null {
  return _requestAudioSwitchConfirm;
}

/**
 * Regista (ou remove, com null) a função de confirmação. Chamado pelo
 * ChatInterface num efeito.
 */
export function registerAudioSwitchConfirmHandler(
  handler: ((onConfirm: () => void) => void) | null,
): void {
  _requestAudioSwitchConfirm = handler;
}

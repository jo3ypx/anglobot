/**
 * src/hooks/chat/assessment/assessmentUtils.ts
 *
 * Funções sem estado partilhadas pelos fluxos de avaliação por módulos
 * (exame de nível e Progress Check).
 */

/**
 * Devolve o nome de apresentação de um módulo.
 *
 * @param module Identificador do módulo, como vem do backend
 *   (ex.: "reading_use_of_english").
 * @returns O nome legível (ex.: "Reading & Use of English"), ou o próprio
 *   identificador quando o módulo não é conhecido.
 */
export function getModuleLabel(module: string): string {
  const labels: Record<string, string> = {
    listening: "Listening",
    reading_use_of_english: "Reading & Use of English",
    writing: "Writing",
    speaking: "Speaking",
  };
  return labels[module] ?? module;
}

/**
 * Sai do fullscreen, se estiver activo. Uma recusa do browser é ignorada,
 * para não bloquear a acção que se segue (normalmente, uma navegação).
 */
export async function exitFullscreenIfActive(): Promise<void> {
  if (document.fullscreenElement) {
    try {
      await document.exitFullscreen();
    } catch {
      // O browser recusou sair do fullscreen; quem chama continua.
    }
  }
}

/**
 * Espera um intervalo de tempo. Usado para espaçar as mensagens do bot.
 *
 * @param ms Duração da espera em milissegundos (500 por omissão).
 */
export const delay = (ms = 500) => new Promise<void>((r) => setTimeout(r, ms));

/**
 * Executa um pedido HTTP e repete-o com espera exponencial quando falha
 * por erro de rede (a promessa é rejeitada) ou por erro do servidor (5xx).
 * Respostas abaixo de 500, incluindo 4xx, são devolvidas de imediato,
 * porque repetir o mesmo pedido não muda o resultado.
 *
 * @param doFetch Função que faz o pedido; é chamada uma vez por tentativa.
 * @param maxRetries Número de repetições depois da primeira tentativa
 *   (3 por omissão, ou seja, até 4 tentativas no total).
 * @param baseDelayMs Espera antes da primeira repetição; duplica em cada
 *   repetição seguinte (800, 1600, 3200 ms por omissão).
 * @returns A primeira resposta com estado abaixo de 500.
 * @throws O último erro de rede, ou um `Error` com o estado 5xx, quando
 *   todas as tentativas falham.
 */
export async function fetchWithRetry(
  doFetch: () => Promise<Response>,
  maxRetries = 3,
  baseDelayMs = 800,
): Promise<Response> {
  let lastError: unknown;
  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    try {
      const res = await doFetch();
      if (res.status < 500) return res;
      lastError = new Error(`Server error: ${res.status}`);
    } catch (err) {
      lastError = err;
    }
    if (attempt < maxRetries) {
      await new Promise((resolve) =>
        setTimeout(resolve, baseDelayMs * 2 ** attempt),
      );
    }
  }
  throw lastError;
}

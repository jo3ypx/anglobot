/**
 * src/lib/speechVoice.ts
 *
 * A voz com que as fichas de conteúdo (ReferenceSheetSection) lêem as palavras
 * em voz alta com o TTS (lib/tts.ts: Piper e, se falhar, a voz do browser).
 * As lições usam o TTS: uma palavra sem `audio` tem na
 * mesma botão de ouvir.
 *
 * Quem desenha uma ficha dá a voz com o Provider: numa lição, a voz do bot
 * escolhida pelo aluno; fora do chat (modal "Conteúdo da lição" do roadmap),
 * a primeira voz da variante (defaultVoice). Sem Provider, não há botão.
 *
 * Uso:
 *   <SpeechVoiceContext.Provider value={botVoice ?? defaultVoice(variant)}>
 *     <ReferenceSheetSection … />
 *   </SpeechVoiceContext.Provider>
 */
import { createContext } from "react";
import { BOT_VOICES } from "./botVoices";

/**
 * O identificador da voz a usar nas fichas desenhadas abaixo. `null` (o valor
 * por omissão, sem Provider) esconde o botão de ouvir.
 */
export const SpeechVoiceContext = createContext<string | null>(null);

/** A primeira voz da variante ("en-GB-male-1" / "en-US-male-1"). */
export function defaultVoice(variant: string): string {
  return BOT_VOICES[variant === "US" ? "US" : "UK"][0].id;
}

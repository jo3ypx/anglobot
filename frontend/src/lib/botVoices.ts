/**
 * src/lib/botVoices.ts
 *
 * Vozes do AngloBot (Piper) por variante do inglês, usadas no onboarding, na
 * troca de variante e nas definições do perfil. O `id` é o valor enviado ao
 * backend.
 */

/** Uma voz: id Piper, número mostrado ("Voice 1".."Voice 4") e género. */
export interface BotVoice {
  /** Identificador da voz no Piper, e o valor enviado ao backend. */
  id: string;
  /** Número mostrado ao aluno: 1 a 4 dentro da variante. */
  number: number;
  /** Género da voz, usado na descrição ("UK · Male"). */
  gender: "male" | "female";
}

/**
 * As quatro vozes de cada variante, pela ordem em que aparecem na escolha:
 * duas masculinas e duas femininas. A primeira de cada lista é a voz por
 * omissão (lib/speechVoice.ts:defaultVoice).
 */
export const BOT_VOICES: Record<"UK" | "US", BotVoice[]> = {
  UK: [
    { id: "en-GB-male-1", number: 1, gender: "male" },
    { id: "en-GB-male-2", number: 2, gender: "male" },
    { id: "en-GB-female-1", number: 3, gender: "female" },
    { id: "en-GB-female-2", number: 4, gender: "female" },
  ],
  US: [
    { id: "en-US-male-1", number: 1, gender: "male" },
    { id: "en-US-male-2", number: 2, gender: "male" },
    { id: "en-US-female-1", number: 3, gender: "female" },
    { id: "en-US-female-2", number: 4, gender: "female" },
  ],
};

/**
 * Nome e descrição de uma voz na língua da interface (ex.: "Voice 1" e
 * "UK · Male").
 */
export function botVoiceLabels(
  voice: BotVoice,
  variant: "UK" | "US",
  t: (key: string) => string,
): { name: string; description: string } {
  return {
    name: t("voiceNumberLabel").replace("{number}", String(voice.number)),
    description: `${variant} · ${t(voice.gender === "male" ? "voiceMale" : "voiceFemale")}`,
  };
}

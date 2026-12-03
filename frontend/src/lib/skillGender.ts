/**
 * src/lib/skillGender.ts
 *
 * Género gramatical dos nomes das competências e dos steps
 * (i18n/common/skills.ts), para as frases que concordam com eles:
 * "Introdução concluída" e não "Introdução concluído".
 *
 * Fica aqui e não em `i18n/` porque não é uma tabela de traduções — as chaves
 * são as mesmas dos nomes, e um objecto com essas chaves dentro de uma área do
 * i18n seria lido como uma segunda definição delas.
 */

/**
 * Género de cada nome de `skillNameTranslations`. É o mesmo nas três línguas
 * que concordam — português de Portugal, do Brasil e espanhol — porque os
 * nomes são cognatos: Leitura/Lectura e Escrita/Escritura femininos,
 * Vocabulário/Vocabulario masculino. O inglês ignora-o.
 */
export const skillNameGender: Record<string, "f" | "m"> = {
  grammar: "f",
  lessonIntro: "f",
  listening: "f",
  progressCheck: "f",
  reading: "f",
  readingUseOfEnglish: "f",
  speaking: "f",
  vocabulary: "m",
  writing: "f",
  levelExamSuffix: "m",
};

/**
 * Chave da forma que concorda com o nome do step.
 *
 * As frases que falam de um step têm duas chaves: a masculina, com o nome
 * base, e a feminina, com o sufixo `Feminine`. Um nome desconhecido ou sem
 * género registado usa a masculina, que é a forma não marcada.
 *
 * @param baseKey  Chave da forma masculina (ex.: "stepStatusCompleted").
 * @param labelKey Chave do nome do step (ex.: "lessonIntro").
 */
export function agreeingKey(baseKey: string, labelKey: string | null | undefined): string {
  return labelKey && skillNameGender[labelKey] === "f" ? `${baseKey}Feminine` : baseKey;
}

/**
 * src/i18n/common/reference_sheet.ts
 *
 * A ficha de estudo partilhada: as marcas de certo e errado, a dica, a
 * sílaba tónica, o botão de ouvir e o botão de guardar a secção
 * (ReferenceSheetSection.tsx e SaveSectionButton.tsx, ambos em
 * components/common/reference/). Aparecem na lição do chat, no Practice
 * e no conteúdo de um step no roadmap.
 */
import type { SupportedLanguage } from "../language";

/** Textos da ficha de estudo: marcas de certo e errado, dica, sílaba tónica e botões. */
export const referenceSheetTranslations: Record<string, Record<SupportedLanguage, string>> = {
  saveSection: {
    "en-GB": "Save",
    "en-US": "Save",
    "pt-PT": "Guardar",
    "pt-BR": "Salvar",
    es: "Guardar",
  },
  sectionSaved: {
    "en-GB": "Saved",
    "en-US": "Saved",
    "pt-PT": "Guardada",
    "pt-BR": "Salva",
    es: "Guardada",
  },
  sheetAudioFailed: {
    "en-GB": "The audio didn't play",
    "en-US": "The audio didn't play",
    "pt-PT": "O áudio não tocou",
    "pt-BR": "O áudio não tocou",
    es: "El audio no se reprodujo",
  },
  sheetListen: {
    "en-GB": "Listen: {word}",
    "en-US": "Listen: {word}",
    "pt-PT": "Ouvir: {word}",
    "pt-BR": "Ouvir: {word}",
    es: "Escuchar: {word}",
  },
  sheetRight: {
    "en-GB": "Right",
    "en-US": "Right",
    "pt-PT": "Certo",
    "pt-BR": "Certo",
    es: "Correcto",
  },
  sheetStress: {
    "en-GB": "stress on {syllable}",
    "en-US": "stress on {syllable}",
    "pt-PT": "acento em {syllable}",
    "pt-BR": "acento em {syllable}",
    es: "acento en {syllable}",
  },
  sheetTip: {
    "en-GB": "Tip",
    "en-US": "Tip",
    "pt-PT": "Dica",
    "pt-BR": "Dica",
    es: "Consejo",
  },
  sheetWrong: {
    "en-GB": "Wrong",
    "en-US": "Wrong",
    "pt-PT": "Errado",
    "pt-BR": "Errado",
    es: "Incorrecto",
  },
};

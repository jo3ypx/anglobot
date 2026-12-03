/**
 * src/i18n/dashboard/profile/settings/language.ts
 *
 * As duas secções de língua das definições do perfil: a língua da interface
 * (`uiLanguage`) e a língua materna (`nativeLanguageSetting`). São escolhas
 * independentes — a primeira decide o idioma dos ecrãs, a segunda o destino do
 * botão *Translate* das mensagens do AngloBot.
 */
import type { SupportedLanguage } from "../../../language";

/** O título da secção e o título e corpo do modal que confirma a gravação. */
export const settingsLanguageTranslations: Record<string, Record<SupportedLanguage, string>> = {
  uiLanguage: {
    "en-GB": "Change interface language",
    "en-US": "Change interface language",
    "pt-PT": "Alterar a língua da interface",
    "pt-BR": "Mudar idioma da interface",
    es: "Cambiar el idioma de la interfaz",
  },
  uiLanguageHint: {
    "en-GB": "The language the app is shown in",
    "en-US": "The language the app is shown in",
    "pt-PT": "A língua em que a aplicação é apresentada",
    "pt-BR": "O idioma em que o aplicativo é exibido",
    es: "El idioma en el que se muestra la aplicación",
  },
  nativeLanguageSetting: {
    "en-GB": "Change your native language",
    "en-US": "Change your native language",
    "pt-PT": "Alterar a tua língua materna",
    "pt-BR": "Alterar o seu idioma nativo",
    es: "Cambiar tu lengua materna",
  },
  nativeLanguageHint: {
    "en-GB": "AngloBot messages are translated into this language",
    "en-US": "AngloBot messages are translated into this language",
    "pt-PT": "As mensagens do AngloBot são traduzidas para esta língua",
    "pt-BR": "As mensagens do AngloBot são traduzidas para este idioma",
    es: "Los mensajes de AngloBot se traducen a este idioma",
  },
  languageSavedModalTitle: {
    "en-GB": "Language updated",
    "en-US": "Language updated",
    "pt-PT": "Língua atualizada",
    "pt-BR": "Idioma atualizado",
    es: "Idioma actualizado",
  },
  languageSavedModalBody: {
    "en-GB": "Your language choice was saved successfully",
    "en-US": "Your language choice was saved successfully",
    "pt-PT": "A tua escolha de língua foi guardada com sucesso",
    "pt-BR": "Sua escolha de idioma foi salva com sucesso",
    es: "Tu elección de idioma se ha guardado correctamente",
  },
};

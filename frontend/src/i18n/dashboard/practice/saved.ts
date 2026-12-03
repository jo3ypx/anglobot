/**
 * src/i18n/dashboard/practice/saved.ts
 *
 * O cartão *Guardados* do Practice: a lista, os filtros, o botão de guardar
 * uma secção e os avisos.
 */
import type { SupportedLanguage } from "../../language";

/** Textos do cartão *Guardados* do Practice: lista, filtros, botão de guardar e avisos. */
export const practiceSavedTranslations: Record<string, Record<SupportedLanguage, string>> = {
  saved: {
    "en-GB": "Saved!",
    "en-US": "Saved!",
    "pt-PT": "Guardado!",
    "pt-BR": "Salvo!",
    es: "¡Guardado!",
  },
  savedCardDesc: {
    "en-GB": "Your saved words and study sections, in one place",
    "en-US": "Your saved words and study sections, in one place",
    "pt-PT": "As palavras e as secções de estudo que guardaste, num só sítio",
    "pt-BR": "As palavras e as seções de estudo que você salvou, num só lugar",
    es: "Las palabras y las secciones de estudio que guardaste, en un solo sitio",
  },
  savedEmptyBody: {
    "en-GB": "Use “Save” on the study sections in the lessons, in “Study material” and in a step's content on the roadmap, and on the “Word of the Day”",
    "en-US": "Use “Save” on the study sections in the lessons, in “Study material” and in a step's content on the roadmap, and on the “Word of the Day”",
    "pt-PT": "Usa o “Guardar” nas secções de estudo das lições, no “Material de estudo” e no conteúdo de um passo no percurso, e na “Palavra do dia”",
    "pt-BR": "Use o “Salvar” nas seções de estudo das lições, no “Material de estudo” e no conteúdo de um passo no percurso, e na “Palavra do dia”",
    es: "Usa “Guardar” en las secciones de estudio de las lecciones, en el “Material de estudio” y en el contenido de un paso en el camino, y en la “Palabra del dia”",
  },
  savedEmptyTitle: {
    "en-GB": "Nothing saved yet",
    "en-US": "Nothing saved yet",
    "pt-PT": "Ainda não guardaste nada",
    "pt-BR": "Você ainda não salvou nada",
    es: "Aún no has guardado nada",
  },
  savedFilterWords: {
    "en-GB": "Words",
    "en-US": "Words",
    "pt-PT": "Palavras",
    "pt-BR": "Palavras",
    es: "Palabras",
  },
  savedFiltersLabel: {
    "en-GB": "Show",
    "en-US": "Show",
    "pt-PT": "Mostrar",
    "pt-BR": "Mostrar",
    es: "Mostrar",
  },
  savedLoadFailed: {
    "en-GB": "Some of your saved items could not be loaded. Try again later",
    "en-US": "Some of your saved items could not be loaded. Try again later",
    "pt-PT": "Não foi possível carregar tudo o que guardaste. Tenta mais tarde",
    "pt-BR": "Não foi possível carregar tudo o que você salvou. Tente mais tarde",
    es: "No se pudo cargar todo lo que guardaste. Inténtalo más tarde",
  },
  savedSectionRemoveFailed: {
    "en-GB": "The section could not be removed. Try again",
    "en-US": "The section could not be removed. Try again",
    "pt-PT": "Não foi possível retirar a secção. Tenta de novo",
    "pt-BR": "Não foi possível remover a seção. Tente de novo",
    es: "No se pudo quitar la sección. Inténtalo de nuevo",
  },
  savedSectionRemoved: {
    "en-GB": "Section removed from your saved items",
    "en-US": "Section removed from your saved items",
    "pt-PT": "Secção retirada dos guardados",
    "pt-BR": "Seção removida dos salvos",
    es: "Sección quitada de guardados",
  },
  savedSectionSaveFailed: {
    "en-GB": "The section could not be saved. Try again",
    "en-US": "The section could not be saved. Try again",
    "pt-PT": "Não foi possível guardar a secção. Tenta de novo",
    "pt-BR": "Não foi possível salvar a seção. Tente de novo",
    es: "No se pudo guardar la sección. Inténtalo de nuevo",
  },
  savedWordRemoved: {
    "en-GB": "Word removed from your saved items",
    "en-US": "Word removed from your saved items",
    "pt-PT": "Palavra retirada dos guardados",
    "pt-BR": "Palavra removida dos salvos",
    es: "Palabra quitada de guardados",
  },
  savedLevelCount: {
    "en-GB": "{count} saved",
    "en-US": "{count} saved",
    "pt-PT": "{count} guardadas",
    "pt-BR": "{count} salvas",
    es: "{count} guardadas",
  },
  viewSavedCount: {
    "en-GB": "View saved ({count})",
    "en-US": "View saved ({count})",
    "pt-PT": "Ver guardados ({count})",
    "pt-BR": "Ver salvos ({count})",
    es: "Ver guardados ({count})",
  },
};

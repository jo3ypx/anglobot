/**
 * src/i18n/dashboard/sidebar/shared.ts
 *
 * Textos que mais do que um ficheiro da sidebar mostra: os rótulos do menu em
 * ecrã pequeno e os nomes e estados das duas variantes do inglês.
 */
import type { SupportedLanguage } from "../../language";

/** Rótulos do menu da sidebar e nomes e estados das variantes do inglês. */
export const sidebarSharedTranslations: Record<
  string,
  Record<SupportedLanguage, string>
> = {
  // A barra lateral: o menu em ecrã pequeno e os botões das variantes.
  goToLessons: {
    "en-GB": "Go to Lessons",
    "en-US": "Go to Lessons",
    "pt-PT": "Ir para as Lições",
    "pt-BR": "Ir para as Lições",
    es: "Ir a las Lecciones",
  },
  closeMenu: {
    "en-GB": "Close menu",
    "en-US": "Close menu",
    "pt-PT": "Fechar o menu",
    "pt-BR": "Fechar o menu",
    es: "Cerrar el menú",
  },
  mainMenu: {
    "en-GB": "Main menu",
    "en-US": "Main menu",
    "pt-PT": "Menu principal",
    "pt-BR": "Menu principal",
    es: "Menú principal",
  },
  openMenu: {
    "en-GB": "Open menu",
    "en-US": "Open menu",
    "pt-PT": "Abrir o menu",
    "pt-BR": "Abrir o menu",
    es: "Abrir el menú",
  },
  variantActive: {
    "en-GB": "active",
    "en-US": "active",
    "pt-PT": "ativo",
    "pt-BR": "ativo",
    es: "activo",
  },
  variantNameUK: {
    "en-GB": "British English",
    "en-US": "British English",
    "pt-PT": "Inglês britânico",
    "pt-BR": "Inglês britânico",
    es: "Inglés británico",
  },
  variantNameUS: {
    "en-GB": "American English",
    "en-US": "American English",
    "pt-PT": "Inglês americano",
    "pt-BR": "Inglês americano",
    es: "Inglés americano",
  },
  variantStarted: {
    "en-GB": "started",
    "en-US": "started",
    "pt-PT": "começado",
    "pt-BR": "começado",
    es: "empezado",
  },
};

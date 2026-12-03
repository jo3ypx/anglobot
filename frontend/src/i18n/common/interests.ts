/**
 * src/i18n/common/interests.ts
 *
 * Os nomes dos interesses do aluno. Escolhem-se no onboarding e voltam a
 * aparecer no perfil; o lib/interestLabels.ts é a tabela que liga o
 * código do backend à chave.
 */
import type { SupportedLanguage } from "../language";

/** Chave de tradução → texto em cada língua da interface. */
export const interestTranslations: Record<string, Record<SupportedLanguage, string>> = {
  interestAnimals: {
    "en-GB": "Animals",
    "en-US": "Animals",
    "pt-PT": "Animais",
    "pt-BR": "Animais",
    es: "Animales",
  },
  interestBooks: {
    "en-GB": "Books",
    "en-US": "Books",
    "pt-PT": "Livros",
    "pt-BR": "Livros",
    es: "Libros",
  },
  interestEntertainment: {
    "en-GB": "Entertainment",
    "en-US": "Entertainment",
    "pt-PT": "Entretenimento",
    "pt-BR": "Entretenimento",
    es: "Entretenimiento",
  },
  interestFood: {
    "en-GB": "Food",
    "en-US": "Food",
    "pt-PT": "Comida",
    "pt-BR": "Comida",
    es: "Comida",
  },
  interestGaming: {
    "en-GB": "Gaming",
    "en-US": "Gaming",
    "pt-PT": "Videojogos",
    "pt-BR": "Games",
    es: "Videojuegos",
  },
  interestMusic: {
    "en-GB": "Music",
    "en-US": "Music",
    "pt-PT": "Música",
    "pt-BR": "Música",
    es: "Música",
  },
  interestTech: {
    "en-GB": "Technology",
    "en-US": "Technology",
    "pt-PT": "Tecnologia",
    "pt-BR": "Tecnologia",
    es: "Tecnología",
  },
  interestTravels: {
    "en-GB": "Travels",
    "en-US": "Travels",
    "pt-PT": "Viagens",
    "pt-BR": "Viagens",
    es: "Viajes",
  },
};

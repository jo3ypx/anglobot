/**
 * src/i18n/common/page_titles.ts
 *
 * O título do separador de cada página ("<página> — AngloBot"), escrito por
 * components/common/DocumentTitle.tsx. As páginas com nome já
 * traduzido noutro sítio (o roadmap, o Practice, o perfil, os cartões, os
 * steps) usam essas chaves.
 */
import type { SupportedLanguage } from "../language";

/** Títulos do separador do browser, um por página. */
export const pageTitleTranslations: Record<string, Record<SupportedLanguage, string>> = {
  pageTitleLogin: {
    "en-GB": "Log in",
    "en-US": "Log in",
    "pt-PT": "Entrar",
    "pt-BR": "Entrar",
    es: "Iniciar sesión",
  },
  pageTitleRegister: {
    "en-GB": "Create account",
    "en-US": "Create account",
    "pt-PT": "Criar conta",
    "pt-BR": "Criar conta",
    es: "Crear cuenta",
  },
  pageTitlePasswordRecovery: {
    "en-GB": "Password recovery",
    "en-US": "Password recovery",
    "pt-PT": "Recuperar a palavra-passe",
    "pt-BR": "Recuperar a senha",
    es: "Recuperar la contraseña",
  },
  pageTitleEmailVerify: {
    "en-GB": "Email verification",
    "en-US": "Email verification",
    "pt-PT": "Verificar endereço de e-mail",
    "pt-BR": "Verificar endereço de e-mail",
    es: "Verificación del correo electrónico",
  },
  pageTitleOnboarding: {
    "en-GB": "Getting started",
    "en-US": "Getting started",
    "pt-PT": "Primeiros passos",
    "pt-BR": "Primeiros passos",
    es: "Primeros pasos",
  },
  pageTitlePlacement: {
    "en-GB": "Placement test",
    "en-US": "Placement test",
    "pt-PT": "Teste de proficiência inicial",
    "pt-BR": "Teste de nivelamento",
    es: "Prueba de nivel",
  },
  pageTitleProgressCheck: {
    "en-GB": "Progress check",
    "en-US": "Progress check",
    "pt-PT": "Progress check",
    "pt-BR": "Progress check",
    es: "Progress check",
  },
  pageTitleLevelExam: {
    "en-GB": "Level exam {level}",
    "en-US": "Level exam {level}",
    "pt-PT": "Exame de nível {level}",
    "pt-BR": "Exame de nível {level}",
    es: "Examen de nivel {level}",
  },
  pageTitlePracticeExercises: {
    "en-GB": "Exercises",
    "en-US": "Exercises",
    "pt-PT": "Exercícios",
    "pt-BR": "Exercícios",
    es: "Ejercicios",
  },
  pageTitleFreeTalk: {
    "en-GB": "Free talk",
    "en-US": "Free talk",
    "pt-PT": "Conversa livre",
    "pt-BR": "Conversa livre",
    es: "Conversación libre",
  },
  skipToContent: {
    "en-GB": "Skip to content",
    "en-US": "Skip to content",
    "pt-PT": "Saltar para o conteúdo",
    "pt-BR": "Pular para o conteúdo",
    es: "Saltar al contenido",
  },
  practice: {
    "en-GB": "Practice",
    "en-US": "Practice",
    "pt-PT": "Prática",
    "pt-BR": "Prática",
    es: "Práctica",
  },
  profile: {
    "en-GB": "Profile",
    "en-US": "Profile",
    "pt-PT": "Perfil",
    "pt-BR": "Perfil",
    es: "Perfil",
  },
  lessons: {
    "en-GB": "Lessons",
    "en-US": "Lessons",
    "pt-PT": "Lições",
    "pt-BR": "Lições",
    es: "Lecciones",
  },
  myGrammar: {
    "en-GB": "My grammar",
    "en-US": "My grammar",
    "pt-PT": "A minha gramática",
    "pt-BR": "Minha gramática",
    es: "Mi gramática",
  },
  myListening: {
    "en-GB": "My listening",
    "en-US": "My listening",
    "pt-PT": "A minha compreensão oral",
    "pt-BR": "Minha compreensão oral",
    es: "Mi comprensión auditiva",
  },
  myReading: {
    "en-GB": "My reading",
    "en-US": "My reading",
    "pt-PT": "A minha leitura",
    "pt-BR": "Minha leitura",
    es: "Mis lecturas",
  },
  mySpeaking: {
    "en-GB": "My speaking",
    "en-US": "My speaking",
    "pt-PT": "A minha expressão oral",
    "pt-BR": "Minha expressão oral",
    es: "Mi expresión oral",
  },
  myVocabulary: {
    "en-GB": "My vocabulary",
    "en-US": "My vocabulary",
    "pt-PT": "O meu vocabulário",
    "pt-BR": "O meu vocabulário",
    es: "Mi vocabulario",
  },
  myWriting: {
    "en-GB": "My writing",
    "en-US": "My writing",
    "pt-PT": "A minha escrita",
    "pt-BR": "Minha escrita",
    es: "Mis escritos",
  },
  savedCardTitle: {
    "en-GB": "Saved",
    "en-US": "Saved",
    "pt-PT": "Guardados",
    "pt-BR": "Salvos",
    es: "Guardados",
  },
  suggestedForYou: {
    "en-GB": "Suggested for you",
    "en-US": "Suggested for you",
    "pt-PT": "Sugerido para ti",
    "pt-BR": "Sugerido para você",
    es: "Sugerido para ti",
  },
  wordOfTheDay: {
    "en-GB": "Word of the day",
    "en-US": "Word of the day",
    "pt-PT": "Palavra do dia",
    "pt-BR": "Palavra do dia",
    es: "Palabra del día",
  },
};

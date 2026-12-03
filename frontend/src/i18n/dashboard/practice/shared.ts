/**
 * src/i18n/dashboard/practice/shared.ts
 *
 * Textos partilhados do Practice: os da página de cada skill
 * (PracticeSkill.tsx) e os que várias páginas do Practice usam.
 */
import type { SupportedLanguage } from "../../language";

/** Textos da página de cada competência e os que várias páginas do Practice repetem. */
export const practiceSharedTranslations: Record<
  string,
  Record<SupportedLanguage, string>
> = {
  practiceBackToHub: {
    "en-GB": "Back to practice",
    "en-US": "Back to practice",
    "pt-PT": "Voltar à prática",
    "pt-BR": "Voltar à prática",
    es: "Volver a la práctica",
  },
  practiceSkillFailed: {
    "en-GB": "The exercises didn't load. Go back and try again",
    "en-US": "The exercises didn't load. Go back and try again",
    "pt-PT": "Os exercícios não carregaram. Volta atrás e tenta outra vez",
    "pt-BR": "Os exercícios não carregaram. Volte e tente outra vez",
    es: "Los ejercicios no se cargaron. Vuelve e inténtalo otra vez",
  },
  practiceSkillEmpty: {
    "en-GB": "There are no exercises here yet. Finish this part of a lesson to unlock them",
    "en-US": "There are no exercises here yet. Finish this part of a lesson to unlock them",
    "pt-PT": "Ainda não há exercícios aqui. Termina esta parte de uma lição para os desbloqueares",
    "pt-BR": "Ainda não há exercícios aqui. Termine esta parte de uma lição para desbloqueá-los",
    es: "Todavía no hay ejercicios aquí. Termina esta parte de una lección para desbloquearlos",
  },
  practiceSkillProgress: {
    "en-GB": "{done} of {total} done",
    "en-US": "{done} of {total} done",
    "pt-PT": "{done} de {total} feitos",
    "pt-BR": "{done} de {total} feitos",
    es: "{done} de {total} hechos",
  },
  practiceSkillDone: {
    "en-GB": "Done",
    "en-US": "Done",
    "pt-PT": "Feito",
    "pt-BR": "Feito",
    es: "Hecho",
  },
  practiceSkillNew: {
    "en-GB": "New",
    "en-US": "New",
    "pt-PT": "Novo",
    "pt-BR": "Novo",
    es: "Nuevo",
  },
  practicePageEntering: {
    "en-GB": "Opening {card}...",
    "en-US": "Opening {card}...",
    "pt-PT": "A abrir {card}...",
    "pt-BR": "Abrindo {card}...",
    es: "Abriendo {card}...",
  },
  practicePageLeaving: {
    "en-GB": "Leaving {card}...",
    "en-US": "Leaving {card}...",
    "pt-PT": "A sair de {card}...",
    "pt-BR": "Saindo de {card}...",
    es: "Saliendo de {card}...",
  },
  studySheetEmpty: {
    "en-GB": "You'll find the theory here once you finish the lesson for this skill",
    "en-US": "You'll find the theory here once you finish the lesson for this skill",
    "pt-PT": "A matéria aparece aqui quando acabares a lição desta competência",
    "pt-BR": "A matéria aparece aqui quando você terminar a lição desta competência",
    es: "La teoría aparece aquí cuando termines la lección de esta competencia",
  },
  studySheetFailed: {
    "en-GB": "Could not load the study material",
    "en-US": "Could not load the study material",
    "pt-PT": "Não foi possível carregar o material de estudo",
    "pt-BR": "Não foi possível carregar o material de estudo",
    es: "No se pudo cargar el material de estudio",
  },
  studySheetLoading: {
    "en-GB": "Opening your study material...",
    "en-US": "Opening your study material...",
    "pt-PT": "A abrir o teu material de estudo...",
    "pt-BR": "Abrindo seu material de estudo...",
    es: "Abriendo tu material de estudio...",
  },
};

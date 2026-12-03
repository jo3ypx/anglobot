/**
 * src/i18n/chat/lesson/lesson.ts
 *
 * Lição em curso: barra dos steps, áudio, gravação do step e modal de
 * conclusão do step.
 */
import type { SupportedLanguage } from "../../language";

/** Textos da lição em curso: barra dos steps, áudio, gravação e modal de conclusão. */
export const lessonTranslations: Record<string, Record<SupportedLanguage, string>> = {
  unitSteps: {
    "en-GB": "Unit steps",
    "en-US": "Unit steps",
    "pt-PT": "Passos da unidade",
    "pt-BR": "Passos da unidade",
    es: "Pasos de la unidad",
  },
  loadingLessonContent: {
    "en-GB": "Loading lesson content...",
    "en-US": "Loading lesson content...",
    "pt-PT": "A carregar conteúdo da lição...",
    "pt-BR": "Carregando conteúdo da lição...",
    es: "Cargando contenido de la lección...",
  },
  recordYourself: {
    "en-GB": "Record yourself",
    "en-US": "Record yourself",
    "pt-PT": "Grava-te a ler",
    "pt-BR": "Grave-se lendo",
    es: "Grábate leyendo",
  },
  stopRecording: {
    "en-GB": "Stop",
    "en-US": "Stop",
    "pt-PT": "Parar",
    "pt-BR": "Parar",
    es: "Detener",
  },
  recordingSaveFailed: {
    "en-GB": "Failed to save recording",
    "en-US": "Failed to save recording",
    "pt-PT": "Não foi possível guardar a gravação",
    "pt-BR": "Não foi possível salvar a gravação",
    es: "No se pudo guardar la grabación",
  },
  recordingMicDenied: {
    "en-GB": "Microphone permission denied",
    "en-US": "Microphone permission denied",
    "pt-PT": "Permissão do microfone recusada",
    "pt-BR": "Permissão do microfone negada",
    es: "Permiso del micrófono denegado",
  },
  recordingMicNotFound: {
    "en-GB": "No microphone found",
    "en-US": "No microphone found",
    "pt-PT": "Nenhum microfone encontrado",
    "pt-BR": "Nenhum microfone encontrado",
    es: "No se encontró ningún micrófono",
  },
  recordingStartFailed: {
    "en-GB": "Could not start recording",
    "en-US": "Could not start recording",
    "pt-PT": "Não foi possível começar a gravar",
    "pt-BR": "Não foi possível começar a gravar",
    es: "No se pudo empezar a grabar",
  },
  recordingPlayFailed: {
    "en-GB": "Could not play recording",
    "en-US": "Could not play recording",
    "pt-PT": "Não foi possível reproduzir a gravação",
    "pt-BR": "Não foi possível reproduzir a gravação",
    es: "No se pudo reproducir la grabación",
  },
  recordingDeleteFailed: {
    "en-GB": "Could not delete recording",
    "en-US": "Could not delete recording",
    "pt-PT": "Não foi possível apagar a gravação",
    "pt-BR": "Não foi possível excluir a gravação",
    es: "No se pudo eliminar la grabación",
  },
  recordingTooShort: {
    "en-GB": "The recording was too short. Try again",
    "en-US": "The recording was too short. Try again",
    "pt-PT": "A gravação ficou demasiado curta. Tenta novamente",
    "pt-BR": "A gravação ficou curta demais. Tente novamente",
    es: "La grabación es demasiado corta. Inténtalo de nuevo",
  },
  stepStatusCompleted: {
    "en-GB": "completed",
    "en-US": "completed",
    "pt-PT": "concluído",
    "pt-BR": "concluído",
    es: "completado",
  },
  stepStatusCompletedFeminine: {
    "en-GB": "completed",
    "en-US": "completed",
    "pt-PT": "concluída",
    "pt-BR": "concluída",
    es: "completada",
  },
  stepStatusCurrent: {
    "en-GB": "current step",
    "en-US": "current step",
    "pt-PT": "passo atual",
    "pt-BR": "passo atual",
    es: "paso actual",
  },
  stepStatusLocked: {
    "en-GB": "locked",
    "en-US": "locked",
    "pt-PT": "bloqueado",
    "pt-BR": "bloqueado",
    es: "bloqueado",
  },
  stepStatusLockedFeminine: {
    "en-GB": "locked",
    "en-US": "locked",
    "pt-PT": "bloqueada",
    "pt-BR": "bloqueada",
    es: "bloqueada",
  },
  recordingErrorTitle: {
    "en-GB": "Recording problem",
    "en-US": "Recording problem",
    "pt-PT": "Problema com a gravação",
    "pt-BR": "Problema com a gravação",
    es: "Problema con la grabación",
  },
  // Os três títulos do modal de conclusão de um step, escolhidos pela fracção
  // de acertos à primeira (stepTitleKey, em LessonStepCompleteModal.tsx):
  // >= 0.8, [0.5, 0.8[ e < 0.5. Nenhum dos três nomeia o erro.
  stepCompleteTitle: {
    "en-GB": "Well done!",
    "en-US": "Well done!",
    "pt-PT": "Muito bem!",
    "pt-BR": "Muito bem!",
    es: "¡Bien hecho!",
  },
  stepCompleteTitleMid: {
    "en-GB": "Nice work!",
    "en-US": "Nice work!",
    "pt-PT": "Bom trabalho!",
    "pt-BR": "Bom trabalho!",
    es: "¡Buen trabajo!",
  },
  stepCompleteTitleLow: {
    "en-GB": "Good effort!",
    "en-US": "Good effort!",
    "pt-PT": "Isto fica para treinar!",
    "pt-BR": "Isto fica para treinar!",
    es: "¡Esto queda para practicar!",
  },
  stepCompleteSubtitle: {
    "en-GB": "{step} complete",
    "en-US": "{step} complete",
    "pt-PT": "{step} concluído",
    "pt-BR": "{step} concluído",
    es: "{step} completado",
  },
  stepCompleteSubtitleFeminine: {
    "en-GB": "{step} complete",
    "en-US": "{step} complete",
    "pt-PT": "{step} concluída",
    "pt-BR": "{step} concluída",
    es: "{step} completada",
  },
  nextUpLabel: {
    "en-GB": "Next up",
    "en-US": "Next up",
    "pt-PT": "A seguir",
    "pt-BR": "A seguir",
    es: "A continuación",
  },
  nextUnderConstruction: {
    "en-GB": "In preparation",
    "en-US": "In preparation",
    "pt-PT": "Em preparação",
    "pt-BR": "Em preparação",
    es: "En preparación",
  },
  lessonNotLoaded: {
    "en-GB": "This lesson didn't load. Go back to the roadmap and try again",
    "en-US": "This lesson didn't load. Go back to the roadmap and try again",
    "pt-PT": "Esta lição não carregou. Volta ao percurso e tenta outra vez",
    "pt-BR": "Esta lição não carregou. Volte ao percurso e tente de novo",
    es: "Esta lección no se cargó. Vuelve al camino e inténtalo de nuevo",
  },
  backToRoadmap: {
    "en-GB": "Back to roadmap",
    "en-US": "Back to roadmap",
    "pt-PT": "Voltar ao percurso",
    "pt-BR": "Voltar ao percurso",
    es: "Volver al camino",
  },
  lessonCompleteFallback: {
    "en-GB": "Well done! You've completed this lesson. Your progress has been saved",
    "en-US": "Well done! You've completed this lesson. Your progress has been saved",
    "pt-PT": "Muito bem! Concluíste esta lição. O teu progresso foi guardado",
    "pt-BR": "Muito bem! Você concluiu esta lição. Seu progresso foi salvo",
    es: "¡Bien hecho! Has completado esta lección. Tu progreso se ha guardado",
  },
  recordingTooLarge: {
    "en-GB": "The recording is too long. Record a shorter one",
    "en-US": "The recording is too long. Record a shorter one",
    "pt-PT": "A gravação é demasiado longa. Grava uma mais curta",
    "pt-BR": "A gravação é muito longa. Grave uma mais curta",
    es: "La grabación es demasiado larga. Graba una más corta",
  },
  recordingLimitReached: {
    "en-GB": "You've kept all the recordings you can. Delete one to save another",
    "en-US": "You've kept all the recordings you can. Delete one to save another",
    "pt-PT": "Já guardaste todas as gravações possíveis. Apaga uma para guardar outra",
    "pt-BR": "Você já guardou todas as gravações possíveis. Apague uma para salvar outra",
    es: "Ya has guardado todas las grabaciones que puedes. Borra una para guardar otra",
  },
};

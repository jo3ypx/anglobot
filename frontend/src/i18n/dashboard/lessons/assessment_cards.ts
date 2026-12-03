/**
 * src/i18n/dashboard/lessons/assessment_cards.ts
 *
 * Cartões do exame de nível e do Progress Check no roadmap.
 */
import type { SupportedLanguage } from "../../language";

/** Textos dos cartões do exame de nível e do Progress Check no roadmap. */
export const assessmentCardTranslations: Record<string, Record<SupportedLanguage, string>> = {
  proficiencyCertificate: {
    "en-GB": "AngloBot Proficiency Certificate",
    "en-US": "AngloBot Proficiency Certificate",
    "pt-PT": "Certificado de Proficiência AngloBot",
    "pt-BR": "Certificado de Proficiência AngloBot",
    es: "Certificado de Competencia AngloBot",
  },
  cefrAlignedAssessment: {
    "en-GB": "CEFR-aligned assessment",
    "en-US": "CEFR-aligned assessment",
    "pt-PT": "Avaliação alinhada com o QECR",
    "pt-BR": "Avaliação alinhada com o QECR",
    es: "Evaluación alineada con el MCER",
  },
  examCardDescription: {
    "en-GB": "A comprehensive assessment across all language skills. Complete all units before attempting the exam",
    "en-US": "A comprehensive assessment across all language skills. Complete all units before attempting the exam",
    "pt-PT": "Uma avaliação completa em todas as competências linguísticas. Completa todas as unidades antes de tentares o exame",
    "pt-BR": "Uma avaliação completa em todas as competências linguísticas. Complete todas as unidades antes de tentar o exame",
    es: "Una evaluación completa de todas las destrezas lingüísticas. Completa todas las unidades antes de intentar el examen",
  },
  requiresMicrophone: {
    "en-GB": "*Requires microphone",
    "en-US": "*Requires microphone",
    "pt-PT": "*Requer microfone",
    "pt-BR": "*Requer microfone",
    es: "*Requiere micrófono",
  },
  // No iPhone não há Fullscreen API em elementos comuns, com ou sem a app
  // instalada, por isso instalar não resolve e as instruções não se mostram.
  unsupportedDeviceNotice: {
    "en-GB": "This device can't run the exam securely. Use a computer or a tablet.",
    "en-US": "This device can't run the exam securely. Use a computer or a tablet.",
    "pt-PT": "Este dispositivo não consegue fazer o exame em segurança. Usa um computador ou um tablet.",
    "pt-BR": "Este dispositivo não consegue fazer o exame com segurança. Use um computador ou um tablet.",
    es: "Este dispositivo no puede hacer el examen de forma segura. Usa un ordenador o una tableta.",
  },
  installAppFirst: {
    "en-GB": "To take the exam on mobile, install the app first",
    "en-US": "To take the exam on mobile, install the app first",
    "pt-PT": "Para fazer o exame no telemóvel, instala primeiro a app",
    "pt-BR": "Para fazer o exame no celular, instale o app primeiro",
    es: "Para hacer el examen en el móvil, instala primero la app",
  },
  addToHomeScreenInstructions: {
    "en-GB": "Tap “Share” → “Add to Home Screen” (iOS) or the install banner (Android)",
    "en-US": "Tap “Share” → “Add to Home Screen” (iOS) or the install banner (Android)",
    "pt-PT": "Toca em “Partilhar” → “Adicionar ao ecrã principal” (iOS) ou na barra de instalação (Android)",
    "pt-BR": "Toque em “Compartilhar” → “Adicionar à tela de início” (iOS) ou na barra de instalação (Android)",
    es: "Toca “Compartir” → “Añadir a pantalla de inicio” (iOS) o el aviso de instalación (Android)",
  },
  addToHomeScreenIOS: {
    "en-GB": "Tap “Share” and then “Add to Home Screen”",
    "en-US": "Tap “Share” and then “Add to Home Screen”",
    "pt-PT": "Toca em “Partilhar” e depois em “Adicionar ao ecrã principal”",
    "pt-BR": "Toque em “Compartilhar” e depois em “Adicionar à tela de início”",
    es: "Toca “Compartir” y después “Añadir a pantalla de inicio”",
  },
  installAppButton: {
    "en-GB": "Install the app",
    "en-US": "Install the app",
    "pt-PT": "Instalar a app",
    "pt-BR": "Instalar o app",
    es: "Instalar la app",
  },
  installAppDismissed: {
    "en-GB": "You can install it later from your browser's menu",
    "en-US": "You can install it later from your browser's menu",
    "pt-PT": "Podes instalar mais tarde pelo menu do navegador",
    "pt-BR": "Você pode instalar mais tarde pelo menu do navegador",
    es: "Puedes instalarla más tarde desde el menú del navegador",
  },
  nextAttemptIn: {
    "en-GB": "Next attempt in",
    "en-US": "Next attempt in",
    "pt-PT": "Próxima tentativa em",
    "pt-BR": "Próxima tentativa em",
    es: "Próximo intento en",
  },
  checkCompleted: {
    "en-GB": "Completed",
    "en-US": "Completed",
    "pt-PT": "Concluído",
    "pt-BR": "Concluído",
    es: "Completado",
  },
  // O cartão do exame de nível aprovado, que fica no percurso como registo do
  // nível certificado. Diz mais do que o do Progress Check porque é o que
  // certifica o nível, e o aluno passa por ele sempre que percorre o caminho.
  examCompleted: {
    "en-GB": "Level certified",
    "en-US": "Level certified",
    "pt-PT": "Nível certificado",
    "pt-BR": "Nível certificado",
    es: "Nivel certificado",
  },
};

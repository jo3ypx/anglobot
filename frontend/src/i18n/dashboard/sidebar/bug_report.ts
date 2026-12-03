/**
 * src/i18n/dashboard/sidebar/bug_report.ts
 *
 * Traduções do botão "Reportar um problema" da sidebar e do modal que abre
 * (BugReportModal.tsx).
 */
import type { SupportedLanguage } from "../../language";

/** Textos do botão de reportar um problema e do modal que ele abre. */
export const sidebarBugReportTranslations: Record<
  string,
  Record<SupportedLanguage, string>
> = {
  reportProblem: {
    "en-GB": "Report a problem",
    "en-US": "Report a problem",
    "pt-PT": "Reportar um problema",
    "pt-BR": "Reportar um problema",
    es: "Reportar un problema",
  },
  reportProblemBody: {
    "en-GB": "Tell us what went wrong. We'll automatically include which page you were on",
    "en-US": "Tell us what went wrong. We'll automatically include which page you were on",
    "pt-PT": "Diz-nos o que correu mal. Vamos incluir automaticamente a página em que te encontravas",
    "pt-BR": "Conte-nos o que deu errado. Vamos incluir automaticamente em qual página você estava",
    es: "Cuéntanos qué ha fallado. Incluiremos automáticamente la página en la que te encontrabas",
  },
  reportProblemPlaceholder: {
    "en-GB": "Describe the problem you ran into",
    "en-US": "Describe the problem you ran into",
    "pt-PT": "Descreve o problema com que te deparaste",
    "pt-BR": "Descreva o problema que você encontrou",
    es: "Describe el problema con el que te has encontrado",
  },
  reportProblemSent: {
    "en-GB": "Thanks! We've received your report",
    "en-US": "Thanks! We've received your report",
    "pt-PT": "Obrigado! Recebemos a tua denúncia",
    "pt-BR": "Obrigado! Recebemos sua denúncia",
    es: "¡Gracias! Hemos recibido tu informe",
  },
  send: {
    "en-GB": "Send",
    "en-US": "Send",
    "pt-PT": "Enviar",
    "pt-BR": "Enviar",
    es: "Enviar",
  },
};

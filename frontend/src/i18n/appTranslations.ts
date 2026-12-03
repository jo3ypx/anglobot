/**
 * src/i18n/appTranslations.ts
 *
 * As áreas de textos de trás da autenticação: roadmap, perfil, definições,
 * Practice, barra lateral, conversas, lições e provas.
 *
 * O ficheiro não exporta nada. É importado pelo seu efeito: ao ser carregado,
 * entrega as suas chaves ao `registerTranslations` de translations.ts.
 *
 * Quem o carrega é o `lazy()` de App.tsx, e o do free talk em
 * pages/dashboard/practice/Practice.tsx, antes de devolverem a página. A
 * página só é montada com as chaves já registadas.
 *
 * A divisão é por área e não por língua porque o `translate()` de
 * translate.ts é síncrono e é chamado de dentro de callbacks.
 */
import { registerTranslations } from "./translations";

import { practiceHubTranslations } from "./dashboard/practice/hub";
import { practiceSuggestionsTranslations } from "./dashboard/practice/suggestions";
import { practiceSharedTranslations } from "./dashboard/practice/shared";
import { practiceWordOfTheDayTranslations } from "./dashboard/practice/word_of_the_day";
import { practiceBankTranslations } from "./dashboard/practice/bank";
import { practiceExerciseTypeTranslations } from "./dashboard/practice/exercise_types";
import { lessonsTranslations } from "./dashboard/lessons/lessons";
import { assessmentCardTranslations } from "./dashboard/lessons/assessment_cards";
import { profileGeneralTranslations } from "./dashboard/profile/general";
import { profileInterestsTranslations } from "./dashboard/profile/interests";
import { settingsModalTranslations } from "./dashboard/profile/settings/modal";
import { settingsNameTranslations } from "./dashboard/profile/settings/name";
import { settingsUsernameTranslations } from "./dashboard/profile/settings/username";
import { settingsLanguageTranslations } from "./dashboard/profile/settings/language";
import { settingsVoiceTranslations } from "./dashboard/profile/settings/voice";
import { settingsPasswordTranslations } from "./dashboard/profile/settings/password";
import { settingsLogoutAllDevicesTranslations } from "./dashboard/profile/settings/logout_all_devices";
import { settingsExportDataTranslations } from "./dashboard/profile/settings/export_data";
import { settingsDeleteAccountTranslations } from "./dashboard/profile/settings/delete_account";
import { profileStatsTranslations } from "./dashboard/profile/stats";
import { sidebarVariantSwitchTranslations } from "./dashboard/sidebar/variant_switch";
import { sidebarLogoutTranslations } from "./dashboard/sidebar/logout";
import { sidebarBugReportTranslations } from "./dashboard/sidebar/bug_report";
import { sidebarSharedTranslations } from "./dashboard/sidebar/shared";
import { chatTranslations } from "./chat/chat";
import { chatHeaderTranslations } from "./chat/header";
import { readyOptionsTranslations } from "./chat/ready_options";
import { exitModalTranslations } from "./chat/exit_modals";
import { placementTranslations } from "./chat/assessment/placement";
import { assessmentExerciseTranslations } from "./chat/assessment/exercises";
import { examResultsTranslations } from "./chat/assessment/exam_results";
import { lessonTranslations } from "./chat/lesson/lesson";
import { lessonScriptTranslations } from "./chat/lesson/lesson_script";
import { assessmentUiTranslations } from "./chat/assessment/assessment_ui";
import { assessmentModalTranslations } from "./chat/assessment/assessment_modals";
import { progressCheckResultsTranslations } from "./chat/assessment/progress_check_results";
import { freeTalkTranslations } from "./chat/free_talk/free_talk";
import { practiceSavedTranslations } from "./dashboard/practice/saved";

registerTranslations({
  ...practiceHubTranslations,
  ...practiceSuggestionsTranslations,
  ...practiceSharedTranslations,
  ...practiceWordOfTheDayTranslations,
  ...practiceBankTranslations,
  ...practiceExerciseTypeTranslations,
  ...lessonsTranslations,
  ...assessmentCardTranslations,
  ...profileGeneralTranslations,
  ...profileInterestsTranslations,
  ...settingsModalTranslations,
  ...settingsNameTranslations,
  ...settingsUsernameTranslations,
  ...settingsLanguageTranslations,
  ...settingsVoiceTranslations,
  ...settingsPasswordTranslations,
  ...settingsLogoutAllDevicesTranslations,
  ...settingsExportDataTranslations,
  ...settingsDeleteAccountTranslations,
  ...profileStatsTranslations,
  ...sidebarVariantSwitchTranslations,
  ...sidebarLogoutTranslations,
  ...sidebarBugReportTranslations,
  ...sidebarSharedTranslations,
  ...chatTranslations,
  ...chatHeaderTranslations,
  ...readyOptionsTranslations,
  ...exitModalTranslations,
  ...placementTranslations,
  ...assessmentExerciseTranslations,
  ...examResultsTranslations,
  ...lessonTranslations,
  ...lessonScriptTranslations,
  ...assessmentUiTranslations,
  ...assessmentModalTranslations,
  ...progressCheckResultsTranslations,
  ...freeTalkTranslations,
  ...practiceSavedTranslations,
});

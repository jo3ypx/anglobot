/**
 * src/i18n/translations.ts
 *
 * As chaves da interface, com as cinco variantes de língua de cada uma
 * (en-GB, en-US, pt-PT, pt-BR, es); en-GB é a língua de recurso. Uma chave só
 * pode estar definida num ficheiro (tests/kpis_and_i18n.test.ts).
 *
 * Este ficheiro traz as áreas que a aplicação mostra sem sessão iniciada ou
 * em qualquer página: o que é comum, a autenticação e a configuração inicial.
 * As áreas de trás da autenticação — roadmap, perfil, Practice, barra
 * lateral, conversas, lições e provas — vivem em `appTranslations.ts` e
 * entram aqui pelo `registerTranslations` quando a primeira página que as usa
 * é carregada (App.tsx).
 *
 * Nada do que corre antes desse ponto pode depender de uma chave que esteja
 * do outro lado; é o que tests/i18nBoundary.test.ts confere.
 *
 * O objecto é mutável de propósito, e `registerTranslations` é a única porta
 * para lhe escrever.
 */
import type { SupportedLanguage } from "./language";

import { commonTranslations } from "./common/common";
import { pageTitleTranslations } from "./common/page_titles";
import { cefrLevelTranslations } from "./common/cefr_levels";
import { onboardingProgressBarTranslations } from "./onboarding/progress_bar";
import { onboardingNativeLanguageTranslations } from "./onboarding/native_language";
import { onboardingAvatarNameTranslations } from "./onboarding/avatar_name";
import { onboardingEnglishVariantTranslations } from "./onboarding/english_variant";
import { onboardingVoiceSelectionTranslations } from "./onboarding/voice_selection";
import { onboardingInterestsTranslations } from "./onboarding/interests";
import { onboardingLayoutTranslations } from "./onboarding/layout";
import { authHomeTranslations } from "./auth/home";
import { authLoginTranslations } from "./auth/login";
import { authRegisterTranslations } from "./auth/register";
import { authTermsTranslations } from "./auth/terms";
import { authValidationTranslations } from "./auth/validation";
import { authSharedTranslations } from "./auth/shared";
import { authPasswordRecoveryTranslations } from "./auth/password_recovery";
import { authEmailVerifyTranslations } from "./auth/email_verify";
import { authResendVerificationTranslations } from "./auth/resend_verification";
import { skillNameTranslations } from "./common/skills";
import { exerciseUiTranslations } from "./common/exercise_ui";
import { textToolsTranslations } from "./common/text_tools";
import { recordingsTranslations } from "./common/recordings";
import { twoFactorTranslations } from "./common/two_factor";
import { passwordFieldTranslations } from "./common/password";
import { writingFeedbackTranslations } from "./common/writing_feedback";
import { referenceSheetTranslations } from "./common/reference_sheet";
import { interestTranslations } from "./common/interests";
import { voiceTranslations } from "./common/voices";

/** Uma área de textos: chave → texto em cada língua. */
export type TranslationBundle = Record<string, Record<SupportedLanguage, string>>;

/**
 * As chaves conhecidas neste momento: as áreas importadas acima, mais as que
 * cada `registerTranslations` acrescentar.
 */
export const translations: TranslationBundle = {
  ...commonTranslations,
  ...pageTitleTranslations,
  ...cefrLevelTranslations,
  ...onboardingProgressBarTranslations,
  ...onboardingNativeLanguageTranslations,
  ...onboardingAvatarNameTranslations,
  ...onboardingEnglishVariantTranslations,
  ...onboardingVoiceSelectionTranslations,
  ...onboardingInterestsTranslations,
  ...onboardingLayoutTranslations,
  ...authHomeTranslations,
  ...authLoginTranslations,
  ...authRegisterTranslations,
  ...authTermsTranslations,
  ...authValidationTranslations,
  ...authSharedTranslations,
  ...authPasswordRecoveryTranslations,
  ...authEmailVerifyTranslations,
  ...authResendVerificationTranslations,
  ...skillNameTranslations,
  ...exerciseUiTranslations,
  ...textToolsTranslations,
  ...recordingsTranslations,
  ...twoFactorTranslations,
  ...passwordFieldTranslations,
  ...writingFeedbackTranslations,
  ...referenceSheetTranslations,
  ...interestTranslations,
  ...voiceTranslations,
};

/**
 * Acrescenta uma área de textos às que já se conhecem.
 *
 * Chamado por `appTranslations.ts`, que o `lazy()` de App.tsx carrega antes
 * de montar a página que o pediu: quando um ecrã do roadmap ou de uma prova
 * renderiza, as suas chaves já aqui estão.
 *
 * Registar duas vezes a mesma área escreve por cima com o mesmo conteúdo.
 *
 * @param bundle As chaves a acrescentar.
 */
export function registerTranslations(bundle: TranslationBundle): void {
  Object.assign(translations, bundle);
}

/**
 * src/i18n/onboarding/progress_bar.ts
 *
 * Traduções da barra de progresso do onboarding
 * (OnboardingProgressBar.tsx): título "Profile Setup" e os 5 rótulos de passo.
 */
import type { SupportedLanguage } from "../language";

/**
 * Chave de tradução → texto em cada língua da interface. As cinco chaves de
 * passo (`step1of5` a `step5of5`) são escolhidas pelo índice do passo na
 * OnboardingProgressBar.
 */
export const onboardingProgressBarTranslations: Record<string, Record<SupportedLanguage, string>> = {
  profileSetup: {
    "en-GB": "Profile setup",
    "en-US": "Profile setup",
    "pt-PT": "Configuração do perfil",
    "pt-BR": "Configuração do perfil",
    es: "Configuración del perfil",
  },
  step1of5: {
    "en-GB": "Step 1 of 5",
    "en-US": "Step 1 of 5",
    "pt-PT": "Etapa 1 de 5",
    "pt-BR": "Etapa 1 de 5",
    es: "Paso 1 de 5",
  },
  step2of5: {
    "en-GB": "Step 2 of 5",
    "en-US": "Step 2 of 5",
    "pt-PT": "Etapa 2 de 5",
    "pt-BR": "Etapa 2 de 5",
    es: "Paso 2 de 5",
  },
  step3of5: {
    "en-GB": "Step 3 of 5",
    "en-US": "Step 3 of 5",
    "pt-PT": "Etapa 3 de 5",
    "pt-BR": "Etapa 3 de 5",
    es: "Paso 3 de 5",
  },
  step4of5: {
    "en-GB": "Step 4 of 5",
    "en-US": "Step 4 of 5",
    "pt-PT": "Etapa 4 de 5",
    "pt-BR": "Etapa 4 de 5",
    es: "Paso 4 de 5",
  },
  step5of5: {
    "en-GB": "Step 5 of 5",
    "en-US": "Step 5 of 5",
    "pt-PT": "Etapa 5 de 5",
    "pt-BR": "Etapa 5 de 5",
    es: "Paso 5 de 5",
  },
};

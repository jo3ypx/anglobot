/**
 * src/context/onboardingContextObject.ts
 *
 * Objecto de contexto do onboarding (createContext), separado do
 * OnboardingProvider (context/OnboardingContext.tsx) e do hook useOnboarding
 * (hooks/onboarding/useOnboarding.ts), que o consomem ambos.
 * OnboardingContextType fica declarado em OnboardingContext.tsx.
 */
import { createContext } from "react";
import type { OnboardingContextType } from "./OnboardingContext";

/**
 * O contexto lido pelo useOnboarding. Começa em `undefined`, e é esse valor
 * que distingue um componente dentro do OnboardingProvider de um componente
 * fora dele: o useOnboarding lança erro quando o encontra.
 */
export const OnboardingContext = createContext<
  OnboardingContextType | undefined
>(undefined);

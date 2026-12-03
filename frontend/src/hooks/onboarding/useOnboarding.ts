/**
 * src/hooks/onboarding/useOnboarding.ts
 *
 * Hook de acesso ao contexto do onboarding, num ficheiro separado do
 * OnboardingProvider (context/OnboardingContext.tsx).
 */
import { useContext } from "react";
import type { OnboardingContextType } from "../../context/OnboardingContext";
import { OnboardingContext } from "../../context/onboardingContextObject";

/**
 * Devolve o contexto do onboarding e lança erro se for chamado fora do
 * OnboardingProvider, em vez de devolver `undefined` e deixar o erro aparecer
 * mais à frente como um acesso a propriedade de indefinido.
 */
export const useOnboarding = (): OnboardingContextType => {
  const ctx = useContext(OnboardingContext);
  if (!ctx)
    throw new Error("useOnboarding must be used inside OnboardingProvider");
  return ctx;
};

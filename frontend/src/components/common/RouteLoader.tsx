/**
 * src/components/common/RouteLoader.tsx
 *
 * O ecrã que se vê enquanto uma rota decide ou enquanto o pedaço de código
 * dela chega. É o mesmo nos cinco sítios por onde uma navegação passa — o
 * `Suspense` do App.tsx e as quatro guardas (PublicRoute, ProtectedRoute,
 * OnboardingLayout e o portão do onboarding) —, e é essa a razão de existir:
 * num primeiro login há sete dessas etapas em cadeia, e com cada uma a
 * desenhar o seu próprio nada o ecrã pisca sete vezes e parece um
 * recarregamento. Desenhando todas a mesma coisa, não há nada a mudar entre
 * elas e a transição lê-se como uma só.
 *
 * Sem texto, de propósito: estas etapas duram entre alguns milissegundos e
 * poucas décimas, e uma frase que aparece e desaparece nesse tempo é mais
 * ruído do que informação. O `role="status"` com o `aria-label` diz a um
 * leitor de ecrã o que se passa, que é onde a frase faz falta.
 */
import React from "react";
import { Loader2 } from "lucide-react";
import { useTranslation } from "../../hooks/i18n/useTranslation";

/**
 * O indicador ao centro, sobre o fundo escuro da app. O fundo é o `#0a0e1a`
 * do MeshBackground, em cor chapada: as manchas desfocadas dele são pesadas
 * de desenhar e apareceriam para sair no instante seguinte.
 */
export const RouteLoader: React.FC = () => {
  const { t } = useTranslation();
  return (
    <div
      role="status"
      aria-label={t("loadingEllipsis")}
      className="fixed inset-0 z-[100] flex items-center justify-center bg-[#0a0e1a]"
    >
      <div className="relative">
        <Loader2 size={48} aria-hidden="true" className="animate-spin text-indigo-300" />
        <div aria-hidden="true" className="absolute inset-0 animate-pulse bg-indigo-500/20 blur-xl" />
      </div>
    </div>
  );
};

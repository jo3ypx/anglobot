/**
 * src/hooks/dashboard/practice/useLearnerSettings.ts
 *
 * Variante activa e nível CEFR da conta (GET /api/auth/me/), para as páginas
 * do Practice. Os cartões só mostram conteúdo da variante activa e não a
 * deixam trocar; por isso nenhum pedido de dados deve sair antes de a
 * variante ser conhecida — é o que `ready` diz.
 *
 * Até lá, `variant` vale "UK" e `cefrLevel` "A1", só para os tipos; com o
 * pedido falhado, ficam esses valores e `ready` passa a true na mesma, para a
 * página não ficar parada.
 *
 * A barra lateral pode trocar a variante com um cartão aberto
 * (`anglobot:variant-changed`): a variante devolvida acompanha a troca, e as
 * páginas, que pedem os dados com ela, voltam a pedi-los.
 */
import { useEffect, useState } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { useVariantChanged } from "../shared/useProfileSync";

/** O que as páginas do Practice precisam de saber da conta antes de pedir dados. */
export interface LearnerSettings {
  /** Variante activa; "UK" enquanto o perfil não chega e se o pedido falhar. */
  variant: "UK" | "US";
  /** Nível CEFR da conta; "A1" enquanto o perfil não chega e se o pedido falhar. */
  cefrLevel: string;
  /**
   * Língua materna da conta, que é o destino das traduções mostradas ao aluno.
   * "pt-PT" enquanto o perfil não chega e se o pedido falhar.
   */
  nativeLanguage: string;
  /** O perfil já foi lido (ou falhou): os pedidos de dados podem sair. */
  ready: boolean;
}

/**
 * Lê o perfil uma vez e acompanha as trocas de variante feitas na barra
 * lateral. Uma troca chegada enquanto o perfil carrega ganha à variante que
 * vem na resposta.
 */
export function useLearnerSettings(): LearnerSettings {
  const authFetch = useAuthFetch();

  const [settings, setSettings] = useState<LearnerSettings>({
    variant: "UK",
    cefrLevel: "A1",
    nativeLanguage: "pt-PT",
    ready: false,
  });

  useVariantChanged(({ variant }) => {
    setSettings((prev) => (prev.variant === variant ? prev : { ...prev, variant, ready: true }));
  });

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      let variant: "UK" | "US" = "UK";
      let cefrLevel = "A1";
      let nativeLanguage = "pt-PT";
      try {
        const res = await authFetch("/api/auth/me/");
        if (res.ok) {
          const me = await res.json();
          if (me.active_variant === "US") variant = "US";
          if (typeof me.cefr_level === "string" && me.cefr_level) cefrLevel = me.cefr_level;
          if (typeof me.native_language === "string" && me.native_language) {
            nativeLanguage = me.native_language;
          }
        }
      } catch {
        // Fica com os valores por omissão.
      }
      // Uma troca feita na barra lateral enquanto o perfil carregava ganha.
      if (!cancelled) {
        setSettings((prev) =>
          prev.ready
            ? { ...prev, cefrLevel, nativeLanguage }
            : { variant, cefrLevel, nativeLanguage, ready: true },
        );
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [authFetch]);

  return settings;
}

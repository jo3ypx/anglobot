/**
 * src/hooks/dashboard/profile/useProfile.ts
 *
 * Perfil do utilizador na página de perfil: carrega `GET /api/auth/me/`, a
 * voz do bot da variante activa (`GET /api/progress/`) e os interesses
 * disponíveis (`GET /api/interests/`), e acompanha as mudanças de nível.
 */

import { useState, useEffect } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { useLevelUpdated } from "../shared/useProfileSync";
import { getActiveLanguage, setLearningVariant } from "../../../i18n/language";
import type { UserProfile, InterestOption, CompletedUnitDetail } from "./profileTypes";

/** Os dados da conta que a página de perfil mostra e edita. */
export interface UseProfileReturn {
  /** O perfil; null enquanto o pedido não chega ou se ele falhar. */
  profile: UserProfile | null;
  /** true enquanto o pedido do perfil está a decorrer. */
  profileLoading: boolean;
  /** Todos os interesses que a conta pode escolher. */
  availableInterests: InterestOption[];
  /** Variante de inglês activa da conta. */
  activeVariant: "UK" | "US";
  /** Voz do bot da variante activa; "" enquanto não se sabe qual é. */
  currentVoice: string;
  /** Escreve o perfil, para as secções de edição o actualizarem depois de gravar. */
  setProfile: React.Dispatch<React.SetStateAction<UserProfile | null>>;
  /** Escreve a voz do bot em mostra. */
  setCurrentVoice: (voice: string) => void;
  // derivados
  /** Primeiro e último nome; "" sem nenhum dos dois (o ecrã mostra "Student"). */
  fullName: string;
  /** Mês e ano de criação da conta, escritos na língua activa; null sem data. */
  memberSince: string | null;
}

/** Busca o perfil, a voz da variante activa e a lista de interesses. */
export function useProfile(): UseProfileReturn {
  const authFetch = useAuthFetch();

  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [profileLoading, setProfileLoading] = useState(true);
  const [availableInterests, setAvailableInterests] = useState<
    InterestOption[]
  >([]);
  const [activeVariant, setActiveVariant] = useState<"UK" | "US">("UK");
  const [currentVoice, setCurrentVoice] = useState("");

  useEffect(() => {
    const fetchProfile = async () => {
      setProfileLoading(true);
      try {
        const res = await authFetch("/api/auth/me/");
        if (!res.ok) throw new Error();
        const data = await res.json();
        setProfile({
          first_name: data.first_name ?? "",
          last_name: data.last_name ?? "",
          username: data.username ?? "",
          avatar: data.avatar ?? null,
          native_language: data.native_language ?? null,
          ui_language: data.ui_language ?? null,
          interests: data.interests ?? [],
          cefr_level: data.cefr_level ?? "A1",
          terms_accepted: data.terms_accepted ?? false,
          date_joined: data.date_joined ?? null,
          total_words: data.total_words ?? 0,
          day_streak: data.day_streak ?? 0,
          longest_streak: data.longest_streak ?? 0,
          completed_lessons: data.completed_lessons ?? [],
          completed_units_detail: (data.completed_units_detail ?? []).map(
            (unit: CompletedUnitDetail) => ({ ...unit, steps_detail: unit.steps_detail ?? [] }),
          ),
          two_factor_enabled: data.two_factor_enabled ?? false,
        });
        const variant = (data.active_variant ?? "UK") as "UK" | "US";
        setActiveVariant(variant);
        // A ortografia da interface segue a variante activa.
        setLearningVariant(variant);
      } catch {
        /* silent */
      } finally {
        setProfileLoading(false);
      }
    };

    /**
     * A voz do bot na variante activa da conta.
     *
     * Pedido sem `variant`: o servidor usa a activa, e assim isto parte ao
     * mesmo tempo que o perfil. Esperar pela resposta dele só para saber a
     * variante põe mais uma ida e volta em série na abertura da página.
     */
    const fetchVoice = async () => {
      try {
        const res = await authFetch("/api/progress/");
        if (!res.ok) return;
        const data = await res.json();
        // "" quando a conta nunca escolheu voz nesta variante.
        setCurrentVoice(data.bot_voice ?? "");
      } catch {
        /* silent */
      }
    };

    const fetchAvailableInterests = async () => {
      try {
        const res = await authFetch("/api/interests/");
        if (!res.ok) throw new Error();
        const data: InterestOption[] = await res.json();
        setAvailableInterests(data);
      } catch {
        /* silent */
      }
    };

    // Os três partem juntos: nenhum precisa da resposta dos outros.
    fetchProfile();
    fetchVoice();
    fetchAvailableInterests();
  }, [authFetch]);

  // Quando o nível muda (por exemplo, depois de um exame), actualiza o nível do perfil.
  useLevelUpdated(({ newLevel }) => {
    setProfile((prev) => (prev ? { ...prev, cefr_level: newLevel } : prev));
  });

  /* ─── DERIVED ──────────────────────────────────────────────────────────── */
  const fullName = [profile?.first_name, profile?.last_name]
    .filter(Boolean)
    .join(" ");

  const memberSince = profile?.date_joined
    ? new Date(profile.date_joined).toLocaleDateString(getActiveLanguage(), {
        month: "long",
        year: "numeric",
      })
    : null;

  return {
    profile,
    profileLoading,
    availableInterests,
    activeVariant,
    currentVoice,
    setProfile,
    setCurrentVoice,
    fullName,
    memberSince,
  };
}

/**
 * src/hooks/chat/useChatUserProfile.ts
 *
 * Perfil do utilizador usado no chat: avatar, nomes (para as iniciais),
 * língua nativa, voz do bot, nome de apresentação e a variante activa da
 * conta.
 *
 * A voz do bot é lida do progresso de uma variante. Nos modos em que a
 * variante vem do URL ou da navegação, é a variante recebida; no Practice
 * (`followActiveVariant`), a variante só se conhece pela conta, e é essa que
 * se usa.
 */

import { useState, useEffect } from "react";
import { useAuthFetch } from "../auth/useAuthFetch";

/** Os dados da conta que o chat mostra ou usa. */
export interface ChatUserProfile {
  /** URL da foto de perfil; null sem foto, e nesse caso mostram-se as iniciais. */
  userAvatar: string | null;
  /** Língua nativa da conta, com "pt-PT" enquanto o perfil não chega. */
  nativeLanguage: string;
  /** Voz com que o bot lê as mensagens; null enquanto não se sabe qual é. */
  botVoice: string | null;
  /** Nome e apelido juntos; o nome de utilizador quando não há nenhum dos dois. */
  displayName: string;
  /** Nomes usados nas iniciais quando não há avatar. */
  userNames: { firstName: string; lastName: string; username: string };
  /** Variante activa da conta (`active_variant`), ou null se não veio. */
  activeVariant: "UK" | "US" | null;
  /** true quando o pedido do perfil terminou, com ou sem sucesso. */
  profileLoaded: boolean;
}

/** Como escolher a variante de onde se lê a voz do bot. */
export interface ChatUserProfileOptions {
  /** Ler a voz do bot do progresso da variante activa da conta, e não de `variant`. */
  followActiveVariant?: boolean;
}

/**
 * Busca o perfil (GET /api/auth/me/) uma vez por montagem e, a seguir, a voz
 * do bot.
 *
 * @param variant Variante de onde se lê a voz, sem `followActiveVariant`.
 * @param options Escolha da variante de onde se lê a voz.
 */
export function useChatUserProfile(
  variant: string,
  options: ChatUserProfileOptions = {},
): ChatUserProfile {
  const authFetch = useAuthFetch();

  const [userAvatar, setUserAvatar] = useState<string | null>(null);
  const [nativeLanguage, setNativeLanguage] = useState("pt-PT");
  const [botVoice, setBotVoice] = useState<string | null>(null);
  const [displayName, setDisplayName] = useState<string>("");
  const [userNames, setUserNames] = useState({ firstName: "", lastName: "", username: "" });
  const [activeVariant, setActiveVariant] = useState<"UK" | "US" | null>(null);
  const [profileLoaded, setProfileLoaded] = useState(false);
  const followActiveVariant = options.followActiveVariant === true;

  useEffect(() => {
    const load = async () => {
      try {
        const res = await authFetch("/api/auth/me/");
        if (!res.ok) {
          setProfileLoaded(true);
          return;
        }
        const data = await res.json();
        const active =
          data.active_variant === "US" ? "US" : data.active_variant === "UK" ? "UK" : null;
        setActiveVariant(active);

        if (data.avatar) setUserAvatar(data.avatar);
        if (data.native_language) setNativeLanguage(data.native_language);

        // Nome de apresentação: nome e apelido juntos; sem eles, o nome de
        // utilizador.
        const firstName = data.first_name ?? "";
        const lastName = data.last_name ?? "";
        const fullName = `${firstName} ${lastName}`.trim();
        setDisplayName(fullName || data.username || "");
        setUserNames({ firstName, lastName, username: data.username ?? "" });
        setProfileLoaded(true);

        // Voz do bot: a escolhida no onboarding fica em sessionStorage e é a
        // que conta; sem ela, lê-se a do progresso da variante.
        try {
          const saved = sessionStorage.getItem("anglobot_onboarding");
          if (saved) {
            const parsed = JSON.parse(saved);
            if (parsed.botVoice) {
              setBotVoice(parsed.botVoice);
              return;
            }
          }
        } catch {
          // sessionStorage ilegível ou com JSON inválido: lê-se a voz do progresso.
        }

        const voiceVariant = followActiveVariant ? (active ?? "UK") : variant;
        const progressRes = await authFetch(
          `/api/progress/?variant=${voiceVariant}`,
        );
        if (progressRes.ok) {
          const progressData = await progressRes.json();
          if (progressData.bot_voice) setBotVoice(progressData.bot_voice);
        }
      } catch {
        setProfileLoaded(true);
      }
    };
    load();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return {
    userAvatar,
    nativeLanguage,
    botVoice,
    displayName,
    userNames,
    activeVariant,
    profileLoaded,
  };
}

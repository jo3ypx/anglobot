/**
 * src/hooks/dashboard/sidebar/useSidebarData.ts
 *
 * Carrega o perfil, a variante activa e o estado de cada variante para a
 * Sidebar, e volta a carregar quando o perfil ou o nível mudam.
 */

import { useEffect, useCallback, useRef } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { fetchProfile } from "../../../lib/profileCache";
import {
  useProfileUpdated,
  useLevelUpdated,
} from "../shared/useProfileSync";
import type { EnglishVariant, UserMeta, VariantState } from "./sidebarTypes";

/**
 * Lê o perfil e o progresso das duas variantes em paralelo e escreve o
 * resultado no estado da Sidebar, repetindo a leitura quando o perfil ou o
 * nível mudam. Cada um dos três pedidos que falhe deixa a sua parte como
 * estava.
 *
 * @param setActiveVariant Recebe a variante activa da conta.
 * @param setVariantStates Recebe o estado de cada variante.
 * @param setUserMeta Recebe o nome, o username e a fotografia.
 */
export function useSidebarData(
  setActiveVariant: (v: EnglishVariant) => void,
  setVariantStates: React.Dispatch<
    React.SetStateAction<Record<EnglishVariant, VariantState>>
  >,
  setUserMeta: React.Dispatch<React.SetStateAction<UserMeta>>,
): void {
  const authFetch = useAuthFetch();

  // Função de carregamento do efeito abaixo, chamada de novo quando o nível
  // muda.
  const loadRef = useRef<() => Promise<void>>(async () => {});

  useEffect(() => {
    const load = async () => {
      try {
        // O perfil passa pelo lib/profileCache.ts, que o partilha com o
        // pedido que o roadmap faz na mesma montagem. Os dois progressos
        // partem em paralelo com ele.
        const [meRes, progressUK, progressUS] = await Promise.allSettled([
          fetchProfile(authFetch),
          authFetch("/api/progress/?variant=UK"),
          authFetch("/api/progress/?variant=US"),
        ]);

        const me = meRes.status === "fulfilled" ? meRes.value : null;
        if (me) {
          setUserMeta({
            first_name: (me.first_name as string) ?? "",
            last_name: (me.last_name as string) ?? "",
            username: (me.username as string) ?? "",
            avatar: (me.avatar as string | null) ?? null,
          });
          if (me.active_variant) {
            setActiveVariant(me.active_variant as EnglishVariant);
          }
        }

        const ukData =
          progressUK.status === "fulfilled" && progressUK.value.ok
            ? await progressUK.value.json()
            : null;
        const usData =
          progressUS.status === "fulfilled" && progressUS.value.ok
            ? await progressUS.value.json()
            : null;

        setVariantStates({
          UK: {
            initialized: ukData?.exists ?? false,
            bot_voice: ukData?.bot_voice ?? "",
          },
          US: {
            initialized: usData?.exists ?? false,
            bot_voice: usData?.bot_voice ?? "",
          },
        });
      } catch {
        // silent
      }
    };
    loadRef.current = load;
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []); // setters do useState são estáveis — authFetch também

  // Escutar actualizações de perfil enviadas pelo Profile.tsx
  useProfileUpdated(
    useCallback(
      (payload) => {
        setUserMeta((prev) => ({
          ...prev,
          ...(payload.first_name !== undefined && {
            first_name: payload.first_name ?? "",
          }),
          ...(payload.last_name !== undefined && {
            last_name: payload.last_name ?? "",
          }),
          ...(payload.username !== undefined && {
            username: payload.username ?? "",
          }),
          ...(payload.avatar !== undefined && {
            avatar: payload.avatar ?? null,
          }),
        }));
      },
      [setUserMeta],
    ),
  );

  // Quando o nível muda (exame completado), recarregar dados da sidebar
  useLevelUpdated(
    useCallback(() => {
      loadRef.current();
    }, []),
  );
}

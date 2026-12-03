/**
 * src/hooks/dashboard/profile/useAvatarUpload.ts
 *
 * Upload do avatar do perfil. O browser confere o tipo e o tamanho
 * antes de enviar (lib/avatarFile.ts); dentro dos limites mostra logo a
 * pré-visualização e envia `PATCH /api/auth/me/` (multipart). Com sucesso fica
 * o URL do servidor e a barra lateral é avisada; com erro (rede ou 400) o
 * avatar volta ao que estava e fica um aviso (`avatarError`, chave de i18n).
 */

import { useState, useRef } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { notifyProfileUpdated } from "../shared/useProfileSync";
import { avatarFileProblem } from "../../../lib/avatarFile";
import type { UserProfile } from "./profileTypes";

/** O envio do avatar e o aviso de quando ele não passa. */
export interface UseAvatarUploadReturn {
  /** true enquanto o envio está a decorrer. */
  avatarUploading: boolean;
  /** Chave de i18n do aviso do último envio, ou null. */
  avatarError: string | null;
  /** O campo de ficheiro, esvaziado a cada escolha para a mesma foto poder repetir-se. */
  fileInputRef: React.RefObject<HTMLInputElement | null>;
  /** Confere o ficheiro escolhido, mostra-o logo e envia-o. */
  handleAvatarChange: (e: React.ChangeEvent<HTMLInputElement>) => Promise<void>;
}

/**
 * Reúne a escolha, a conferência e o envio da foto de perfil.
 *
 * @param profile O perfil, de onde vem o avatar a repor se o envio falhar.
 * @param setProfile Escreve o perfil, para mostrar a foto nova e repor a antiga.
 */
export function useAvatarUpload(
  profile: UserProfile | null,
  setProfile: React.Dispatch<React.SetStateAction<UserProfile | null>>,
): UseAvatarUploadReturn {
  const authFetch = useAuthFetch();

  const [avatarUploading, setAvatarUploading] = useState(false);
  const [avatarError, setAvatarError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleAvatarChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (fileInputRef.current) fileInputRef.current.value = "";
    if (!file) return;
    const problem = avatarFileProblem(file);
    setAvatarError(problem);
    if (problem) return;

    const previous = profile?.avatar ?? null;
    const previewUrl = URL.createObjectURL(file);
    setProfile((prev) => (prev ? { ...prev, avatar: previewUrl } : prev));
    setAvatarUploading(true);
    let saved: string | null = null;
    try {
      const formData = new FormData();
      formData.append("avatar", file);
      const res = await authFetch("/api/auth/me/", { method: "PATCH", body: formData });
      if (res.ok) {
        const data = await res.json().catch(() => null);
        saved = typeof data?.avatar === "string" && data.avatar ? data.avatar : null;
      }
    } catch {
      saved = null;
    } finally {
      setAvatarUploading(false);
    }
    // A pré-visualização é só local: fica o URL gravado, ou o avatar de antes.
    setProfile((prev) => (prev ? { ...prev, avatar: saved ?? previous } : prev));
    URL.revokeObjectURL(previewUrl);
    if (saved) {
      notifyProfileUpdated({ avatar: saved });
    } else {
      setAvatarError("avatarUploadFailed");
    }
  };

  return { avatarUploading, avatarError, fileInputRef, handleAvatarChange };
}

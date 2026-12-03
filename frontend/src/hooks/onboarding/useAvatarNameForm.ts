/**
 * src/hooks/onboarding/useAvatarNameForm.ts
 *
 * Passo AvatarName do onboarding: nome, avatar e username.
 * - Pré-preenche nome, avatar e username a partir de GET /api/auth/me/.
 * - Verifica a disponibilidade do username em GET /api/auth/check-username/,
 *   meio segundo depois da última tecla.
 * - "Continue" guarda os valores no OnboardingContext, envia a foto e, só
 *   com ela aceite, segue para o passo seguinte.
 *
 * A foto é conferida no browser antes de sair (lib/avatarFile.ts, os mesmos
 * limites do servidor) e a resposta do envio é lida: uma foto recusada fica
 * assinalada neste passo em vez de desaparecer em silêncio.
 *
 * O nome, o username e as escolhas dos passos seguintes ficam em memória até
 * ao fim do teste de nivelamento, e é o useOnboardingCompletion.ts que os
 * grava: um onboarding abandonado não deixa dados parciais na conta. A foto é
 * a excepção, e o motivo está no comentário do `handleContinue`.
 */

import { useState, useEffect, useCallback, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { useAuthFetch } from "../auth/useAuthFetch";
import { translate } from "../../i18n/translate";
import { avatarFileProblem } from "../../lib/avatarFile";

/* ─── TYPES ────────────────────────────────────────────────────────────────── */

/** Em que ponto está a verificação do username escrito. */
export type UsernameStatus = "idle" | "checking" | "available" | "taken" | "invalid";

/** Estado e acções que o ecrã de foto, nome e username usa. */
export interface UseAvatarNameFormReturn {
  /** Texto do campo do primeiro nome. */
  firstName: string;
  /** Texto do campo do apelido. */
  lastName: string;
  /** Texto do campo do username, tal como foi escrito. */
  username: string;
  /** Em que ponto está a verificação do username. */
  usernameStatus: UsernameStatus;
  /** Motivo de o username não servir; vazio quando não há motivo. */
  usernameError: string;
  /** URL da foto mostrada: a do servidor ou a do ficheiro escolhido; null sem foto. */
  avatarPreview: string | null;
  /** Chave de i18n do problema da foto escolhida; null quando não há. */
  avatarError: string | null;
  /** true enquanto a foto está a ser enviada, no clique em continuar. */
  isUploadingAvatar: boolean;
  /** Ficheiro da foto escolhida neste ecrã; null quando não se escolheu nenhuma. */
  avatarFile: File | null;
  /** Referência do `<input type="file">`, para o botão o poder abrir. */
  fileInputRef: React.RefObject<HTMLInputElement | null>;
  /** true com primeiro nome, foto e um username disponível. */
  canContinue: boolean;
  /** Escreve no campo do primeiro nome. */
  setFirstName: (v: string) => void;
  /** Escreve no campo do apelido. */
  setLastName: (v: string) => void;
  /** Escreve no campo do username e agenda a verificação. */
  handleUsernameChange: (value: string) => void;
  /** Guarda o ficheiro escolhido e mostra-o como pré-visualização. */
  handleAvatarChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
  /**
   * Passa os valores para o contexto do onboarding, envia a foto e navega para
   * o passo da variante do inglês. Recebe os setters do contexto em vez de o
   * usar directamente.
   */
  handleContinue: (
    setCtxFirstName: (v: string) => void,
    setCtxLastName: (v: string) => void,
    setCtxUsername: (v: string) => void,
    setAvatar: (file: File | null) => void,
  ) => Promise<void>;
}

/* ─── HOOK ─────────────────────────────────────────────────────────────────── */

/**
 * Guarda o estado dos três campos e da foto, pré-preenche-os com o que o
 * servidor já tem e mantém o estado da verificação do username.
 */
export function useAvatarNameForm(): UseAvatarNameFormReturn {
  const navigate = useNavigate();
  const authFetch = useAuthFetch();

  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [avatarPreview, setAvatarPreview] = useState<string | null>(null);
  const [avatarFile, setAvatarFile] = useState<File | null>(null);
  const [avatarError, setAvatarError] = useState<string | null>(null);
  const [isUploadingAvatar, setIsUploadingAvatar] = useState(false);
  // true quando já há uma foto boa: a do servidor, ou uma escolhida aqui que
  // passou a conferência. Uma pré-visualização sozinha não chega — o
  // createObjectURL devolve um URL válido para qualquer ficheiro, e sem isto
  // um .txt satisfazia a regra da foto obrigatória.
  const [hasValidAvatar, setHasValidAvatar] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [username, setUsername] = useState("");
  const [usernameStatus, setUsernameStatus] = useState<UsernameStatus>("idle");
  const [usernameError, setUsernameError] = useState("");
  /** Temporizador do adiamento da verificação; null quando não há nenhum agendado. */
  const usernameDebounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  /**
   * O texto cuja verificação conta. Muda a cada tecla e fica null ao sair do
   * ecrã: uma resposta que chegue para outro texto é descartada em vez de
   * escrever estado, para o resultado de um username antigo não ficar a valer
   * para o que está no campo.
   */
  const pendingUsernameRef = useRef<string | null>(null);

  // Ao sair do ecrã: cancela a verificação agendada e descarta a que já saiu.
  useEffect(
    () => () => {
      if (usernameDebounceRef.current) clearTimeout(usernameDebounceRef.current);
      pendingUsernameRef.current = null;
    },
    [],
  );

  /* ─── PRE-FILL (leitura — GET, sem efeitos secundários) ─────────────────── */
  useEffect(() => {
    const prefill = async () => {
      try {
        const res = await authFetch("/api/auth/me/");
        if (!res.ok) return;
        const data = await res.json();
        if (data.first_name) setFirstName(data.first_name);
        if (data.last_name) setLastName(data.last_name);
        if (data.avatar) {
          setAvatarPreview(data.avatar);
          // A foto que já está na conta passou pelo servidor quando subiu.
          setHasValidAvatar(true);
        }
        // Toda a conta nasce com username igual ao email (registration.py),
        // por isso um username ainda igual ao email significa "por escolher":
        // o campo fica vazio, para obrigar a escolher um.
        if (data.username && data.email && data.username !== data.email) {
          setUsername(data.username);
          setUsernameStatus("available");
        }
      } catch {
        /* silent */
      }
    };
    prefill();
  }, [authFetch]);

  /* ─── USERNAME (disponibilidade — só leitura, nada é persistido aqui) ───── */
  const checkUsername = useCallback(async (value: string) => {
    const cleaned = value.trim().toLowerCase();
    if (cleaned.length < 3) {
      setUsernameStatus("invalid");
      setUsernameError(translate("usernameTooShort"));
      return;
    }
    if (!/^[a-zA-Z0-9_.-]+$/.test(cleaned)) {
      setUsernameStatus("invalid");
      setUsernameError(translate("usernameInvalidChars"));
      return;
    }
    setUsernameStatus("checking");
    setUsernameError("");
    try {
      const res = await authFetch(
        `/api/auth/check-username/?username=${encodeURIComponent(cleaned)}`,
      );
      const data = await res.json();
      // Só conta a resposta do texto que o campo tem agora: outra tecla ou a
      // saída do ecrã descartam esta.
      if (pendingUsernameRef.current !== value) return;
      if (data.available) {
        setUsernameStatus("available");
      } else {
        setUsernameStatus("taken");
        setUsernameError(translate("usernameTaken"));
      }
    } catch {
      if (pendingUsernameRef.current !== value) return;
      setUsernameStatus("idle");
    }
  }, [authFetch]);

  const handleUsernameChange = useCallback(
    (value: string) => {
      setUsername(value);
      setUsernameStatus("idle");
      pendingUsernameRef.current = value;
      if (usernameDebounceRef.current) clearTimeout(usernameDebounceRef.current);
      if (value.trim().length === 0) return;
      usernameDebounceRef.current = setTimeout(() => checkUsername(value), 800);
    },
    [checkUsername],
  );

  /* ─── AVATAR (fica só em memória — nada é enviado ao backend aqui) ──────── */
  // O campo é esvaziado a cada escolha, para o mesmo ficheiro poder ser
  // escolhido outra vez depois de corrigido.
  const handleAvatarChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (fileInputRef.current) fileInputRef.current.value = "";
      if (!file) return;
      // Os mesmos limites do servidor (views/account/profile.py): tipo de
      // imagem aceite e 2 MB. Um ficheiro fora deles não chega a ser
      // mostrado nem guardado.
      const problem = avatarFileProblem(file);
      if (problem) {
        setAvatarError(problem);
        return;
      }
      setAvatarError(null);
      setAvatarFile(file);
      setHasValidAvatar(true);
      setAvatarPreview(URL.createObjectURL(file));
    },
    [],
  );

  /* ─── CONTINUE ─────────────────────────────────────────────────────────── */
  // O nome, o username e os restantes passos ficam no OnboardingContext e são
  // gravados no fim (useOnboardingCompletion.ts). A **foto** é a excepção e
  // sobe já aqui: é um File, que não passa pelo sessionStorage, e a página do
  // teste de nivelamento fica fora do OnboardingProvider — o ficheiro
  // desaparecia nessa passagem e o aluno chegava ao dashboard com as iniciais
  // em vez da foto que escolheu.
  const handleContinue = useCallback(
    async (
      setCtxFirstName: (v: string) => void,
      setCtxLastName: (v: string) => void,
      setCtxUsername: (v: string) => void,
      setAvatar: (file: File | null) => void,
    ) => {
      if (isUploadingAvatar) return;
      // A foto sobe antes de o passo mudar, e a resposta é esperada e lida:
      // um ficheiro recusado pelo servidor tem de ser assinalado neste passo,
      // que é o único onde há como o trocar.
      if (avatarFile) {
        setIsUploadingAvatar(true);
        setAvatarError(null);
        let problem: string | null = null;
        try {
          const body = new FormData();
          body.append("avatar", avatarFile);
          const res = await authFetch("/api/auth/me/", { method: "PATCH", body });
          // O motivo tem de chegar ao aluno. Um 400 é o servidor a recusar o
          // conteúdo — o ficheiro tem extensão de imagem mas não abre como
          // uma; o resto é a ligação ou o servidor, e resolve-se tentando
          // outra vez com a mesma foto.
          if (!res.ok) {
            problem = res.status === 400 ? "avatarNotAnImage" : "avatarSendFailed";
          }
        } catch {
          problem = "avatarSendFailed";
        } finally {
          setIsUploadingAvatar(false);
        }
        if (problem) {
          // Fica-se no passo: a foto é obrigatória, por isso uma recusa tem
          // de ser resolvida aqui e não adiada para o perfil.
          setAvatarError(problem);
          return;
        }
      }
      setCtxFirstName(firstName.trim());
      setCtxLastName(lastName.trim());
      setCtxUsername(username.trim().toLowerCase());
      setAvatar(avatarFile);
      navigate("/onboarding/english-variant", { replace: true });
    },
    [firstName, lastName, username, avatarFile, isUploadingAvatar, navigate, authFetch],
  );

  const canContinue =
    firstName.trim().length > 0 &&
    hasValidAvatar &&
    !isUploadingAvatar &&
    usernameStatus === "available";

  return {
    firstName,
    lastName,
    username,
    usernameStatus,
    usernameError,
    avatarPreview,
    avatarError,
    isUploadingAvatar,
    avatarFile,
    fileInputRef,
    canContinue,
    setFirstName,
    setLastName,
    handleUsernameChange,
    handleAvatarChange,
    handleContinue,
  };
}

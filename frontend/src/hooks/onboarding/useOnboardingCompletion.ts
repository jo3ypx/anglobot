/**
 * src/hooks/onboarding/useOnboardingCompletion.ts
 *
 * Grava na conta tudo o que o onboarding recolheu, no clique em "Start
 * Learning" do ecrã de resultado do teste de nivelamento.
 *
 * São quatro pedidos, por esta ordem: inicializar o progresso com o nível
 * estimado, enviar a foto se ela ainda estiver em memória, reservar o nome de
 * utilizador, e gravar o nome, a língua nativa, os interesses e a variante,
 * marcando o onboarding como concluído.
 *
 * O nome de utilizador vai num pedido próprio (`POST /api/auth/set-username/`)
 * e não no último: foi escolhido antes do teste de nivelamento e pode ter sido
 * ocupado entretanto. Uma recusa dele não trava o onboarding — fica assinalada
 * em `persistUsernameTaken` e o aluno escolhe outro nas definições do perfil.
 *
 * Os ecrãs anteriores do onboarding não gravam nada na conta — guardam tudo em
 * memória, para um onboarding abandonado a meio não deixar dados parciais. A
 * única excepção é a foto, que o ecrã de avatar e nome já envia; o pedido 2
 * daqui só corre para quem chegue com o ficheiro ainda em memória.
 *
 * Cada pedido é conferido: com uma falha (rede ou erro do
 * servidor) o ecrã do resultado fica onde está, com o aviso e *Tentar de novo*,
 * que repete só os pedidos que faltam; só se navega para o roadmap quando
 * tudo correu bem.
 */

import { useState, useCallback, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { useAuthFetch } from "../auth/useAuthFetch";
import {
  setOnboardingLanguage,
  setProfileLanguage,
  type RawLanguageChoice,
} from "../../i18n/language";
import { writeOnboardingCompleted } from "../../lib/onboardingCache";

/** Estado e acção que o ecrã de resultado do teste de nivelamento usa. */
export interface UseOnboardingCompletionReturn {
  /** true enquanto os pedidos estão a correr; o botão fica bloqueado. */
  persistingResult: boolean;
  /** true depois de um pedido falhado; o modal mostra o aviso e *Tentar de novo*. */
  persistFailed: boolean;
  /**
   * true quando o nome de utilizador escolhido no passo do nome foi ocupado
   * durante o teste de nivelamento. O onboarding termina na mesma; o modal
   * diz que o nome tem de ser escolhido outra vez nas definições.
   */
  persistUsernameTaken: boolean;
  /** Corre os pedidos e, com todos bem, navega para o roadmap. */
  handleStartLearning: () => Promise<void>;
}

/** Cada um dos pedidos, para se registar quais já correram bem. */
type CompletionStep = "progress" | "avatar" | "username" | "profile";

/**
 * @param estimatedLevel Nível estimado pelo teste, gravado no progresso.
 * @param avatarFile Foto ainda em memória; sem ela, o pedido do avatar não corre.
 */
export function useOnboardingCompletion(
  estimatedLevel: string | null,
  avatarFile?: File | null,
): UseOnboardingCompletionReturn {
  const navigate = useNavigate();
  const authFetch = useAuthFetch();

  const [persistingResult, setPersistingResult] = useState(false);
  const [persistFailed, setPersistFailed] = useState(false);
  const [persistUsernameTaken, setPersistUsernameTaken] = useState(false);
  // O aviso do nome de utilizador ocupado já foi lido: o clique seguinte
  // segue para o roadmap em vez de voltar a parar no modal.
  const usernameNoticeSeenRef = useRef(false);
  // Os pedidos que já correram bem: *Tentar de novo* repete só os que faltam.
  const doneRef = useRef<Set<CompletionStep>>(new Set());

  const handleStartLearning = useCallback(async () => {
    if (persistingResult) return;
    setPersistingResult(true);
    setPersistFailed(false);
    const done = doneRef.current;

    let onboardingData: {
      variant?: string;
      nativeLanguage?: string | null;
      useNativeUI?: boolean;
      interests?: string[];
      botVoice?: string | null;
      firstName?: string;
      lastName?: string;
      username?: string;
    } = {};
    try {
      const raw = sessionStorage.getItem("anglobot_onboarding");
      if (raw) onboardingData = JSON.parse(raw);
    } catch {
      /* fall back to defaults */
    }
    const chosenVariant = onboardingData.variant ?? "UK";
    // A língua da interface é a resposta ao modal do primeiro passo, e não
    // a língua materna: quem escolheu *Keep English* fica com a aplicação
    // em inglês, com a materna gravada na mesma.
    const chosenUiLanguage: RawLanguageChoice =
      onboardingData.useNativeUI && onboardingData.nativeLanguage
        ? (onboardingData.nativeLanguage as RawLanguageChoice)
        : "en";

    try {
      // 1. Inicializar UserProgress com o nível do placement. Durante o
      //    onboarding o servidor aceita repetir (reescreve o do pedido anterior).
      if (!done.has("progress")) {
        const res = await authFetch("/api/progress/init/", {
          method: "POST",
          json: {
            variant: chosenVariant,
            current_roadmap_level: estimatedLevel,
            bot_voice: onboardingData.botVoice ?? "",
          },
        });
        if (!res.ok) throw new Error(`progress init ${res.status}`);
        done.add("progress");
      }

      // 2. Upload do avatar só se o ficheiro ainda estiver em memória. O
      //    caminho normal é a foto ter subido no próprio passo Avatar & Name
      //    (useAvatarNameForm.ts): o File não sobrevive à saída do
      //    OnboardingProvider, que acontece à entrada do teste de
      //    nivelamento. Isto fica como rede para quem chegue aqui com ele. Uma
      //    foto recusada (4xx) não prende o aluno: o avatar muda-se no perfil.
      if (avatarFile && !done.has("avatar")) {
        const formData = new FormData();
        formData.append("avatar", avatarFile);
        const res = await authFetch("/api/auth/me/", { method: "PATCH", body: formData });
        if (!res.ok && res.status >= 500) throw new Error(`avatar ${res.status}`);
        done.add("avatar");
      }

      // 3. Reservar o nome de utilizador. Um nome ocupado não impede o resto:
      // o passo dá-se por vencido e o aluno fica com o nome que a conta já
      // tinha, com o aviso no ecrã do resultado.
      if (onboardingData.username && !done.has("username")) {
        const res = await authFetch("/api/auth/set-username/", {
          method: "POST",
          json: { username: onboardingData.username },
        });
        if (!res.ok) {
          if (res.status !== 400) throw new Error(`username ${res.status}`);
          setPersistUsernameTaken(true);
        }
        done.add("username");
      }

      // 4. Persistir nome, idioma nativo, língua da interface, interesses e
      //    variante, e marcar o onboarding como completo.
      if (!done.has("profile")) {
        const res = await authFetch("/api/auth/me/", {
          method: "PATCH",
          json: {
            native_language: onboardingData.nativeLanguage ?? null,
            ui_language: chosenUiLanguage,
            interests: onboardingData.interests ?? [],
            active_variant: chosenVariant,
            onboarding_completed: true,
            ...(onboardingData.firstName && {
              first_name: onboardingData.firstName,
            }),
            ...(onboardingData.lastName && {
              last_name: onboardingData.lastName,
            }),
          },
        });
        if (!res.ok) throw new Error(`profile ${res.status}`);
        done.add("profile");
      }
    } catch {
      // Fica no ecrã do resultado, com o aviso e *Tentar de novo*.
      setPersistingResult(false);
      setPersistFailed(true);
      return;
    }

    // Nome de utilizador ocupado: o onboarding está feito, mas o aluno lê o
    // aviso antes de sair do ecrã do resultado.
    if (persistUsernameTaken && !usernameNoticeSeenRef.current) {
      usernameNoticeSeenRef.current = true;
      setPersistingResult(false);
      return;
    }

    try {
      sessionStorage.removeItem("anglobot_onboarding");
    } catch {
      /* sem sessionStorage: nada a limpar */
    }

    // A conta passou a ter o onboarding feito, e a marca do separador tem de
    // o saber: foi escrita a `false` pelo login que trouxe o aluno até aqui
    // (pages/auth/AuthHome.tsx) e é o que o ProtectedRoute lê para decidir se
    // deixa entrar no dashboard. Sem esta linha, a marca continuava a dizer
    // que falta fazer a configuração, e a verificação seguinte — que corre
    // sempre que o access token é renovado — devolvia o aluno ao onboarding.
    writeOnboardingCompleted(true);

    // A língua do onboarding vive num módulo e ganha à do perfil enquanto
    // estiver posta (i18n/language.ts). Terminado o onboarding ela deixa de
    // ter dono: sem esta limpeza, um *Keep English* deixava a interface em
    // inglês para o resto da sessão do browser, mesmo com a conta gravada
    // noutra língua.
    setOnboardingLanguage(null);
    setProfileLanguage(chosenUiLanguage);

    setPersistingResult(false);
    navigate("/dashboard/lessons", { replace: true });
  }, [persistingResult, estimatedLevel, avatarFile, navigate, authFetch, persistUsernameTaken]);

  return { persistingResult, persistFailed, persistUsernameTaken, handleStartLearning };
}

/**
 * src/hooks/chat/assessment/useAssessmentGuard.ts
 *
 * Protecções de integridade do exame de nível, do Progress Check e do
 * placement. Enquanto `active`:
 * - mudar de separador ou de janela, sair do fullscreen ou ligar um segundo
 *   ecrã cancela a avaliação (uma única vez), avisa o backend e chama
 *   `onAbandoned`;
 * - teclas, copiar/colar, menu de contexto e selecção de texto ficam
 *   bloqueados (`useBlockedInteractions`).
 *
 * Em desenvolvimento (`import.meta.env.DEV`), mudar de separador ou de
 * janela só escreve um aviso na consola, para permitir capturas de ecrã; as
 * outras protecções mantêm-se.
 *
 * Enquanto a avaliação decorre, a interface fica em inglês
 * (`setAssessmentEnglishLock`) e a tradução das mensagens do chat fica
 * desactivada. Isso segue a avaliação e não as protecções: desligar o ecrã
 * inteiro por uma flag de demonstração não traduz a prova.
 *
 * Cada avaliação tem a sua feature flag (`exam_guard_disabled`,
 * `progress_check_guard_disabled`, `placement_guard_disabled`), escolhida pelo
 * `sessionType`: desligar as protecções de uma não mexe nas outras.
 *
 * A flag é lida **uma vez**, quando a avaliação começa, e não a cada
 * renovação do valor. São duas razões. Enquanto as flags não chegam valem
 * `SAFE_DEFAULTS` (tudo desligado), e decidir aí ligava o ecrã inteiro a uma
 * avaliação cuja flag estava ligada. E mudar a flag a meio de uma avaliação a
 * decorrer mudava-lhe as protecções debaixo dos pés: ligá-la deixava o aluno
 * em ecrã inteiro sem saída, desligá-la acordava os ouvintes com a janela já
 * fora do ecrã inteiro e cancelava-lhe a tentativa. Fixada no arranque, a
 * flag só vale para a avaliação seguinte.
 *
 * Acabada a avaliação, a decisão é esquecida: a seguinte fica outra vez à
 * espera do seu `arm()`, em vez de arrancar com a leitura da anterior.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { useFeatureFlags } from "../../system/useFeatureFlags";
import { useFullscreenExitSuppression } from "./fullscreenExitSuppression";
import { useBlockedInteractions } from "./useBlockedInteractions";
import { setAssessmentEnglishLock } from "../../../i18n/language";

/* ─── TYPES ──────────────────────────────────────────────────────────────────── */

/**
 * Motivo do cancelamento, enviado ao backend e mostrado no aviso de
 * cancelamento. Os dois primeiros são detectados pelo guard; `manual_exit` é
 * a saída pedida pelo aluno no X do cabeçalho.
 */
export type AbandonReason =
  | "visibility_lost"
  | "fullscreen_exit"
  | "manual_exit";

/** A avaliação a proteger e o que fazer quando ela é cancelada. */
export interface AssessmentGuardParams {
  /** Liga as protecções; só enquanto a avaliação decorre. */
  active: boolean;
  /**
   * Sessão a cancelar no backend: id numérico no exame e no Progress Check,
   * chave de cache (string) no placement. Sem sessão, não há pedido.
   */
  sessionId: number | string | null;
  /** Tipo de sessão; decide o endpoint de abandono. */
  sessionType?: "exam" | "placement" | "progress_check";
  /** Chamado depois de cancelar a avaliação. */
  onAbandoned: (reason: AbandonReason) => void;
}

/** O que a página precisa para pedir o fullscreen antes de começar. */
export interface AssessmentGuardReturn {
  /**
   * Pede o fullscreen (chamar no clique para começar). Devolve false se o
   * browser recusar; sem suporte de fullscreen (PWA em telemóvel), devolve
   * true.
   */
  requestFullscreen: () => Promise<boolean>;
  /** true quando o browser suporta fullscreen. */
  fullscreenAvailable: boolean;
  /**
   * Lê a flag desta avaliação e liga as protecções com esse valor. Chamar no
   * mesmo sítio onde a avaliação passa a decorrer — sem isto o guard não
   * arranca, porque antes de haver decisão ele não sabe o que a flag diz.
   * Cada chamada relê a flag, por isso a avaliação seguinte não herda a
   * decisão da anterior.
   */
  arm: () => void;
  /**
   * Cancela a avaliação por saída pedida pelo aluno: avisa o backend com
   * `manual_exit` e levanta o aviso de cancelamento. Chamar antes de largar o
   * ecrã inteiro.
   */
  abandonOnExit: () => Promise<void>;
}

/* ─── CONSTANTES ─────────────────────────────────────────────────────────────── */

/** Endpoint de abandono de cada tipo de sessão. */
const ABANDON_ENDPOINT_BY_TYPE: Record<
  NonNullable<AssessmentGuardParams["sessionType"]>,
  string
> = {
  exam: "/api/exam/abandon/",
  placement: "/api/placement/abandon/",
  progress_check: "/api/progress-check/abandon/",
};

/** Feature flag que desliga as protecções de cada tipo de avaliação. */
const GUARD_FLAG_BY_TYPE: Record<
  NonNullable<AssessmentGuardParams["sessionType"]>,
  "exam_guard_disabled" | "progress_check_guard_disabled" | "placement_guard_disabled"
> = {
  exam: "exam_guard_disabled",
  placement: "placement_guard_disabled",
  progress_check: "progress_check_guard_disabled",
};

/** Tempo, em ms, em que um `blur` é ignorado depois de um `popstate`. */
const BLUR_AFTER_POPSTATE_IGNORE_MS = 500;

/**
 * Margem, em ms, depois do fim do período de tolerância antes de verificar
 * se o fullscreen voltou.
 */
const FULLSCREEN_RECHECK_MARGIN_MS = 300;

/* ─── HOOK ───────────────────────────────────────────────────────────────────── */

/**
 * Liga as protecções de integridade enquanto a avaliação decorre e cancela-a
 * ao primeiro sinal de fuga.
 */
export function useAssessmentGuard({
  active: rawActive,
  sessionId,
  sessionType = "exam",
  onAbandoned,
}: AssessmentGuardParams): AssessmentGuardReturn {
  const flags = useFeatureFlags();
  const flagForType = GUARD_FLAG_BY_TYPE[sessionType];

  // A decisão desta avaliação, tomada no `arm()` que a começa e guardada até
  // ela acabar. Um evento é o único sítio onde ela pode ser tomada: ler a flag
  // a cada render punha as protecções a mudar debaixo de uma avaliação a
  // decorrer, e lê-la antes de `flags.loading` ser false dava sempre
  // "ligadas", porque o valor de partida é SAFE_DEFAULTS.
  const flagValue = flags[flagForType];
  const flagValueRef = useRef(flagValue);
  useEffect(() => {
    flagValueRef.current = flagValue;
  });
  const [disabledAtStart, setDisabledAtStart] = useState<boolean | null>(null);

  // Fim da avaliação: a decisão é esquecida, e a seguinte volta a ficar à
  // espera do seu `arm()`. Sem isto ficava em `false` até à desmontagem, e uma
  // avaliação que pusesse `active` a true antes de armar herdava a leitura da
  // anterior. O ajuste é feito aqui, no render em que `rawActive` muda, e não
  // num efeito: um efeito só correria depois de um render já feito com o valor
  // velho.
  const [wasActive, setWasActive] = useState(false);
  if (wasActive !== rawActive) {
    setWasActive(rawActive);
    if (!rawActive) setDisabledAtStart(null);
  }

  const guardDisabled = disabledAtStart === true;
  const active = rawActive && disabledAtStart === false;

  const authFetch = useAuthFetch();

  const onAbandonedRef = useRef(onAbandoned);
  useEffect(() => {
    onAbandonedRef.current = onAbandoned;
  });

  useEffect(() => {
    if (guardDisabled) {
      console.warn(
        `%c⚠ ASSESSMENT GUARD DISABLED (feature flag "${flagForType}", Django Admin) — ` +
          "fullscreen, tab-switch and copy/paste protections are OFF for " +
          "EVERY user taking this assessment right now, not just this " +
          "session. Disable it in Django Admin as soon as debugging is done.",
        "font-weight: bold; font-size: 14px; color: #fff; background: #b91c1c; padding: 4px 8px;",
      );
    }
  }, [guardDisabled, flagForType]);

  /** true depois do primeiro cancelamento; volta a false quando o guard é desligado. */
  const hasAbandoned = useRef(false);

  const suppressFullscreenExitUntilRef = useFullscreenExitSuppression(active);

  const fullscreenAvailable =
    typeof document !== "undefined" &&
    !!document.documentElement.requestFullscreen;

  /* ─── ABANDON ────────────────────────────────────────────────────────────── */
  /**
   * Cancela a avaliação uma única vez: sai do fullscreen, avisa o backend e
   * chama `onAbandoned`. O pedido usa `keepalive` para chegar mesmo quando a
   * página está a fechar. Sem sessão não há pedido — nada foi criado no
   * servidor para cancelar.
   */
  const abandon = useCallback(
    async (reason: AbandonReason) => {
      if (hasAbandoned.current) return;
      hasAbandoned.current = true;

      if (document.fullscreenElement) {
        try {
          await document.exitFullscreen();
        } catch {
          // O browser pode já ter saído do fullscreen.
        }
      }

      if (sessionId) {
        try {
          await authFetch(ABANDON_ENDPOINT_BY_TYPE[sessionType], {
            method: "POST",
            keepalive: true,
            json: { session_id: sessionId, type: sessionType, reason },
          });
        } catch {
          // Sem rede: a avaliação é cancelada na mesma do lado do cliente.
        }
      }

      onAbandonedRef.current(reason);
    },
    [sessionId, sessionType, authFetch],
  );

  /**
   * Cancelamento pedido pelo aluno, no X do cabeçalho do chat, depois de
   * confirmado no modal de saída. Faz o mesmo que um cancelamento detectado,
   * com o motivo `manual_exit`: avisa o backend e levanta o aviso de
   * cancelamento, que é onde o aluno lê o que a saída lhe custou e por onde
   * sai da rota.
   *
   * Chamar antes de largar o ecrã inteiro (hooks/chat/useExitModal.ts): o
   * próprio cancelamento o larga, e assim a saída de fullscreen não é lida
   * como fuga nem enviada segunda vez como `fullscreen_exit`.
   */
  const abandonOnExit = useCallback(async (): Promise<void> => {
    await abandon("manual_exit");
  }, [abandon]);

  /* ─── VISIBILITYCHANGE + BLUR ───────────────────────────────────────────── */
  // Clicar no botão back/forward do browser tira o foco da página por
  // instantes (o GlobalBackBlocker repõe o histórico). Depois de um
  // `popstate`, um `blur` é ignorado durante BLUR_AFTER_POPSTATE_IGNORE_MS.
  const ignoreBlurUntilRef = useRef(0);

  useEffect(() => {
    if (!active) return;

    const handlePopStateForBlur = () => {
      ignoreBlurUntilRef.current = Date.now() + BLUR_AFTER_POPSTATE_IGNORE_MS;
    };

    window.addEventListener("popstate", handlePopStateForBlur);
    return () => window.removeEventListener("popstate", handlePopStateForBlur);
  }, [active]);

  useEffect(() => {
    if (!active) return;

    const isDev = import.meta.env.DEV;

    const handleVisibility = () => {
      if (!document.hidden) return;
      if (isDev) {
        console.warn(
          "[AssessmentGuard] visibility lost — ignorado em DEV (para permitir screenshots); isto CANCELARIA o exame em produção.",
        );
        return;
      }
      abandon("visibility_lost");
    };

    const handleBlur = () => {
      if (Date.now() < ignoreBlurUntilRef.current) return;
      if (document.hidden) return;
      if (isDev) {
        console.warn(
          "[AssessmentGuard] window blur — ignorado em DEV (para permitir screenshots); isto CANCELARIA o exame em produção.",
        );
        return;
      }
      abandon("visibility_lost");
    };

    document.addEventListener("visibilitychange", handleVisibility);
    window.addEventListener("blur", handleBlur);
    return () => {
      document.removeEventListener("visibilitychange", handleVisibility);
      window.removeEventListener("blur", handleBlur);
    };
  }, [active, abandon]);

  /* ─── FULLSCREENCHANGE ───────────────────────────────────────────────────── */
  // Uma saída de fullscreen cancela a avaliação. Dentro do período de
  // tolerância (pedido de permissão do browser), espera pelo fim do período
  // e só cancela se o fullscreen não tiver voltado. A verificação pendente é
  // cancelada quando o guard é desligado.
  useEffect(() => {
    if (!active || !fullscreenAvailable) return;

    let recheckTimer: number | undefined;

    const handleFullscreenChange = () => {
      const inFullscreen = !!document.fullscreenElement;

      if (!inFullscreen && !hasAbandoned.current) {
        const withinGracePeriod =
          Date.now() < suppressFullscreenExitUntilRef.current;

        if (withinGracePeriod) {
          const remaining = suppressFullscreenExitUntilRef.current - Date.now();
          window.clearTimeout(recheckTimer);
          recheckTimer = window.setTimeout(
            () => {
              if (!document.fullscreenElement && !hasAbandoned.current) {
                abandon("fullscreen_exit");
              }
            },
            Math.max(0, remaining) + FULLSCREEN_RECHECK_MARGIN_MS,
          );
          return;
        }

        abandon("fullscreen_exit");
      }
    };

    document.addEventListener("fullscreenchange", handleFullscreenChange);
    return () => {
      document.removeEventListener("fullscreenchange", handleFullscreenChange);
      window.clearTimeout(recheckTimer);
    };
  }, [active, fullscreenAvailable, abandon, suppressFullscreenExitUntilRef]);

  /* ─── BLOQUEIOS ──────────────────────────────────────────────────────────── */
  useBlockedInteractions(active);

  /* ─── INTERFACE EM INGLÊS ────────────────────────────────────────────────── */
  // Segue `rawActive` — a avaliação a decorrer — e não `active`, que é o
  // estado das protecções. São duas coisas diferentes: nada se traduz dentro
  // de um exame ou de uma prova, e isso não deixa de valer porque o ecrã
  // inteiro e o bloqueio de separadores estão desligados por uma flag de
  // demonstração. Presa a `active`, a interface voltava à língua da conta
  // dentro da prova sempre que uma dessas flags estivesse ligada.
  //
  // `rawActive` fica a false mal o servidor fecha a avaliação (useExamFlow,
  // useProgressCheckFlow), por isso o modal de resultado é desenhado já na
  // língua da conta, que é onde ele deve estar.
  useEffect(() => {
    if (!rawActive) return;
    setAssessmentEnglishLock(true);
    return () => setAssessmentEnglishLock(false);
  }, [rawActive]);

  /* ─── FULLSCREEN REQUEST ─────────────────────────────────────────────────── */
  const arm = useCallback(() => {
    setDisabledAtStart(flagValueRef.current);
  }, []);

  const requestFullscreen = useCallback(async (): Promise<boolean> => {
    if (!fullscreenAvailable) return true;
    try {
      await document.documentElement.requestFullscreen();
      return true;
    } catch {
      return false;
    }
  }, [fullscreenAvailable]);

  /* ─── SEGUNDO ECRÃ ───────────────────────────────────────────────────────── */
  // `screen.isExtended` (Window Management API, Chrome e Edge) é true com mais
  // de um ecrã ligado, e `screen` emite `change` quando isso muda. Ligar um
  // ecrã a meio da avaliação cancela-a; começar já com dois ecrãs só gera um
  // aviso na consola. Nos browsers sem esta API, não há detecção.
  useEffect(() => {
    if (!active) return;

    const extScreen = window.screen as Screen &
      Partial<EventTarget> & { isExtended?: boolean };
    if (typeof extScreen.isExtended !== "boolean") return;
    if (typeof extScreen.addEventListener !== "function") return;

    let wasExtended = extScreen.isExtended;
    if (wasExtended) {
      console.warn("[Exam] Multiple screens detected at start");
    }

    const handleScreenChange = () => {
      const isExtended = extScreen.isExtended === true;
      if (isExtended && !wasExtended) {
        abandon("visibility_lost");
      }
      wasExtended = isExtended;
    };

    extScreen.addEventListener("change", handleScreenChange);
    return () => extScreen.removeEventListener?.("change", handleScreenChange);
  }, [active, abandon]);

  /* ─── RESET ──────────────────────────────────────────────────────────────── */
  useEffect(() => {
    if (!active) {
      hasAbandoned.current = false;
    }
  }, [active]);


  return {
    requestFullscreen,
    fullscreenAvailable,
    arm,
    abandonOnExit,
  };
}

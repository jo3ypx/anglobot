/**
 * src/hooks/chat/useExitModal.ts
 *
 * Modal de saída do chat (lição, Progress Check, exame, free talk e aula de
 * exercícios do Practice): estado de abertura, textos do modo actual e
 * confirmação. Ao confirmar, espera
 * `MODAL_LOADING_DURATION` e chama `onExit` ou navega para a página do modo
 * (prática no free talk, lições nos restantes).
 *
 * Numa avaliação, a confirmação não sai daqui: o `onBeforeExit` cancela a
 * sessão no servidor e levanta o aviso de cancelamento, que é quem navega.
 */
import { useCallback, useState } from "react";
import { useNavigate } from "react-router-dom";
import type { ChatHeaderMode } from "../../types";
import { useTranslation } from "../i18n/useTranslation";
import { MODAL_LOADING_DURATION } from "../../components/common/Modal";
import { exitFullscreenIfActive } from "./assessment/assessmentUtils";

/* ─── TYPES ────────────────────────────────────────────────────────────────── */

/** O que decide os textos do modal e para onde se vai ao confirmar. */
export interface ExitModalParams {
  /** O modo do cabeçalho, que escolhe o conjunto de textos e o destino da navegação. */
  headerMode: ChatHeaderMode;
  /** Chamado ao confirmar; sem ele, navega para a página do modo. */
  onExit?: () => void;
  /**
   * Chamado na confirmação, antes de tudo o resto.
   *
   * Devolver true quer dizer que tomou conta da saída, e então este hook pára
   * aí: não larga o ecrã inteiro nem navega. É o que o exame e o Progress
   * Check fazem — cancelam a sessão no servidor e levantam o aviso de
   * cancelamento (`abandonOnExit`, hooks/chat/assessment/useAssessmentGuard.ts),
   * que larga o ecrã inteiro e é por onde o aluno sai.
   */
  onBeforeExit?: () => Promise<boolean>;
  /**
   * Exame e Progress Check: true depois de a sessão existir. Antes disso a
   * saída não cancela nada nem gasta tentativa, e o texto do modal diz isso.
   */
  assessmentStarted?: boolean;
  /**
   * Exame e Progress Check: data a partir da qual a avaliação pode ser
   * repetida (`useCooldownDate`). Sem ela, o texto nomeia os dias de espera
   * em vez da data.
   */
  cooldownUntil?: Date | null;
  // true quando a conversa do free talk está bloqueada: o modal usa o texto
  // próprio desse caso.
  conversationBlocked?: boolean;
  /** Hora (ISO) a que o bloqueio do free talk acaba (texto do modal). */
  blockedUntil?: string | null;
  /**
   * Aula de exercícios do Practice: textos próprios (o cabeçalho usa o modo
   * "free-talk", mas o que se perde ao sair é outro). A saída é o `onExit`.
   */
  practiceBank?: boolean;
}

/** O estado do modal de saída e o que o abre e fecha. */
export interface ExitModalReturn {
  /** true com o modal aberto. */
  showExitModal: boolean;
  /** true durante a espera entre a confirmação e a saída. */
  exitLoading: boolean;
  /** Título, corpo e texto do botão, já traduzidos para a língua da interface. */
  modalCopy: { title: string; body: string; confirm: string };
  /**
   * Abre e fecha o modal. Com a conta bloqueada o modal fica aberto na mesma:
   * o fecho só vale para a confirmação de saída normal.
   */
  setShowExitModal: (open: boolean) => void;
  /** Confirma a saída: espera e depois chama o `onExit` ou navega. */
  handleConfirmExit: () => void;
}

/* ─── DESTINO POR OMISSÃO ──────────────────────────────────────────────────── */

/**
 * Para onde leva sair de um chat quando o ecrã que o abriu não dá um `onExit`:
 * a página do modo. É a saída do modal de confirmação e também a do X de uma
 * cópia gravada, que não passa pelo modal (ChatInterface.tsx).
 */
export function chatExitPath(headerMode: ChatHeaderMode): string {
  return headerMode === "free-talk" ? "/dashboard/practice" : "/dashboard/lessons";
}

/* ─── HOOK ─────────────────────────────────────────────────────────────────── */

/** Reúne o estado, os textos e a confirmação do modal de saída do chat. */
export function useExitModal({
  headerMode,
  onExit,
  onBeforeExit,
  assessmentStarted = false,
  cooldownUntil = null,
  conversationBlocked = false,
  blockedUntil = null,
  practiceBank = false,
}: ExitModalParams): ExitModalReturn {
  const navigate = useNavigate();
  const { t, lang } = useTranslation();

  const [dismissed, setDismissed] = useState(true);
  const [exitLoading, setExitLoading] = useState(false);

  // O bloqueio da conta chega a meio da conversa (a terceira ofensa, escrita
  // aqui ou noutro chat): o modal está aberto enquanto ele durar, e não se
  // deixa fechar — o botão dele é a única saída. Num step, o que estava feito
  // perde-se: um step por concluir recomeça do princípio na abertura seguinte.
  //
  // Derivado e não um efeito: o bloqueio já é um estado, e abri-lo com um
  // `setShowExitModal` dentro de um `useEffect` era render atrás de render
  // para dizer o que esta linha diz.
  const showExitModal = conversationBlocked || !dismissed;
  const setShowExitModal = (open: boolean) => setDismissed(!open);

  /* ─── CONFIRM EXIT ───────────────────────────────────────────────────────── */
  const handleConfirmExit = useCallback(() => {
    setExitLoading(true);
    setTimeout(() => {
      void (async () => {
        setExitLoading(false);
        setShowExitModal(false);

        // Numa avaliação a saída acaba aqui: o cancelamento larga o ecrã
        // inteiro e levanta o aviso, e é o botão desse aviso que leva o aluno
        // ao roadmap.
        if (await onBeforeExit?.()) return;

        // Fora das avaliações, largar o ecrã inteiro é desta função: sem
        // isto, sair de um chat em ecrã inteiro deixava a janela assim.
        await exitFullscreenIfActive();

        if (onExit) {
          onExit();
          return;
        }

        navigate(chatExitPath(headerMode), { replace: true });
      })();
    }, MODAL_LOADING_DURATION);
  }, [headerMode, navigate, onExit, onBeforeExit]);

  /* ─── MODAL COPY — via i18n ──────────────────────────────────────────────── */
  /**
   * O texto do que a saída custa, nos três estados em que a avaliação pode
   * estar: sem sessão criada, com sessão e com a data da próxima tentativa
   * sabida, e com sessão sem a data (o pedido de disponibilidade falhou).
   *
   * @param prefixo Raiz das chaves da avaliação ("exitExam", "exitProgressCheck").
   */
  const assessmentBody = (prefixo: string): string => {
    if (!assessmentStarted) return t(`${prefixo}_bodyBeforeStart`);
    if (!cooldownUntil) return t(`${prefixo}_body`);
    return t(`${prefixo}_bodyUntil`).replace("{date}", cooldownDate(cooldownUntil, lang));
  };

  const COPY_KEYS: Record<
    string,
    { title: string; body: string; confirm: string }
  > = {
    lesson: {
      title: t("exitLesson_title"),
      body: t("exitLesson_body"),
      confirm: t("exitLesson_confirm"),
    },
    progress_check: {
      title: t("exitProgressCheck_title"),
      body: assessmentBody("exitProgressCheck"),
      confirm: t("exitProgressCheck_confirm"),
    },
    exam: {
      title: t("exitExam_title"),
      body: assessmentBody("exitExam"),
      confirm: t("exitExam_confirm"),
    },
    "free-talk": {
      title: t("exitFreeTalk_title"),
      body: t("exitFreeTalk_body"),
      confirm: t("exitFreeTalk_confirm"),
    },
    practice_bank: {
      title: t("exitPracticeBank_title"),
      body: t("exitPracticeBank_body"),
      confirm: t("exitPracticeBank_confirm"),
    },
    default: {
      title: t("exitDefault_title"),
      body: t("exitDefault_body"),
      confirm: t("exitDefault_confirm"),
    },
  };

  const modalCopy = conversationBlocked
    ? {
        title: t("conversationBlockedModalTitle"),
        body: t("conversationBlocked").replace("{time}", blockEndTime(blockedUntil, lang)),
        confirm: t("conversationBlockedModalConfirm"),
      }
    : practiceBank
      ? COPY_KEYS.practice_bank
      : (COPY_KEYS[headerMode] ?? COPY_KEYS.default);

  /* ─── RETURN ─────────────────────────────────────────────────────────────── */
  return {
    showExitModal,
    exitLoading,
    modalCopy,
    setShowExitModal,
    handleConfirmExit,
  };
}

/** A hora a que o bloqueio acaba, na língua da interface ("15:42"); sem hora do servidor, daqui a 1 hora. */
export function cooldownDate(date: Date, lang: string): string {
  return date.toLocaleDateString(lang, {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

/**
 * Hora a que o bloqueio do free talk acaba.
 *
 * @param until Instante em ISO; sem ele, uma hora a contar de agora.
 * @param lang Língua da interface, para o formato da hora.
 */
export function blockEndTime(until: string | null, lang: string): string {
  const end = until ? new Date(until) : new Date(Date.now() + 60 * 60 * 1000);
  const moment = Number.isNaN(end.getTime()) ? new Date(Date.now() + 60 * 60 * 1000) : end;
  return moment.toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit" });
}

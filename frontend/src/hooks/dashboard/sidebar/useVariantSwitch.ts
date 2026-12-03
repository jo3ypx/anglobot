/**
 * src/hooks/dashboard/sidebar/useVariantSwitch.ts
 *
 * Troca da variante de inglês (UK/US) na Sidebar: modal com a
 * escolha de voz, amostra de cada voz (POST /api/tts/) e gravação da nova
 * variante. Cada pedido é conferido: se falhar, o modal volta ao passo em que
 * estava com o aviso (`switchFailed`) e o botão repete só o que faltou; a
 * variante activa só muda quando tudo correu bem.
 */

import { useState, useRef } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { notifyVariantChanged } from "../shared/useProfileSync";
import { setLearningVariant } from "../../../i18n/language";
import { MODAL_LOADING_DURATION } from "../../../components/common/Modal";
import type { EnglishVariant, VariantState } from "./sidebarTypes";

/**
 * Passo do modal: confirmar a troca, escolher a voz, ou a espera pelos
 * pedidos. null com o modal fechado.
 */
type ModalStep = "confirm" | "voice" | "loading" | null;

/** Estado e acções do modal de troca de variante. */
export interface UseVariantSwitchReturn {
  /** O passo em que o modal está. */
  modalStep: ModalStep;
  /** true depois de um pedido falhado: o modal mostra o aviso e o botão tenta de novo. */
  switchFailed: boolean;
  /** A variante para onde se está a trocar; null com o modal fechado. */
  pendingVariant: EnglishVariant | null;
  /** Voz escolhida no passo da voz; vazia enquanto não se escolheu nenhuma. */
  selectedVoice: string;
  /** Voz cuja amostra está a tocar; null quando não toca nenhuma. */
  playingId: string | null;
  /** O elemento de áudio da amostra, para a parar ao trocar ou ao fechar. */
  currentAudioRef: React.RefObject<HTMLAudioElement | null>;
  /** Escolhe a voz. */
  setSelectedVoice: (v: string) => void;
  /**
   * Abre o modal na variante carregada: no passo de confirmar quando essa
   * variante já foi começada, no passo da voz quando ainda não.
   */
  handleVariantClick: (v: EnglishVariant) => void;
  /** Faz os pedidos da troca e, com todos bem, passa a variante a activa. */
  applySwitch: (voice?: string) => Promise<void>;
  /** Toca a amostra de uma voz, parando a que estiver a tocar. */
  playPreview: (voiceId: string, e: React.MouseEvent) => Promise<void>;
  /** Fecha o modal e pára a amostra. */
  closeModal: () => void;
}

/**
 * Conduz a troca de variante pelos passos do modal.
 *
 * @param activeVariant A variante activa; carregar nela não faz nada.
 * @param variantStates O estado de cada variante, que decide o primeiro passo.
 * @param setActiveVariant Recebe a variante nova quando a troca acaba bem.
 * @param setVariantStates Marca a variante nova como começada.
 */
export function useVariantSwitch(
  activeVariant: EnglishVariant,
  variantStates: Record<EnglishVariant, VariantState>,
  setActiveVariant: (v: EnglishVariant) => void,
  setVariantStates: React.Dispatch<
    React.SetStateAction<Record<EnglishVariant, VariantState>>
  >,
): UseVariantSwitchReturn {
  const authFetch = useAuthFetch();

  const [modalStep, setModalStep] = useState<ModalStep>(null);
  const [pendingVariant, setPendingVariant] = useState<EnglishVariant | null>(
    null,
  );
  const [selectedVoice, setSelectedVoice] = useState("");
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [switchFailed, setSwitchFailed] = useState(false);
  const currentAudioRef = useRef<HTMLAudioElement | null>(null);
  // A variante nova já foi criada num pedido anterior desta troca (não se repete).
  const initDoneRef = useRef(false);

  const handleVariantClick = (v: EnglishVariant) => {
    if (v === activeVariant) return;
    setPendingVariant(v);
    setSwitchFailed(false);
    initDoneRef.current = false;
    if (variantStates[v].initialized) {
      setModalStep("confirm");
    } else {
      setSelectedVoice("");
      setModalStep("voice");
    }
  };

  const applySwitch = async (voice?: string) => {
    if (!pendingVariant) return;
    const returnStep: ModalStep = voice ? "voice" : "confirm";
    setModalStep("loading");
    setSwitchFailed(false);
    try {
      if (voice && !initDoneRef.current) {
        const res = await authFetch("/api/progress/init/", {
          method: "POST",
          json: { variant: pendingVariant, bot_voice: voice },
        });
        // 409 progress_already_exists: a variante já existe (um pedido anterior
        // chegou ao servidor e a resposta perdeu-se) — segue.
        if (!res.ok && res.status !== 409) throw new Error(`progress init ${res.status}`);
        initDoneRef.current = true;
        setVariantStates((prev) => ({
          ...prev,
          [pendingVariant]: { initialized: true, bot_voice: voice },
        }));
      }
      const res = await authFetch("/api/auth/me/", {
        method: "PATCH",
        json: { active_variant: pendingVariant },
      });
      if (!res.ok) throw new Error(`active variant ${res.status}`);
      // Avisa o resto da app (por exemplo, o roadmap) de que a variante activa
      // mudou.
      notifyVariantChanged({ variant: pendingVariant });
      // A ortografia da interface passa a seguir a nova variante.
      setLearningVariant(pendingVariant);
      setTimeout(() => {
        setActiveVariant(pendingVariant);
        setModalStep(null);
        setPendingVariant(null);
        setSelectedVoice("");
      }, MODAL_LOADING_DURATION);
    } catch {
      // O modal volta ao passo em que estava, com o aviso; a variante activa não muda.
      setModalStep(returnStep);
      setSwitchFailed(true);
    }
  };

  const playPreview = async (voiceId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (currentAudioRef.current) {
      currentAudioRef.current.pause();
      currentAudioRef.current = null;
    }
    if (playingId === voiceId) {
      setPlayingId(null);
      return;
    }
    setPlayingId(voiceId);
    try {
      const res = await authFetch("/api/tts/", {
        method: "POST",
        json: {
          text: "Hi! I am AngloBot and I will be your English companion.",
          voice_id: voiceId,
        },
      });
      if (!res.ok) throw new Error();
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      currentAudioRef.current = audio;
      audio.onended = () => {
        setPlayingId(null);
        URL.revokeObjectURL(url);
        currentAudioRef.current = null;
      };
      audio.onerror = () => {
        setPlayingId(null);
        URL.revokeObjectURL(url);
        currentAudioRef.current = null;
      };
      audio.play().catch(() => setPlayingId(null));
    } catch {
      setPlayingId(null);
    }
  };

  const closeModal = () => {
    if (currentAudioRef.current) {
      currentAudioRef.current.pause();
      currentAudioRef.current = null;
    }
    setPlayingId(null);
    setModalStep(null);
    setPendingVariant(null);
    setSelectedVoice("");
    setSwitchFailed(false);
  };

  return {
    modalStep,
    switchFailed,
    pendingVariant,
    selectedVoice,
    playingId,
    currentAudioRef,
    setSelectedVoice,
    handleVariantClick,
    applySwitch,
    playPreview,
    closeModal,
  };
}

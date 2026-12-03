/**
 * src/hooks/onboarding/usePlacementResultModals.ts
 *
 * Modais do fim do placement: quando o teste termina com um nível estimado,
 * mostra o modal "a calcular" durante `MODAL_LOADING_DURATION` e depois o
 * modal com o resultado. Cada um aparece uma única vez por montagem.
 */
import { useEffect, useRef, useState } from "react";
import { MODAL_LOADING_DURATION } from "../../components/common/Modal";

/** As três condições que têm de ser todas verdadeiras para os modais abrirem. */
interface UsePlacementResultModalsParams {
  /** O chat está em modo de avaliação. */
  isAssessmentMode: boolean;
  /** O teste chegou ao fim. */
  placementCompleted: boolean;
  /** Nível estimado; null enquanto não houver resultado. */
  estimatedLevel: string | null;
}

/** Qual dos dois modais está à vista; nunca os dois ao mesmo tempo. */
interface UsePlacementResultModalsReturn {
  /** O modal "a calcular" está à vista. */
  showCalculatingModal: boolean;
  /** O modal do resultado está à vista. */
  showResultModal: boolean;
}

/**
 * Uma referência marca que a sequência já arrancou, por isso ela corre uma
 * só vez por montagem, mesmo que as condições voltem a mudar. Desmontar a
 * meio cancela o contador.
 */
export function usePlacementResultModals({
  isAssessmentMode,
  placementCompleted,
  estimatedLevel,
}: UsePlacementResultModalsParams): UsePlacementResultModalsReturn {
  const [showCalculatingModal, setShowCalculatingModal] = useState(false);
  const [showResultModal, setShowResultModal] = useState(false);
  const placementModalShown = useRef(false);

  useEffect(() => {
    if (
      !isAssessmentMode ||
      !placementCompleted ||
      !estimatedLevel ||
      placementModalShown.current
    )
      return;

    placementModalShown.current = true;
    setShowCalculatingModal(true);

    const t = setTimeout(() => {
      setShowCalculatingModal(false);
      setShowResultModal(true);
    }, MODAL_LOADING_DURATION);

    return () => clearTimeout(t);
  }, [isAssessmentMode, placementCompleted, estimatedLevel]);

  return { showCalculatingModal, showResultModal };
}

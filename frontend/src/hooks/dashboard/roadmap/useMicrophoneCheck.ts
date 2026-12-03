/**
 * src/hooks/dashboard/roadmap/useMicrophoneCheck.ts
 *
 * Verificação do microfone antes de começar uma avaliação com Speaking:
 * confirma que o browser consegue gravar (getUserMedia e MediaRecorder, o que
 * as respostas de Speaking usam), pede permissão e liberta logo o microfone.
 * Um browser sem suporte é avisado aqui, uma vez, antes de a avaliação
 * começar, e não dentro dos exercícios.
 */
import { useState } from "react";

/** Motivo por que a avaliação não pode começar. */
export type MicrophoneProblem =
  /** O browser não tem getUserMedia ou MediaRecorder: não consegue gravar. */
  | "unsupported"
  /** Não há nenhum microfone ligado (NotFoundError). */
  | "notFound"
  /** A permissão foi recusada ou o microfone não respondeu. */
  | "denied";

/** Estado da verificação: em curso, concluída com sucesso ou o problema encontrado. */
export type MicrophoneStatus = "idle" | "checking" | "granted" | MicrophoneProblem;

/** Estado e acção da verificação do microfone. */
interface MicrophoneCheck {
  /** Em que ponto está a verificação. */
  micStatus: MicrophoneStatus;
  /** Problema da última verificação, ou null se não houve nenhum. */
  micProblem: MicrophoneProblem | null;
  /** Pede acesso ao microfone; devolve true quando é concedido. */
  requestMicPermission: () => Promise<boolean>;
}

/**
 * Guarda o estado da verificação. Cada chamada a `requestMicPermission` abre
 * o microfone, pára logo as pistas que ele devolve e classifica a falha, se
 * houver.
 */
export function useMicrophoneCheck(): MicrophoneCheck {
  const [micStatus, setMicStatus] = useState<MicrophoneStatus>("idle");

  const requestMicPermission = async (): Promise<boolean> => {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setMicStatus("unsupported");
      return false;
    }
    setMicStatus("checking");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: true,
      });
      stream.getTracks().forEach((track) => track.stop());
      setMicStatus("granted");
      return true;
    } catch (error) {
      const name = (error as { name?: string } | null)?.name;
      setMicStatus(name === "NotFoundError" || name === "DevicesNotFoundError" ? "notFound" : "denied");
      return false;
    }
  };

  const micProblem =
    micStatus === "unsupported" || micStatus === "notFound" || micStatus === "denied" ? micStatus : null;

  return { micStatus, micProblem, requestMicPermission };
}

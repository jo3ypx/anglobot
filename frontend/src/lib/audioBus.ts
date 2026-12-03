/**
 * src/lib/audioBus.ts
 *
 * Um só áudio a tocar de cada vez na app.
 *
 * Os leitores de áudio estão espalhados por vários sítios — a ficha de
 * conteúdo, o áudio do step, o exame, o Practice, a transcrição, a leitura em
 * voz alta das mensagens e a voz do browser no painel de leitura — e este
 * módulo é o único ponto onde sabem uns dos outros.
 *
 * Quem começa a tocar chama `claimAudio` com a sua função de parar: o áudio
 * anterior é parado. Quem pára ou acaba chama `releaseAudio`. Sair de um step,
 * de um exercício ou de uma página chama `stopAllAudio`.
 *
 * Uso num elemento <audio>:
 *   const bus = useExclusiveAudio(audioRef);
 *   <audio onPlay={bus.claim} onPause={bus.release} onEnded={bus.release} />
 *
 * Uso numa fonte que não é um elemento (a voz do browser, um clip partilhado):
 *   claimAudio(stop);   // stop pára essa fonte
 *   releaseAudio(stop); // quando acaba
 */
import { useCallback, useEffect } from "react";

/** Função que pára uma fonte de áudio. */
export type AudioStopper = () => void;

/** A fonte a tocar neste momento, se houver. */
let current: AudioStopper | null = null;

/**
 * Regista a fonte que vai começar a tocar e pára a anterior. Chamar sempre
 * antes de (ou ao mesmo tempo que) começar a tocar.
 */
export function claimAudio(stop: AudioStopper): void {
  if (current && current !== stop) {
    const previous = current;
    // Limpar antes de parar: o `stop` da fonte anterior costuma chamar
    // releaseAudio, e assim não apaga o registo da fonte nova.
    current = null;
    previous();
  }
  current = stop;
}

/**
 * Há alguma fonte a tocar agora? O relógio de estudo conta o tempo em que o
 * aluno está a ouvir como tempo de estudo, mesmo sem tocar em nada
 * (lib/studyClock.ts).
 */
export function isAudioPlaying(): boolean {
  return current !== null;
}

/** Larga o registo de uma fonte que parou ou acabou. Não pára mais nada. */
export function releaseAudio(stop: AudioStopper): void {
  if (current === stop) current = null;
}

/**
 * Pára tudo o que esteja a tocar, incluindo a voz do browser (que pode estar a
 * ler sem ser através de uma fonte registada). Usar ao sair de um step, de um
 * exercício, de um modal ou de uma página.
 */
export function stopAllAudio(): void {
  const previous = current;
  current = null;
  previous?.();
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
}

/**
 * Liga um elemento <audio> ao barramento: `claim` no onPlay, `release` no
 * onPause e no onEnded. Ao desmontar, o elemento é parado e o registo largado,
 * para o som não continuar depois de o componente sair do ecrã.
 */
export function useExclusiveAudio(
  ref: React.RefObject<HTMLAudioElement | null>,
): { claim: () => void; release: () => void } {
  // A função de parar tem de ser a mesma durante toda a vida do componente: é
  // ela que identifica esta fonte no barramento. O `ref` é estável, por isso
  // o useCallback devolve sempre a mesma função.
  const stop = useCallback(() => {
    const element = ref.current;
    if (element && !element.paused) element.pause();
  }, [ref]);

  const claim = useCallback(() => claimAudio(stop), [stop]);
  const release = useCallback(() => releaseAudio(stop), [stop]);

  useEffect(
    () => () => {
      stop();
      releaseAudio(stop);
    },
    [stop],
  );

  return { claim, release };
}

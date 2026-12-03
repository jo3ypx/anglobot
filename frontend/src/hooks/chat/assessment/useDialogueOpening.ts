/**
 * src/hooks/chat/assessment/useDialogueOpening.ts
 *
 * Fala de abertura da tarefa colaborativa do Speaking, pedida a
 * `/api/exam/speaking/dialogue/` com a transcrição vazia (services/exam/exam.py:
 * exam_speaking_dialogue_turn).
 *
 * No guião da Cambridge é o interlocutor que abre a tarefa. Sem isto, o cartão
 * aparecia em silêncio e o candidato gastava o relógio da parte a perceber que
 * era ele a falar primeiro.
 *
 * Pede uma vez por secção, guardada numa referência: o efeito corre duas vezes
 * no modo estrito do React, e o pedido ao modelo não se repete por isso. Uma
 * falha não interrompe nada — fica a tarefa sem abertura, como estava antes.
 */

import { useEffect, useRef } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";

/**
 * Pede a abertura da secção e entrega-a a `onOpening`.
 *
 * @param sessionId  Sessão em curso.
 * @param sectionKey Secção a abrir; mudar de secção pede uma abertura nova.
 * @param cardTitle  Título do cartão ou da situação em discussão.
 * @param cardBullets Aspectos do cartão, quando os há.
 * @param skip       Não pedir (a secção já tem turnos, de um refresh ou de uma
 *                   volta atrás).
 * @param onOpening  Recebe o texto da abertura.
 */
export function useDialogueOpening({
  sessionId,
  sectionKey,
  cardTitle,
  cardBullets,
  skip,
  onOpening,
}: {
  sessionId: number | null;
  sectionKey: string;
  cardTitle: string;
  cardBullets?: string[];
  skip: boolean;
  onOpening: (text: string) => void;
}): void {
  const authFetch = useAuthFetch();
  /** Secções já pedidas, para o pedido não se repetir. */
  const askedRef = useRef<Set<string>>(new Set());
  const onOpeningRef = useRef(onOpening);
  useEffect(() => {
    onOpeningRef.current = onOpening;
  });

  useEffect(() => {
    if (skip || askedRef.current.has(sectionKey)) return;
    askedRef.current.add(sectionKey);

    let cancelled = false;
    const open = async () => {
      try {
        const res = await authFetch("/api/exam/speaking/dialogue/", {
          method: "POST",
          json: {
            session_id: sessionId,
            card_title: cardTitle,
            card_bullets: cardBullets ?? [],
            transcript: "",
            history: [],
          },
        });
        const data = res.ok ? await res.json() : null;
        if (!cancelled && data?.reply) onOpeningRef.current(String(data.reply));
      } catch {
        // Sem abertura: a tarefa fica como estava antes de ela existir.
      }
    };
    void open();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sectionKey, skip, sessionId]);
}

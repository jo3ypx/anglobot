/**
 * src/components/common/LiveAnnouncer.tsx
 *
 * Anuncia as falas novas do bot: uma região viva própria
 * (`aria-live="polite"`), escondida, que diz só o texto novo — a lista das
 * mensagens não é ela própria uma região viva, para o leitor de ecrã não reler
 * a conversa inteira.
 *
 * As falas que já estavam no primeiro render (abrir a página, retomar, rever)
 * não se anunciam; cada fala nova anuncia-se uma vez. O texto vai sem as marcas
 * de negrito do markdown.
 */
import React, { useEffect, useRef, useState } from "react";

/** Uma fala candidata a ser anunciada. */
export interface Announcement {
  /** Identificador estável da fala; é por ele que se sabe se já foi anunciada. */
  id: string | number;
  /** Texto da fala, com as marcas de negrito do markdown ainda lá. */
  text: string;
}

/**
 * Guarda os identificadores já vistos: os do primeiro render entram sem
 * serem anunciados, e a partir daí cada identificador novo é anunciado uma
 * vez. Várias falas que cheguem juntas são anunciadas numa só frase.
 *
 * Desenha um `div` invisível com a região viva; o texto é substituído de cada
 * vez, e `aria-atomic` faz o leitor ler a região inteira.
 */
export const LiveAnnouncer: React.FC<{ items: Announcement[] }> = ({ items }) => {
  const seenRef = useRef<Set<string | number> | null>(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (seenRef.current === null) {
      seenRef.current = new Set(items.map((item) => item.id));
      return;
    }
    const seen = seenRef.current;
    const fresh = items.filter((item) => !seen.has(item.id) && item.text.trim());
    if (fresh.length === 0) return;
    fresh.forEach((item) => seen.add(item.id));
    const text = fresh.map((item) => item.text.replace(/\*\*/g, "").trim()).join(" ");
    // Fora do corpo do efeito: um estado por fala nova, sem render em cascata.
    const timer = window.setTimeout(() => setMessage(text), 0);
    return () => window.clearTimeout(timer);
  }, [items]);

  return (
    <div className="sr-only" aria-live="polite" aria-atomic="true">
      {message}
    </div>
  );
};

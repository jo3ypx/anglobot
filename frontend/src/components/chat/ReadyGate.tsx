/**
 * src/components/chat/ReadyGate.tsx
 *
 * A porta de arranque do chat: os dois botões ("I'm ready" / "Give me a
 * moment") e as respostas do bot que eles provocam. A pergunta ("Are you
 * ready?") vem antes, na conversa de quem monta a porta.
 *
 * Igual nos cinco sítios onde aparece (lição com guião, placement, exame de
 * nível, Progress Check e aula de exercícios do Practice):
 *
 * - os botões aparecem **uma só vez** e ficam sempre no mesmo lugar: a porta
 *   é desenhada uma vez e não se recria a cada clique;
 * - "Give me a moment" põe a resposta do bot **por baixo** dos botões e
 *   deixa-a lá; carregar outra vez não repete a resposta, e o mesmo vale para
 *   o aviso de fullscreen recusado. Os botões voltam a ficar activos passado
 *   `REENABLE_DELAY_MS`, com a escolha destacada até lá;
 * - "I'm ready" não escreve nada na conversa: quem monta a porta começa o que
 *   vem a seguir e limpa o chat, e a porta sai do ecrã com ele.
 *
 * Nada aqui vai parar ao histórico de mensagens: as falas desta porta são do
 * momento do arranque e desaparecem com ele. O que fica guardado para a
 * revisão (só de leitura) é a conversa toda do lado de quem monta a porta.
 */
import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import ChatMessage from "./ChatMessage";
import { ReadyOptions, type ReadyOption } from "./ReadyOptions";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { scrollElementIntoContainer } from "../../lib/scrollInContainer";
import {
  FULLSCREEN_REFUSED_REPLY,
  MORE_TIME_REPLY,
} from "../../hooks/chat/readyOptionMessages";

/* ─── TYPES ────────────────────────────────────────────────────────────────── */

/**
 * O que aconteceu ao clique, decidido por quem monta a porta:
 * - "started": arrancou — a porta fecha-se e o chat é limpo por quem a monta;
 * - "more_time": o aluno pediu mais tempo;
 * - "fullscreen_refused": o browser recusou o ecrã inteiro;
 * - "retry": não arrancou e não há nada a dizer aqui (o erro é mostrado fora).
 */
export type ReadyGateOutcome =
  | "started"
  | "more_time"
  | "fullscreen_refused"
  | "retry";

/** Respostas do bot, por desfecho. "started" e "retry" não respondem. */
const GATE_REPLIES = {
  more_time: MORE_TIME_REPLY,
  fullscreen_refused: FULLSCREEN_REFUSED_REPLY,
} as const;

/** Desfechos que o bot responde. */
type GateReplyKind = keyof typeof GATE_REPLIES;

/** Tempo até os botões voltarem a ficar activos depois de um clique. */
const REENABLE_DELAY_MS = 800;

/** Props do `ReadyGate`. */
interface ReadyGateProps {
  /** Cor do botão de começar: "indigo" (lição, placement e Practice) ou "amber" (exame e Progress Check). */
  variant: "indigo" | "amber";
  /** Trata o clique e diz o que aconteceu; pode ser assíncrono. */
  onSelect: (option: ReadyOption) => ReadyGateOutcome | Promise<ReadyGateOutcome>;
  /** Língua da tradução das respostas do bot. */
  nativeLanguage?: string;
  /** Avatar do aluno (as bolhas do bot não o usam, mas a `ChatMessage` pede-o). */
  userAvatar?: string | null;
  /** Nomes do aluno, para as iniciais. */
  userNames?: { firstName: string; lastName: string; username: string };
  /** Voz Piper da leitura em voz alta. */
  botVoice?: string | null;
}

/* ─── COMPONENT ────────────────────────────────────────────────────────────── */

/**
 * Desenha os botões de arranque e, por baixo deles, as respostas do bot a
 * cada desfecho, uma vez cada.
 */
export const ReadyGate: React.FC<ReadyGateProps> = ({
  variant,
  onSelect,
  nativeLanguage,
  userAvatar = null,
  userNames,
  botVoice = null,
}) => {
  const { t } = useTranslation();
  const [selected, setSelected] = useState<ReadyOption | null>(null);
  const [replies, setReplies] = useState<GateReplyKind[]>([]);
  const repliesRef = useRef<HTMLDivElement>(null);

  // O componente pode sair do ecrã enquanto o `onSelect` corre (o arranque
  // fecha a porta): depois disso não se escreve mais estado nenhum.
  //
  // O `mounted` é reposto a `true` no corpo do efeito, e não só no `useRef`:
  // em StrictMode o React monta, desmonta e volta a montar, e o `useRef`
  // sobrevive a esse ciclo. Sem esta linha o ref ficava `false` para sempre,
  // o `handleSelect` saía antes de escrever a resposta do bot e antes de
  // armar o temporizador, e os botões ficavam presos no estado seleccionado.
  const mounted = useRef(true);
  const reenableTimer = useRef<number | undefined>(undefined);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      window.clearTimeout(reenableTimer.current);
    };
  }, []);

  // A resposta aparece por baixo dos botões, já fora do que o chat segue
  // sozinho: é preciso trazê-la à vista.
  useLayoutEffect(() => {
    if (!replies.length) return;
    scrollElementIntoContainer(repliesRef.current, { block: "end", behavior: "smooth" });
  }, [replies.length]);

  const handleSelect = async (option: ReadyOption) => {
    if (selected !== null) return;
    setSelected(option);

    let outcome: ReadyGateOutcome;
    try {
      outcome = await onSelect(option);
    } catch {
      // Uma falha não prevista não pode deixar os botões bloqueados para
      // sempre: o aluno fica com eles activos para tentar outra vez.
      outcome = "retry";
    }
    if (!mounted.current) return;

    if (outcome === "more_time" || outcome === "fullscreen_refused") {
      setReplies((prev) => (prev.includes(outcome) ? prev : [...prev, outcome]));
    }
    // Os botões voltam sempre a ficar activos. Quando o arranque correu bem a
    // porta já saiu do ecrã e o temporizador foi cancelado na limpeza.
    reenableTimer.current = window.setTimeout(() => {
      if (mounted.current) setSelected(null);
    }, REENABLE_DELAY_MS);
  };

  return (
    <div className="space-y-4">
      <ReadyOptions
        variant={variant}
        readyLabel={t("imReady")}
        moreTimeLabel={t("giveMeAMoment")}
        selectedOption={selected}
        onSelect={(option) => void handleSelect(option)}
      />
      {replies.length > 0 && (
        <div ref={repliesRef} className="space-y-4">
          {replies.map((kind) => (
            <ChatMessage
              key={kind}
              text={GATE_REPLIES[kind]}
              sender="ai"
              nativeLanguage={nativeLanguage}
              userAvatar={userAvatar}
              userNames={userNames}
              botVoice={botVoice}
            />
          ))}
        </div>
      )}
    </div>
  );
};

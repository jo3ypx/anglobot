/**
 * src/hooks/chat/lesson/useAsideConversation.ts
 *
 * A conversa ao lado da tarefa, num step de lição com guião. O percurso da
 * lição (falas do guião, cartões, exercícios, respostas às perguntas abertas)
 * fica numa coluna; as perguntas livres do aluno e as respostas do bot
 * (eventos `aside`) abrem-se ao lado da tarefa, só quando o aluno pergunta —
 * a tarefa não sai do sítio.
 *
 * Regras:
 * - abre quando o aluno envia uma pergunta (`ask`, com a pergunta à vista e o
 *   indicador de escrita enquanto espera) ou quando chegam eventos `aside`
 *   novos (uma pergunta feita num momento aberto que o servidor tratou como
 *   pergunta);
 * - fecha quando o step passa a outro bloco (o aluno carregou em Continuar);
 * - a conversa não se perde: `questionCount` alimenta o botão que a reabre.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { isAsideEvent, type ScriptEvent, type ScriptState } from "../../../lib/lessonScript";
import type { AsideItem } from "../../../components/chat/lesson/script/AsideConversation";
import type { MessageType } from "../../../types";

/** Eventos de uma lição com guião como mensagens da conversa ao lado. */
export function scriptAsideItems(events: ScriptEvent[]): AsideItem[] {
  const items: AsideItem[] = [];
  for (const event of events) {
    if (event.kind === "bot" || event.kind === "user") items.push({ id: event.id, kind: event.kind, text: event.text });
    else if (event.kind === "moderation") items.push({ id: event.id, kind: "moderation", moderation: event.moderation });
    else if (event.kind === "hint") items.push({ id: event.id, kind: "hint", english: event.english });
  }
  return items;
}

/** Mensagens da aula do Practice (MessageType) como mensagens da conversa ao lado. */
export function messageAsideItems(messages: MessageType[]): AsideItem[] {
  return messages.map((message): AsideItem =>
    message.notice
      ? { id: message.id, kind: "moderation", moderation: message.notice }
      : message.hint
        ? { id: message.id, kind: "hint", english: message.hint.english }
        : { id: message.id, kind: message.sender === "ai" ? "bot" : "user", text: message.text },
  );
}

/** A conversa ao lado da tarefa, onde ficam as perguntas livres do aluno. */
export interface AsideConversation {
  /** Mensagens da conversa ao lado, pela ordem. */
  events: AsideItem[];
  /** true com a conversa ao lado aberta. */
  open: boolean;
  /** Abre e fecha a conversa ao lado. */
  setOpen: (open: boolean) => void;
  /** Pergunta enviada e ainda sem resposta (aparece logo, com o indicador de escrita). */
  pending: string | null;
  /** Perguntas feitas neste step (o botão \"Perguntas (n)\"). */
  questionCount: number;
  /** O aluno enviou uma pergunta: abre a conversa e mostra-a enquanto espera. */
  ask: (text: string) => void;
  /** O pedido falhou: tira a pergunta pendente. */
  cancel: () => void;
}

/**
 * Abrir e fechar a conversa ao lado: abre quando `count` (mensagens da
 * conversa) cresce; fecha quando `resetKey` (a tarefa actual) muda. Serve as
 * lições com guião (a tarefa é o bloco) e a aula do Practice (o exercício).
 */
export function useAsideToggle(count: number, resetKey: string | null) {
  const [open, setOpen] = useState(false);
  const seen = useRef(count);
  useEffect(() => {
    if (count > seen.current) setOpenLater(setOpen, true);
    seen.current = count;
  }, [count]);
  const lastKey = useRef(resetKey);
  useEffect(() => {
    if (resetKey !== lastKey.current) setOpenLater(setOpen, false);
    lastKey.current = resetKey;
  }, [resetKey]);
  return { open, setOpen };
}

/** Muda o estado fora do corpo do efeito (regra do React: sem setState síncrono num efeito). */
function setOpenLater(setOpen: (open: boolean) => void, value: boolean) {
  queueMicrotask(() => setOpen(value));
}

/**
 * Reúne as perguntas livres de um step com guião numa conversa ao lado da
 * tarefa.
 *
 * @param events Os eventos do step; só os da conversa ao lado são usados.
 * @param state O momento do step, que diz qual é a tarefa em curso.
 */
export function useAsideConversation(events: ScriptEvent[], state: ScriptState | null): AsideConversation {
  const asideEvents = useMemo(() => events.filter(isAsideEvent), [events]);
  const [pending, setPending] = useState<string | null>(null);
  const blockId = state?.block_id ?? null;
  const { open, setOpen } = useAsideToggle(asideEvents.length, blockId);

  // Quando chega a resposta, ou quando a tarefa muda, a pergunta pendente sai.
  const answered = asideEvents.length;
  const lastAnswered = useRef(answered);
  const lastBlock = useRef(blockId);
  useEffect(() => {
    if (answered > lastAnswered.current || blockId !== lastBlock.current) queueMicrotask(() => setPending(null));
    lastAnswered.current = answered;
    lastBlock.current = blockId;
  }, [answered, blockId]);

  const ask = useCallback(
    (text: string) => {
      setPending(text);
      setOpen(true);
    },
    [setOpen],
  );
  const cancel = useCallback(() => setPending(null), []);

  const questionCount = asideEvents.filter((event) => event.kind === "user").length;
  const items = useMemo(() => scriptAsideItems(asideEvents), [asideEvents]);
  return { events: items, open, setOpen, pending, questionCount, ask, cancel };
}

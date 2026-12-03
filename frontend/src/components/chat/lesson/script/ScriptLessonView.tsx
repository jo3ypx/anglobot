/**
 * src/components/chat/lesson/script/ScriptLessonView.tsx
 *
 * A conversa de um step de lição com guião (hooks/chat/lesson/useScriptLesson.ts),
 * desenhada a partir dos eventos que o servidor guarda:
 * - falas do bot e do aluno: bolhas normais do chat (ChatMessage);
 * - cartão de ensino: uma secção da ficha de conteúdo, com "Continuar" enquanto
 *   é o bloco actual;
 * - exercício: o bloco do Practice (a mesma interface e a mesma correcção),
 *   que corrige pelo motor das lições; depois de feito, fica inteiro à vista,
 *   só de leitura, com as respostas do aluno e a correcção;
 * - momento aberto: não tem desenho próprio — a pergunta é a fala do bot e a
 *   resposta vai pela caixa do chat;
 * - imagem: desenhada pelo PictureGroupView, com os blocos que falam dela;
 * - cartão ou exercício com áudio: o leitor por cima, sem se prender ao topo; o
 *   exercício pode ter o texto de apoio ao lado das perguntas;
 * - gravação de leitura ("recording"): os botões do microfone com o texto ao
 *   lado, e "Continuar" sempre activo (gravar é opcional);
 * - parte oral e texto do aluno: os componentes do Practice (SpokenRoleplayItem,
 *   GuidedWritingItem) a falar com o motor das lições;
 * - aviso de linguagem ofensiva e pista de voltar ao inglês ("Podes dizer: …",
 *   com o botão que põe a frase na caixa de texto), na língua da interface;
 * - resumo: o que o código contou, na língua da interface, com o botão que
 *   conclui o step.
 *
 * Ritmo: o que chega do servidor aparece um a um — cada fala do bot depois do
 * indicador de escrita, com uma pausa pelo tamanho, e o cartão ou o exercício
 * só depois da fala que o apresenta. Ao abrir (ou rever), aparece tudo de uma vez.
 *
 * Scroll: só no contentor do chat (lib/scrollInContainer.ts) — nunca na página.
 */
import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { OpenAnswerNote } from "../OpenAnswerNote";
import ChatMessage from "../../ChatMessage";
import { ReadyGate } from "../../ReadyGate";
import { TypingIndicator } from "../../TypingIndicator";
import { PracticeExerciseBlock } from "../../../dashboard/practice/bank/PracticeExerciseBlock";
import { ReferenceSheetSection, SheetBlocks } from "../../../common/reference/ReferenceSheetSection";
import { SpeechVoiceContext, defaultVoice } from "../../../../lib/speechVoice";
import { useSavedSections } from "../../../../hooks/dashboard/practice/useSavedSections";
import { LiveAnnouncer } from "../../../common/LiveAnnouncer";
import { SavedSectionsError } from "../../../common/reference/SaveSectionButton";
import { SavedSectionsContext } from "../../../../hooks/dashboard/practice/savedSectionsContext";
import { PracticeAudioPlayer } from "../../../dashboard/practice/bank/PracticeAudioPlayer";
import { SpokenRoleplayItem } from "../../../dashboard/practice/bank/SpokenRoleplayItem";
import type { LLMHistoryEntry } from "../../../../types";
import { GuidedWritingItem } from "../../../dashboard/practice/bank/GuidedWritingItem";
import { API_BASE_URL, LESSON_MEDIA_PATH } from "../../../../lib/api";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import { plainText, renderBold } from "../../assessment/utils/markdown";
import { scrollableAncestor, scrollElementIntoContainer } from "../../../../lib/scrollInContainer";
import { pictureGroups } from "../../../../lib/pictureGroups";
import { PictureGroupView } from "./PictureGroupView";
import type { BankExercise, GradeResult, SpokenSummary, SpokenTurn, WritingFeedback } from "../../../../lib/practiceBank";
import { revealDelay, type SheetBlock, type ScriptEvent, type ScriptState } from "../../../../lib/lessonScript";
import { LanguageHintBox, ModerationNoticeBox, OpenSuggestions } from "./ScriptNotices";
import { RecordingBlock } from "./RecordingBlock";

/**
 * Falas do bot à volta do arranque, em inglês como o resto da conversa (o
 * aluno traduz com o botão da mensagem): o objectivo do step vem do guião,
 * também em inglês, e juntá-los evita misturar as duas línguas na mesma frase.
 *
 * A ordem do arranque é: boas-vindas e *can do* → "Are you ready?" → botões →
 * as falas de abertura do guião → o objectivo → a primeira tarefa. A pergunta
 * fica antes dos botões porque é o que eles respondem; o objectivo fica do
 * outro lado, já dentro do step.
 */
const READY_QUESTION = "Are you ready?";
const STEP_ABOUT_PREFIX = "In this part you'll learn to";

/** Props do `ScriptLessonView`. */
interface ScriptLessonViewProps {
  /** Os eventos do guião já produzidos, pela ordem em que saíram. */
  events: ScriptEvent[];
  /** Estado actual do guião (bloco em curso, o que se espera); null antes de carregar. */
  state: ScriptState | null;
  /** Há um pedido ao servidor a decorrer; bloqueia as acções. */
  busy: boolean;
  /** Indicador de escrita no percurso (false quando a espera é de uma pergunta, na conversa ao lado). */
  typing?: boolean;
  /** O carregamento do step falhou; mostra o aviso e o botão de repetir. */
  failed: boolean;
  /** Repete o carregamento do step. */
  onRetry: () => void;
  /** Código da unidade. */
  unitId: string;
  /** Nível CEFR da unidade. */
  level: string;
  /** Variante do inglês da conta. */
  variant: "UK" | "US";
  /** Step da lição ("vocabulary", "reading", …). */
  stepId: string;
  /** Só leitura (rever uma lição feita): sem botões de continuar nem de concluir. */
  readOnly: boolean;
  /** Avança o guião para o bloco seguinte. */
  onContinue: (blockId: string) => void;
  /** Envia as respostas de um exercício e devolve a correcção. */
  onGrade: (blockId: string, answers: Record<string, string>, attempt: "first" | "retry") => Promise<GradeResult>;
  /** Envia uma fala do aluno e devolve a resposta do bot. */
  onSpokenTurn: (blockId: string, phase: number, transcript: string, history: LLMHistoryEntry[]) => Promise<SpokenTurn>;
  /** Fecha um bloco oral e devolve o resumo da conversa. */
  onSpokenFinish: (blockId: string, transcripts: Record<string, string>) => Promise<SpokenSummary>;
  /** Envia um texto escrito e devolve o feedback. */
  onWritingFeedback: (blockId: string, text: string, stage: "first" | "rewrite") => Promise<WritingFeedback>;
  /** Põe uma frase na caixa de texto (a versão inglesa da pista de língua). */
  onUseSentence: (text: string) => void;
  /** Uma acção a meio do step falhou (aviso; a conversa fica). */
  actionFailed: boolean;
  /** Fecha o aviso da acção falhada. */
  onDismissActionFailed: () => void;
  /** Conclui o step a partir do resumo final. */
  onFinish: (event: Extract<ScriptEvent, { kind: "summary" }>) => void;
  /** Língua da tradução das mensagens. */
  nativeLanguage: string;
  /** Avatar do aluno; sem ele, as bolhas mostram as iniciais. */
  userAvatar: string | null;
  /** Nomes do aluno, para as iniciais. */
  userNames: { firstName: string; lastName: string; username: string };
  /** Voz Piper da leitura em voz alta. */
  botVoice: string | null;
  /**
   * Avisa quem monta o step quando a porta de arranque aparece e desaparece.
   * Serve para a caixa de texto ficar desligada enquanto ela está à vista: a
   * porta é a única coisa a fazer nesse momento.
   */
  onGateChange?: (visible: boolean) => void;
}

/** Classes do botão de acção principal dos blocos do guião. */
const PRIMARY_BUTTON =
  "min-h-11 rounded-xl bg-indigo-700 px-5 text-sm font-black uppercase tracking-wider text-white hover:bg-indigo-800 disabled:cursor-not-allowed disabled:bg-black/20 disabled:text-white/80";

/** Skill do step, para o bloco do Practice (rótulos e gravações). */
const STEP_SKILL: Record<string, BankExercise["skill"]> = {
  lesson_intro: "vocabulary",
  vocabulary: "vocabulary",
  grammar_in_context: "grammar",
  reading: "reading",
  listening: "listening",
  speaking: "speaking",
  writing: "writing",
};

/** URL completo de um ficheiro da pasta de média das lições. */
const lessonMedia = (path: string) => `${API_BASE_URL}${LESSON_MEDIA_PATH}/${path}`;

/**
 * Leva o foco para um bloco novo da conversa: o primeiro campo por preencher,
 * ou o título, ou o próprio bloco. Sem scroll: o scroll é do efeito.
 */
function focusNewBlock(block: HTMLElement): void {
  const field = block.querySelector<HTMLElement>(
    "input:not([disabled]):not([type=hidden]), textarea:not([disabled]), select:not([disabled])",
  );
  const heading = block.querySelector<HTMLElement>("h2, h3, h4");
  const target = field ?? heading ?? block;
  if (target !== field && !target.hasAttribute("tabindex")) target.setAttribute("tabindex", "-1");
  target.focus({ preventScroll: true });
}

/**
 * Desenha o percurso do step: os eventos do guião pela ordem em que saíram, o
 * bloco em curso com a sua acção, e a conversa ao lado quando o bloco a tem.
 */
export const ScriptLessonView: React.FC<ScriptLessonViewProps> = ({
  events,
  state,
  busy,
  typing = busy,
  failed,
  onRetry,
  unitId,
  level,
  variant,
  stepId,
  readOnly,
  onContinue,
  onGrade,
  onSpokenTurn,
  onSpokenFinish,
  onWritingFeedback,
  onUseSentence,
  actionFailed,
  onDismissActionFailed,
  onFinish,
  nativeLanguage,
  userAvatar,
  userNames,
  botVoice,
  onGateChange,
}) => {
  const { t } = useTranslation();
  const currentBlock = state?.waiting ? state.block_id : null;
  // O *Guardar* das secções que vêm de uma ficha.
  const savedSections = useSavedSections(variant);
  // As falas do bot, para o LiveAnnouncer.
  const botAnnouncements = useMemo(
    () =>
      events.flatMap((event) => (event.kind === "bot" && !event.aside ? [{ id: event.id, text: event.text }] : [])),
    [events],
  );

  // Ritmo: quantos eventos já estão à vista. O primeiro lote (abrir, retomar)
  // e a revisão aparecem de uma vez; depois, os novos um a um (revealDelay). Um
  // evento actualizado no lugar (o exercício com a correcção) não conta como
  // novo. O estado só muda dentro do temporizador, nunca no corpo do efeito.
  const [shown, setShown] = useState(() => events.length);
  const total = events.length;
  const visibleCount = readOnly ? total : Math.min(shown, total);
  const instant = readOnly || shown === 0;
  useEffect(() => {
    if (visibleCount >= total) return;
    const delay = instant ? 0 : revealDelay(events[visibleCount]);
    const timer = window.setTimeout(() => setShown(instant ? total : visibleCount + 1), delay);
    return () => window.clearTimeout(timer);
  }, [events, total, visibleCount, instant]);
  const revealing = visibleCount < total;

  // Arranque do step: o aluno lê as falas de abertura e diz quando está
  // pronto, como no placement, no exame e no Practice — a primeira mensagem e
  // o primeiro exercício não aparecem ao mesmo tempo.
  //
  // A porta está só no princípio de um step por fazer: a partir da primeira
  // resposta, e a rever uma lição, não aparece.
  //
  // Fecha logo a seguir à primeira fala — as boas-vindas e os *can do* da
  // unidade. O que o guião diz a abrir o step ("Right then, here we go!") já é
  // o step a começar, e fica do lado de lá da porta.
  const firstTaskAt = events.findIndex((event) => event.kind !== "bot");
  const firstTaskIndex = firstTaskAt > 0 ? 1 : firstTaskAt;
  // O objectivo do step é dito **a seguir** à primeira fala do step em si — a
  // que o guião diz a abrir ("Right then, here we go!") —, já do lado de lá da
  // porta e com as boas-vindas fora do ecrã. A ordem depois do "I'm ready" é:
  // a fala de abertura do guião, o objectivo, e o resto.
  const objectiveAfter = firstTaskAt > 0 ? firstTaskIndex : -1;
  const atStepStart = !readOnly && !state?.done && (state?.progress.done ?? 0) === 0;
  const [readyPressed, setReadyPressed] = useState(false);
  const gateOpen = readyPressed || !atStepStart || firstTaskIndex <= 0;
  const shownCount = gateOpen ? visibleCount : Math.min(visibleCount, firstTaskIndex);
  // Depois do "I'm ready", as falas que estavam antes da porta (as boas-vindas
  // ao step e os *can do* da unidade) saem do ecrã: a conversa fica a começar
  // na lição em si, como no placement, no exame e no Progress Check, que
  // limpam o chat ao arrancar. Só esconde quando a porta foi usada aqui — a
  // rever uma lição, ou a retomar um step a meio, aparece tudo, e o que está
  // guardado no servidor nunca é tocado.
  const hiddenBefore = readyPressed ? Math.max(firstTaskIndex, 0) : 0;
  // A porta está à vista quando ainda não foi usada e as falas de abertura
  // acabaram de ser lidas. Quem monta o step precisa de o saber para desligar
  // a caixa de texto enquanto ela lá estiver; o aviso vai num efeito, porque
  // escrever estado do pai durante o render encadeia renders.
  const gateVisible = !gateOpen && shownCount >= firstTaskIndex && !revealing;
  const onGateChangeRef = useRef(onGateChange);
  useEffect(() => {
    onGateChangeRef.current = onGateChange;
  });
  useEffect(() => {
    onGateChangeRef.current?.(gateVisible);
  }, [gateVisible]);
  // Sair do step com a porta aberta não pode deixar a caixa de texto presa.
  useEffect(() => () => onGateChangeRef.current?.(false), []);
  // Texto do objectivo, tal como o guião o traz.
  const objective = state?.objective ? state.objective.trim() : "";

  // Scroll, só no contentor do chat: no primeiro lote, para o fim da conversa;
  // depois, cada evento que aparece fica à vista — um evento alto (cartão,
  // exercício) pelo topo, os outros pelo fundo.
  const eventRefs = useRef<Map<number, HTMLDivElement>>(new Map());
  const seenCount = useRef(0);
  useLayoutEffect(() => {
    const previous = seenCount.current;
    seenCount.current = visibleCount;
    if (visibleCount === 0 || visibleCount <= previous) return;
    const last = eventRefs.current.get(events[visibleCount - 1].id);
    if (previous === 0) {
      scrollElementIntoContainer(last, { block: "end" });
      return;
    }
    if (!last) return;
    const container = scrollableAncestor(last);
    const tall = container ? last.getBoundingClientRect().height > container.clientHeight * 0.6 : false;
    scrollElementIntoContainer(last, { block: tall ? "start" : "end", behavior: "smooth" });
    // O foco acompanha a conversa: um bloco novo que não é
    // uma fala do bot (cartão, exercício, momento aberto) recebe o foco; uma
    // fala do bot só o recebe se o foco se perdeu (o botão carregado
    // desapareceu) — senão é o LiveAnnouncer que a diz. Ao abrir, retomar ou
    // rever, o foco fica no início (previous === 0 saiu acima).
    if (readOnly) return;
    const lost = !document.activeElement || document.activeElement === document.body || !document.activeElement.isConnected;
    if (events[visibleCount - 1].kind === "bot" && !lost) return;
    focusNewBlock(last);
  }, [visibleCount, events, readOnly]);

  const continueButton = (blockId: string) =>
    readOnly ? null : (
      <button type="button" className={PRIMARY_BUTTON} disabled={busy} onClick={() => onContinue(blockId)}>
        {t("scriptContinue")}
      </button>
    );

  const bankExercise = (exerciseType: string, content: BankExercise["content"]): BankExercise => ({
    id: 0,
    unit_code: unitId,
    level,
    skill: STEP_SKILL[stepId] ?? "vocabulary",
    exercise_type: exerciseType,
    media_folder: "",
    content,
  });

  const referenceFor = (blocks: SheetBlock[] | null | undefined) =>
    blocks && blocks.length
      ? {
          node: <SheetBlocks blocks={blocks} />,
          label: blocks.every((block) => block.type === "image") ? t("scriptPictureView") : t("readingTextView"),
        }
      : null;

  const renderEvent = (event: ScriptEvent) => {
    switch (event.kind) {
      case "bot":
      case "user":
        return (
          <React.Fragment key={event.id}>
            <ChatMessage
              text={event.text}
              sender={event.kind === "bot" ? "ai" : "user"}
              nativeLanguage={nativeLanguage}
              userAvatar={userAvatar}
              userNames={userNames}
              botVoice={botVoice}
            />
            {event.kind === "bot" && <OpenAnswerNote judgement={event.judgement} />}
          </React.Fragment>
        );
      case "card": {
        const isCurrent = currentBlock === event.block_id && state?.waiting === "card";
        return (
          <section
            key={event.id}
            aria-labelledby={`script-card-${event.id}`}
            className="rounded-2xl border border-white/15 bg-black/20 p-4 sm:p-6"
          >
            {event.audio && (
              <div className="mb-4">
                <PracticeAudioPlayer src={lessonMedia(event.audio)} playsAllowed={0} unlimited showUnlimited={false} />
              </div>
            )}
            <ReferenceSheetSection
              section={event.card}
              headingId={`script-card-${event.id}`}
              saveRef={
                event.card.sheet && event.card.section_id
                  ? { unit_code: unitId, skill: event.card.sheet, section: event.card.section_id }
                  : undefined
              }
            />
            {isCurrent && <div className="mt-5 flex justify-end">{continueButton(event.block_id)}</div>}
          </section>
        );
      }
      case "exercise": {
        const isCurrent = currentBlock === event.block_id && state?.waiting === "exercise";
        const topic = plainText(event.content.topic);
        if (!isCurrent && event.grade && event.answers) {
          // Exercício feito: inteiro, só de leitura, com as respostas e a correcção.
          return (
            <section key={event.id} aria-label={topic} className="rounded-2xl border border-white/15 bg-black/20 p-4 sm:p-6">
              {event.audio && (
                <div className="mb-4">
                  <PracticeAudioPlayer src={lessonMedia(event.audio)} playsAllowed={0} unlimited showUnlimited={false} />
                </div>
              )}
              <PracticeExerciseBlock
                readOnly={readOnly}
                exercise={bankExercise(event.exercise_type, event.content)}
                variant={variant}
                onNext={() => undefined}
                onBack={() => undefined}
                finalActions={<span />}
                reference={referenceFor(event.reference)}
                initial={{ answers: event.answers, grade: event.grade, score: event.result }}
              />
            </section>
          );
        }
        if (!isCurrent) {
          // Exercício passado sem a correcção guardada (conversas antigas): o tema e a pontuação.
          return (
            <div key={event.id} className="flex items-center gap-3 rounded-2xl border border-white/15 bg-black/20 px-4 py-3 text-white">
              <span lang="en" className="font-bold">
                {renderBold(event.content.topic)}
              </span>
              {event.result && (
                <span className="ml-auto text-sm text-white/90">
                  {t("scriptExerciseScore")
                    .replace("{correct}", String(event.result.correct))
                    .replace("{total}", String(event.result.total))}
                </span>
              )}
            </div>
          );
        }
        if (state?.exercise_final && event.grade && event.answers) {
          // Recarregado depois da correcção final: o exercício feito e "Continuar".
          return (
            <section key={event.id} aria-label={topic} className="rounded-2xl border border-white/15 bg-black/20 p-4 sm:p-6">
              <PracticeExerciseBlock
                readOnly={readOnly}
                exercise={bankExercise(event.exercise_type, event.content)}
                variant={variant}
                onNext={() => onContinue(event.block_id)}
                onBack={() => onContinue(event.block_id)}
                finalActions={continueButton(event.block_id)}
                reference={referenceFor(event.reference)}
                initial={{ answers: event.answers, grade: event.grade, score: event.result }}
              />
            </section>
          );
        }
        return (
          <section
            key={event.id}
            aria-label={topic}
            className="rounded-2xl border border-white/15 bg-black/20 p-4 sm:p-6"
          >
            {event.audio && (
              <div className="mb-4">
                <PracticeAudioPlayer
                  src={lessonMedia(event.audio)}
                  playsAllowed={event.plays ?? 0}
                  unlimited={!event.plays}
                  showUnlimited={false}
                />
              </div>
            )}
            <PracticeExerciseBlock
              readOnly={readOnly}
              exercise={bankExercise(event.exercise_type, event.content)}
              variant={variant}
              onNext={() => onContinue(event.block_id)}
              onBack={() => onContinue(event.block_id)}
              gradeRequest={(answers, attempt) => onGrade(event.block_id, answers, attempt)}
              finalActions={continueButton(event.block_id)}
              reference={referenceFor(event.reference)}
            />
          </section>
        );
      }
      case "recording": {
        // Gravação de leitura: o mesmo hook do painel do fluxo antigo, agora
        // dentro da conversa (um step com guião não tem painel lateral).
        const isCurrent = currentBlock === event.block_id && state?.waiting === "recording";
        return (
          <RecordingBlock
            key={event.id}
            unitId={unitId}
            variant={variant}
            blockId={event.block_id}
            step={stepId}
            reference={event.reference}
            isCurrent={isCurrent}
            action={isCurrent ? continueButton(event.block_id) : null}
          />
        );
      }
      case "spoken": {
        const isCurrent = currentBlock === event.block_id && state?.waiting === "spoken";
        return (
          <section
            key={event.id}
            aria-label={plainText(event.content.topic)}
            className="space-y-5 rounded-2xl border border-white/15 bg-black/20 p-4 sm:p-6"
          >
            <p lang="en" className="text-lg font-semibold leading-relaxed text-white">
              {renderBold(event.content.instructions)}
            </p>
            <SpokenRoleplayItem
              exercise={bankExercise(event.exercise_type, event.content)}
              variant={variant}
              step={stepId}
              onNext={() => onContinue(event.block_id)}
              onBack={() => onContinue(event.block_id)}
              initialSummary={event.summary}
              requests={{
                turn: (phase, transcript, history) => onSpokenTurn(event.block_id, phase, transcript, history),
                finish: (transcripts) => onSpokenFinish(event.block_id, transcripts),
              }}
              finalActions={isCurrent ? continueButton(event.block_id) : <span />}
            />
          </section>
        );
      }
      case "writing": {
        const isCurrent = currentBlock === event.block_id && state?.waiting === "writing";
        return (
          <section
            key={event.id}
            aria-label={plainText(event.content.topic)}
            className="space-y-5 rounded-2xl border border-white/15 bg-black/20 p-4 sm:p-6"
          >
            <p lang="en" className="text-lg font-semibold leading-relaxed text-white">
              {renderBold(event.content.instructions)}
            </p>
            <GuidedWritingItem
              exercise={bankExercise(event.exercise_type, event.content)}
              variant={variant}
              onNext={() => onContinue(event.block_id)}
              onBack={() => onContinue(event.block_id)}
              model={event.reference?.length ? <SheetBlocks blocks={event.reference} /> : undefined}
              initial={event.text && event.feedback ? { text: event.text, feedback: event.feedback } : null}
              feedbackRequest={(text, stage) => onWritingFeedback(event.block_id, text, stage)}
              finalActions={isCurrent ? continueButton(event.block_id) : <span />}
            />
          </section>
        );
      }
      case "moderation":
        return <ModerationNoticeBox key={event.id} notice={event.moderation} />;
      case "hint":
        return (
          <LanguageHintBox
            key={event.id}
            english={event.english}
            onUse={readOnly || state?.done ? undefined : onUseSentence}
          />
        );
      case "open": {
        // O momento aberto não tem desenho próprio (a pergunta é a fala do bot
        // e a resposta vai pela caixa). Só as sugestões do guião aparecem, e
        // apenas enquanto é a vez deste bloco.
        const isCurrent = currentBlock === event.block_id && state?.waiting === "open";
        const suggestions = event.suggestions ?? [];
        if (readOnly || state?.done || !isCurrent || !suggestions.length) return null;
        return <OpenSuggestions key={event.id} suggestions={suggestions} onUse={onUseSentence} />;
      }
      case "summary":
        // Só o botão. A despedida do bot já veio na bolha de cima (o motor
        // emite-a como fala antes do evento de resumo) e o relatório aparece
        // no modal de conclusão: escrever o mesmo texto outra vez aqui punha-o
        // duas vezes seguidas no ecrã. Sem o botão não há nada a desenhar.
        if (readOnly) return null;
        return (
          <section
            key={event.id}
            aria-labelledby={`script-summary-${event.id}`}
            className="flex justify-end rounded-2xl border border-emerald-200/30 bg-emerald-500/10 p-4 sm:p-6"
          >
            <h3 id={`script-summary-${event.id}`} className="sr-only">
              {t("scriptSummaryTitle")}
            </h3>
            <button type="button" className={PRIMARY_BUTTON} onClick={() => onFinish(event)}>
              {t("scriptFinishStep")}
            </button>
          </section>
        );
      default:
        return null;
    }
  };

  return (
    <SpeechVoiceContext.Provider value={botVoice ?? defaultVoice(variant)}>
    <SavedSectionsContext.Provider value={savedSections}>
    <SavedSectionsError />
    {/* As falas novas do bot anunciadas uma vez; a revisão não anuncia. */}
    {!readOnly && <LiveAnnouncer items={botAnnouncements} />}
    <div className="space-y-4">
      {/* Os eventos saem em troços: um por fotografia, com os blocos que falam
          dela (lib/pictureGroups.ts). É o troço que dá à fotografia um sítio
          onde ficar à vista — coluna ao lado no ecrã largo, barra presa ao topo
          no estreito — e que a faz desaparecer quando o assunto muda. */}
      {pictureGroups(events.slice(0, shownCount)).map((group) => {
        const corpo = group.events.map((event, offset) => {
          const index = group.start + (group.picture ? 1 : 0) + offset;
          // As falas de antes da porta, depois do "I'm ready": fora do ecrã.
          if (index < hiddenBefore) return null;
          const node = renderEvent(event);
          if (!node) return null;
          return (
            <React.Fragment key={event.id}>
              <div
                className="scroll-mt-4 focus:outline-none"
                ref={(element) => {
                  if (element) eventRefs.current.set(event.id, element);
                  else eventRefs.current.delete(event.id);
                }}
              >
                {node}
              </div>
              {/* O objectivo do step, logo a seguir à fala com que o guião abre
                  o step e já depois de o aluno ter dito que está pronto. A rever
                  uma lição não aparece: quem revê já a fez. */}
              {!readOnly && gateOpen && objective && index === objectiveAfter && (
                <ChatMessage
                  text={`${STEP_ABOUT_PREFIX} ${objective}`}
                  sender="ai"
                  nativeLanguage={nativeLanguage}
                  userAvatar={userAvatar}
                  userNames={userNames}
                  botVoice={botVoice}
                />
              )}
            </React.Fragment>
          );
        });

        if (!group.picture) return <React.Fragment key={`troco-${group.start}`}>{corpo}</React.Fragment>;
        if (group.start < hiddenBefore) return null;
        return (
          <PictureGroupView
            key={group.picture.id}
            image={lessonMedia(group.picture.image)}
            alt={group.picture.alt}
            registerRef={(element) => {
              if (element) eventRefs.current.set(group.picture!.id, element);
              else eventRefs.current.delete(group.picture!.id);
            }}
          >
            {corpo}
          </PictureGroupView>
        );
      })}
      {/* Falas de abertura lidas: o step só começa quando o aluno quiser. */}
      {gateVisible && (
        <div className="space-y-4">
          <ChatMessage
            text={READY_QUESTION}
            sender="ai"
            nativeLanguage={nativeLanguage}
            userAvatar={userAvatar}
            userNames={userNames}
            botVoice={botVoice}
          />
          <ReadyGate
            variant="indigo"
            onSelect={(option) => {
              if (option !== "ready") return "more_time";
              setReadyPressed(true);
              return "started";
            }}
            nativeLanguage={nativeLanguage}
            userAvatar={userAvatar}
            userNames={userNames}
            botVoice={botVoice}
          />
        </div>
      )}
      {(typing || revealing) && gateOpen && <TypingIndicator />}
      {actionFailed && !failed && (
        <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-rose-200/40 bg-rose-500/10 p-4 text-white">
          <p>{t("scriptActionFailed")}</p>
          <button type="button" className={PRIMARY_BUTTON} onClick={onDismissActionFailed}>
            {t("scriptOk")}
          </button>
        </div>
      )}
      {failed && (
        <div role="alert" className="space-y-3 rounded-2xl border border-rose-200/40 bg-rose-500/10 p-4 text-white">
          <p>{t("scriptLoadFailed")}</p>
          <button type="button" className={PRIMARY_BUTTON} onClick={onRetry}>
            {t("scriptTryAgain")}
          </button>
        </div>
      )}
    </div>
    </SavedSectionsContext.Provider>
    </SpeechVoiceContext.Provider>
  );
};

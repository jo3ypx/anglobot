/**
 * src/pages/dashboard/practice/Suggestions.tsx
 *
 * Cartão "Suggested for You".
 *
 * Pede a GET /api/practice/suggestions/ os exercícios do banco, cada um com o
 * motivo (rever o que correu pior, ou um exercício novo no skill mais fraco ou
 * menos praticado), e mostra-os; "Começar" abre o exercício em
 * /practice/:skill/exercises?exerciseId=N (chat de exercícios do cartão).
 *
 * São até cinco, um lugar por skill (SUGGESTION_LIMIT): com menos lugares do
 * que skills, os que vêm primeiro na ordem de prioridade tomavam-nos todos e a
 * leitura, a compreensão oral e a fala ficavam de fora quase sempre.
 *
 * O desenho é o das listas de exercícios das páginas de skill: uma linha por
 * sugestão, que é toda ela o botão que a abre. São as mesmas coisas — um
 * exercício do banco com o seu tema — e as páginas do Practice lêem-se de
 * seguida.
 *
 * Sem sugestões (ou com o pedido a falhar), abre uma conversa de free talk
 * sobre o tema do próximo exercício do banco (GET /api/practice/{grammar,
 * listening,reading}/next/, por esta ordem; practiceMode, sem progresso do
 * roadmap). Sem nada disso, estado vazio.
 */
import React, { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ChevronRight, Inbox } from "lucide-react";
import { useAuthFetch } from "../../../hooks/auth/useAuthFetch";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { PracticePageModals } from "../../../components/dashboard/practice/PracticePageModals";
import { useChatBlockGate } from "../../../hooks/chat/useChatBlockGate";
import { ActivityBusyModal } from "../../../components/chat/ActivityBusyModal";
import { useActivityLock } from "../../../hooks/system/useActivityLock";
import { ChatBlockedModal } from "../../../components/chat/ChatBlockedModal";
import { usePracticePageExit } from "../../../hooks/dashboard/practice/usePracticePageExit";
import PageTransition from "../../../components/transitions/PageTransition";
import PageHeader from "../../../components/dashboard/PageHeader";
import { PracticeCloseButton, PracticeEmptyState } from "../../../components/dashboard/practice/PracticePageExit";
import type { ChatLocationState } from "../../../types";
import { renderBold } from "../../../components/chat/assessment/utils/markdown";
import { SKILL_KEYS, suggestionReasonText, type Suggestion } from "../../../lib/suggestionReason";


/** Em que estado está a página: a pedir as sugestões, a mostrá-las, ou sem nenhuma. */
type Phase = "loading" | "list" | "empty";

/** O cartão Suggested for You: pede as sugestões do banco e desenha-as com o motivo. */
const Suggestions: React.FC = () => {
  const navigate = useNavigate();
  const authFetch = useAuthFetch();
  const { leaving, leave } = usePracticePageExit();
  const { t } = useTranslation();

  const [phase, setPhase] = useState<Phase>("loading");
  // A porta do free talk. O `openFreeTalk` corre num efeito que só arranca uma
  // vez, e lê a porta por uma ref para não a prender à primeira montagem.
  const chatGate = useChatBlockGate();
  // A porta das actividades: a conta não corre duas ao mesmo tempo
  // (hooks/system/useActivityLock.ts).
  const activityGate = useActivityLock(null);
  const gateRef = useRef(chatGate.checkBeforeEntering);
  useEffect(() => {
    gateRef.current = chatGate.checkBeforeEntering;
  });
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const variantRef = useRef<"UK" | "US">("UK");

  const fetchJson = useCallback(
    async (url: string) => {
      const res = await authFetch(url);
      return res.ok ? res.json().catch(() => null) : null;
    },
    [authFetch],
  );

  /** Conversa livre sobre o tema do próximo exercício do banco; false se não houver nenhum. */
  const openFreeTalk = useCallback(async (): Promise<boolean> => {
    // A saída desta página sem sugestões é uma conversa livre: com a conta
    // bloqueada não há para onde ir, e fica o estado vazio com o aviso.
    if (!(await gateRef.current())) return false;
    const variant = variantRef.current;
    const open = (discussionTopic: string, lessonName: string) =>
      navigate("/practice/free-talk", {
        replace: true,
        state: { discussionTopic, lessonName, variant, practiceMode: true } satisfies ChatLocationState,
      });

    const grammar = (await fetchJson(`/api/practice/grammar/next/?variant=${variant}`))?.entry as
      | { level: string; grammar_point: string }
      | null;
    if (grammar) {
      open(`the grammar point "${grammar.grammar_point}" (level ${grammar.level})`, grammar.grammar_point);
      return true;
    }
    const listening = (await fetchJson(`/api/practice/listening/next/?variant=${variant}`))?.entry as
      | { unit_code: string; level: string; unit_title?: string; transcript?: string }
      | null;
    if (listening) {
      const title = listening.unit_title ?? listening.unit_code;
      open(
        listening.transcript
          ? `the listening passage "${title}" (transcript: ${listening.transcript})`
          : `listening comprehension, unit "${title}" (level ${listening.level})`,
        listening.unit_title ?? t("myListening"),
      );
      return true;
    }
    const reading = (await fetchJson(`/api/practice/reading/next/?variant=${variant}`))?.entry as
      | { unit_code: string; level: string; unit_title?: string; full_text?: string }
      | null;
    if (reading) {
      const title = reading.unit_title ?? reading.unit_code;
      open(
        reading.full_text
          ? `the reading text "${title}": ${reading.full_text}`
          : `reading comprehension, unit "${title}" (level ${reading.level})`,
        reading.unit_title ?? t("myReading"),
      );
      return true;
    }
    return false;
  }, [fetchJson, navigate, t]);

  useEffect(() => {
    let cancelled = false;
    const run = async () => {
      try {
        const me = await fetchJson("/api/auth/me/");
        if (me?.active_variant === "US") variantRef.current = "US";
        const data = await fetchJson(`/api/practice/suggestions/?variant=${variantRef.current}`);
        const list = (data?.suggestions ?? []) as Suggestion[];
        if (cancelled) return;
        if (list.length > 0) {
          setSuggestions(list);
          setPhase("list");
          return;
        }
        const opened = await openFreeTalk();
        if (!cancelled && !opened) setPhase("empty");
      } catch {
        if (!cancelled) setPhase("empty");
      }
    };
    void run();
    return () => {
      cancelled = true;
    };
    // só ao montar
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const reasonText = (suggestion: Suggestion): string => suggestionReasonText(suggestion, t);


  return (
    <>
      <PracticePageModals card={t("suggestedForYou")} entering={phase === "loading"} leaving={leaving} />
      <ChatBlockedModal
        isOpen={chatGate.blocked}
        blockedUntil={chatGate.blockedUntil}
        onClose={chatGate.dismiss}
      />
      <ActivityBusyModal busyWith={activityGate.busyWith} onClose={activityGate.dismiss} />

      {phase !== "loading" && (
        <PageTransition>
          <div className="mt-4 w-full pb-32 lg:mt-10">
            <div className="mx-auto mb-10 flex w-full max-w-7xl items-start justify-between gap-4 px-4 sm:px-6 md:px-12">
              <PageHeader title={t("suggestedForYou")} description={t("suggestedForYouDesc")} />
              {/* Com sugestões na lista, o X é a saída; sem elas, a saída é o
                  botão do estado vazio. */}
              {phase === "list" && <PracticeCloseButton onLeave={() => leave("/dashboard/practice")} />}
            </div>

            <div className="mx-auto max-w-5xl px-3 sm:px-6">
              {phase === "list" ? (
                <div className="space-y-6">
                  <h2 className="text-xs font-black uppercase tracking-widest text-white/80">{t("suggestionsHeading")}</h2>
                  <ul className="space-y-3">
                    {suggestions.map((suggestion) => (
                      <li key={suggestion.exercise_id}>
                        <button
                          type="button"
                          onClick={() =>
                            void chatGate
                              .checkBeforeEntering()
                              .then((canEnter) =>
                                canEnter ? activityGate.checkBeforeEntering("practice-bank") : false,
                              )
                              .then((canEnter) => {
                                if (canEnter) {
                                  navigate(
                                    `/practice/${suggestion.skill}/exercises?exerciseId=${suggestion.exercise_id}`,
                                  );
                                }
                              })
                          }
                          className="flex min-h-16 w-full items-center gap-4 rounded-2xl border border-white/15 bg-[rgba(10,14,26,0.55)] p-5 text-left transition-colors hover:bg-white/10"
                        >
                          <span className="shrink-0 rounded-lg border border-indigo-200/50 bg-indigo-500/15 px-2 py-0.5 text-xs font-black uppercase tracking-wider text-indigo-100">
                            {suggestion.kind === "review" ? t("suggestionReview") : t("suggestionNew")}
                          </span>
                          <span className="min-w-0 flex-1">
                            <span lang="en" className="block font-bold text-white">
                              {renderBold(suggestion.topic)}
                            </span>
                            <span className="mt-0.5 block text-sm text-white/80">
                              {renderBold(reasonText(suggestion))}
                            </span>
                          </span>
                          <span className="hidden shrink-0 text-xs font-bold text-white/80 sm:block">
                            {t(SKILL_KEYS[suggestion.skill])}
                          </span>
                          <ChevronRight size={18} aria-hidden="true" className="shrink-0 text-white/60" />
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : (
                <PracticeEmptyState
                  icon={<Inbox size={32} />}
                  title={t("noSuggestionsYetTitle")}
                  body={t("noSuggestionsYet")}
                  onLeave={() => leave("/dashboard/practice")}
                />
              )}
            </div>
          </div>
        </PageTransition>
      )}
    </>
  );
};

export default Suggestions;

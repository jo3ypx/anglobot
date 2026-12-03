/**
 * src/pages/dashboard/practice/WordOfTheDay.tsx
 *
 * A Word of the Day: a palavra do dia (WordEntry) e a barra de
 * acções.
 *
 * - **Guardar** grava a palavra (POST /api/vocabulary/add/) com as definições,
 *   os exemplos e as marcas; passa a **Guardada** quando a palavra já está
 *   entre as guardadas (GET /api/vocabulary/bank/, lido do servidor e não só
 *   desta visita). *Guardada* não retira: retira-se no cartão *Guardados*,
 *   para onde leva a ligação **Ver guardados (n)**.
 * - **Nova palavra** só com a feature flag "word_of_the_day_manual_refresh".
 * - **Conversar sobre ela** abre o free talk com a palavra como tema.
 */
import React, { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bookmark, BookmarkCheck, MessageSquare, RefreshCw } from "lucide-react";
import { useAuthFetch } from "../../../hooks/auth/useAuthFetch";
import { useLearnerSettings } from "../../../hooks/dashboard/practice/useLearnerSettings";
import { useFeatureFlags } from "../../../hooks/system/useFeatureFlags";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { MODAL_LOADING_DURATION } from "../../../components/common/Modal";
import PageTransition from "../../../components/transitions/PageTransition";
import PageHeader from "../../../components/dashboard/PageHeader";
import { PracticePageModals } from "../../../components/dashboard/practice/PracticePageModals";
import { PracticeCloseButton, PracticeEmptyState } from "../../../components/dashboard/practice/PracticePageExit";
import { SavedShortcut } from "../../../components/dashboard/practice/SavedShortcut";
import { useChatBlockGate } from "../../../hooks/chat/useChatBlockGate";
import { ActivityBusyModal } from "../../../components/chat/ActivityBusyModal";
import { useActivityLock } from "../../../hooks/system/useActivityLock";
import { ChatBlockedModal } from "../../../components/chat/ChatBlockedModal";
import { usePracticePageExit } from "../../../hooks/dashboard/practice/usePracticePageExit";
import { WordEntry, type WordDetails } from "../../../components/dashboard/practice/word/WordEntry";
import { buildWordDiscussionTopic, type SavedWord } from "../../../lib/savedWord";
import type { ChatLocationState } from "../../../types";

// Resposta de GET /api/dictionary/random-word/
// (services/curriculum/dictionary.py: get_word_of_the_day). examples e plural
// podem faltar nos fallbacks do backend.
interface WordOfTheDayData {
  /** A palavra ou expressão do dia. */
  word: string;
  /** Transcrição fonética, quando o dicionário a tem. */
  phonetic?: string;
  /** Classe gramatical ("noun", "verb", ...). */
  type?: string;
  /** Nível CEFR do aluno a quem a entrada do dia se destina. */
  level?: string;
  /**
   * Nível CEFR da própria palavra. Pode ser o seguinte ao do aluno: o sorteio
   * do servidor tira do nível dele e do de cima, para a palavra do dia puxar um
   * pouco. Vazio nas entradas geradas antes de o campo existir.
   */
  word_level?: string;
  /** Variante de inglês da palavra ("UK" ou "US"). */
  variant?: string;
  /** As definições, pela ordem em que são mostradas. */
  definitions?: string[];
  /** As frases de exemplo, pela ordem em que são mostradas. */
  examples?: string[];
  /** A primeira frase de `examples`, repetida à parte pelo backend. */
  example?: string;
  /** Forma de plural, quando aplicável. */
  plural?: string;
  /** True se a entrada for um phrasal verb. */
  is_phrasal_verb?: boolean;
  /** True se a entrada for uma expressão idiomática. */
  is_idiom?: boolean;
  /** Origem das definições e dos exemplos. */
  source?: string;
}

/** As marcas da palavra do dia que ficam guardadas com ela. */
function detailsOf(data: WordOfTheDayData): WordDetails {
  return {
    phonetic: data.phonetic,
    type: data.type,
    plural: data.plural,
    is_phrasal_verb: data.is_phrasal_verb,
    is_idiom: data.is_idiom,
  };
}

/** Os exemplos da palavra do dia: a lista, ou o exemplo solto dos fallbacks do backend. */
function examplesOf(data: WordOfTheDayData): string[] {
  if (data.examples?.length) return data.examples;
  return data.example ? [data.example] : [];
}

/** A página da palavra do dia: pede a palavra e a lista de guardadas, e desenha as duas. */
const WordOfTheDay: React.FC = () => {
  const navigate = useNavigate();
  const authFetch = useAuthFetch();
  const { t } = useTranslation();
  const { leaving, leave } = usePracticePageExit();
  // A porta do free talk: a conversa sobre a palavra não abre com a conta
  // bloqueada.
  const chatGate = useChatBlockGate();
  // A porta das actividades: a conta não corre duas ao mesmo tempo
  // (hooks/system/useActivityLock.ts).
  const activityGate = useActivityLock(null);
  // Refresh manual da palavra, só com a feature flag
  // "word_of_the_day_manual_refresh" ligada (demos). Sem ela, a palavra muda
  // automaticamente no dia seguinte.
  const { word_of_the_day_manual_refresh: canManualRefresh } = useFeatureFlags();

  const { variant, cefrLevel: level, ready } = useLearnerSettings();
  const [data, setData] = useState<WordOfTheDayData | null>(null);
  const [loading, setLoading] = useState(true);
  const [saved, setSaved] = useState<SavedWord[]>([]);
  const [savedFailed, setSavedFailed] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveFailed, setSaveFailed] = useState(false);

  const isSaved = useMemo(
    () => !!data && saved.some((entry) => entry.word === data.word.trim().toLowerCase()),
    [data, saved],
  );

  const fetchWord = async () => {
    setLoading(true);
    setData(null);
    setSaveFailed(false);
    try {
      // ?refresh=true só tem efeito com a feature flag ligada; sem ela, o
      // backend devolve a palavra de hoje.
      const response = await authFetch(
        `/api/dictionary/random-word/?level=${level}&variant=${variant}&refresh=true`,
      );
      if (!response.ok) throw new Error(String(response.status));
      setData(await response.json());
    } catch (err) {
      console.error(err);
    } finally {
      setTimeout(() => setLoading(false), MODAL_LOADING_DURATION);
    }
  };

  useEffect(() => {
    // Só com o perfil lido: a palavra e a lista são pedidas uma vez, no nível
    // e na variante da conta.
    if (!ready) return;
    const controller = new AbortController();

    const fetchInitial = async () => {
      setLoading(true);
      setData(null);
      try {
        const [wordRes, savedRes] = await Promise.all([
          authFetch(`/api/dictionary/random-word/?level=${level}&variant=${variant}`, { signal: controller.signal }),
          authFetch(`/api/vocabulary/bank/?variant=${variant}`, { signal: controller.signal }),
        ]);
        // Os dois pedidos são independentes: a palavra falhar não marca as
        // guardadas como falhadas, nem o contrário. Sem palavra, `data` fica
        // a null e a página mostra o estado vazio.
        const list = savedRes.ok ? await savedRes.json().catch(() => null) : null;
        setSaved(Array.isArray(list) ? list : []);
        setSavedFailed(!Array.isArray(list));
        setData(wordRes.ok ? await wordRes.json().catch(() => null) : null);
      } catch (err: unknown) {
        if (err instanceof Error && err.name !== "AbortError") {
          console.error(err);
          setSavedFailed(true);
        }
      } finally {
        if (!controller.signal.aborted) {
          setTimeout(() => setLoading(false), MODAL_LOADING_DURATION);
        }
      }
    };

    void fetchInitial();
    return () => controller.abort();
  }, [ready, level, variant, authFetch]);

  const saveWord = async () => {
    if (!data || isSaved || saving) return;
    setSaving(true);
    setSaveFailed(false);
    try {
      const res = await authFetch("/api/vocabulary/add/", {
        method: "POST",
        json: {
          word: data.word,
          variant,
          // O nível da própria palavra, e não o do aluno: uma palavra de B1
          // guardada por um aluno de A2 fica arrumada em B1, que é onde ela
          // está no word bank. As entradas antigas não o trazem e caem no
          // comportamento anterior.
          level: data.word_level || data.level || level,
          definitions: data.definitions ?? [],
          examples: examplesOf(data),
          details: detailsOf(data),
        },
      });
      if (!res.ok) throw new Error(String(res.status));
      const entry = (await res.json()) as SavedWord;
      setSaved((prev) => [entry, ...prev.filter((item) => item.id !== entry.id)]);
    } catch (err) {
      console.error(err);
      setSaveFailed(true);
    } finally {
      setSaving(false);
    }
  };

  const openChat = async () => {
    // A conversa sobre a palavra é free talk: com a conta bloqueada recebe o
    // aviso e não sai desta página.
    if (!(await chatGate.checkBeforeEntering())) return;
    if (!(await activityGate.checkBeforeEntering("free-talk"))) return;
    navigate("/practice/free-talk", {
      state: {
        discussionTopic: data ? buildWordDiscussionTopic({ ...data, examples: examplesOf(data) }) : undefined,
        // lessonName e practiceMode fazem o cabeçalho mostrar
        // "Practice: <palavra>".
        lessonName: data?.word,
        practiceMode: true,
        variant,
      } satisfies ChatLocationState,
    });
  };

  const actionClass =
    "flex min-h-11 items-center justify-center gap-2 rounded-2xl border px-5 py-3 text-sm font-black uppercase tracking-wider transition-colors active:scale-95 disabled:cursor-not-allowed disabled:opacity-60";

  return (
    <>
      <PracticePageModals card={t("wordOfTheDay")} entering={loading} leaving={leaving} />
      <ChatBlockedModal
        isOpen={chatGate.blocked}
        blockedUntil={chatGate.blockedUntil}
        onClose={chatGate.dismiss}
      />
      <ActivityBusyModal busyWith={activityGate.busyWith} onClose={activityGate.dismiss} />

      <PageTransition>
        <div className="w-full mt-4 lg:mt-10 pb-32">
          <div className="w-full px-6 md:px-12 max-w-7xl mx-auto mb-10">
            <div className="flex items-start justify-between gap-4">
              <PageHeader title={t("wordOfTheDay")} description={t("wordOfTheDaySubtitle")} />
              <div className="flex shrink-0 items-center gap-3">
                {/* As palavras guardadas vêem-se e retiram-se no cartão
                    Guardados; o atalho leva lá, já no filtro das palavras. */}
                {!savedFailed && (
                  <SavedShortcut filter="words" count={saved.length} onLeave={leave} />
                )}
                {/* Com a palavra à vista, o X é a saída; sem ela, a saída é o
                    botão do estado vazio. */}
                {data && <PracticeCloseButton onLeave={() => leave("/dashboard/practice")} />}
              </div>
            </div>
          </div>

          <div className="max-w-5xl mx-auto px-6 space-y-10">
            {data && (
              <section className="rounded-3xl border border-white/10 bg-black/20 p-8 md:p-10">
                <WordEntry
                  entry={{
                    ...detailsOf(data),
                    word: data.word,
                    level: data.level ?? level,
                    variant,
                    definitions: data.definitions,
                    examples: examplesOf(data),
                  }}
                />
              </section>
            )}

            {/* Barra de acções, por baixo da palavra, com texto. */}
            {data && (
              <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-center">
                <button
                  type="button"
                  onClick={() => void saveWord()}
                  disabled={isSaved || saving}
                  aria-pressed={isSaved}
                  className={`${actionClass} ${
                    isSaved
                      ? "border-emerald-400/40 bg-emerald-500/15 text-emerald-100"
                      : "border-white/40 bg-white/10 text-white hover:bg-white/20"
                  }`}
                >
                  {isSaved ? <BookmarkCheck size={18} aria-hidden="true" /> : <Bookmark size={18} aria-hidden="true" />}
                  {isSaved ? t("wordSavedState") : saving ? t("savingWord") : t("saveWord")}
                </button>
                {canManualRefresh && (
                  <button
                    type="button"
                    onClick={() => void fetchWord()}
                    className={`${actionClass} border-white/40 bg-white/10 text-white hover:bg-white/20`}
                  >
                    <RefreshCw size={18} aria-hidden="true" />
                    {t("newWord")}
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => void openChat()}
                  className={`${actionClass} border-indigo-400/40 bg-indigo-700 text-white hover:bg-indigo-800 sm:ml-auto`}
                >
                  <MessageSquare size={18} aria-hidden="true" />
                  {t("talkAboutWord")}
                </button>
              </div>
            )}
            {saveFailed && (
              <p role="alert" className="text-sm font-bold text-red-200">
                {t("saveWordFailed")}
              </p>
            )}

            {/* O pedido da palavra não trouxe nada: a página fica sem conteúdo
                e a saída é este botão. */}
            {!loading && !data && (
              <PracticeEmptyState
                icon={<Bookmark size={32} />}
                body={t("wordOfTheDayFailed")}
                alert
                onLeave={() => leave("/dashboard/practice")}
              />
            )}

          </div>
        </div>
      </PageTransition>
    </>
  );
};

export default WordOfTheDay;

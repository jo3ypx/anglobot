/**
 * src/pages/dashboard/practice/Saved.tsx
 *
 * O cartão *Guardados* do Practice: o único sítio onde se vê e se
 * retira tudo o que o aluno guardou — as palavras da Word of the Day
 * (GET /api/vocabulary/bank/) e as secções das fichas
 * (hooks/dashboard/practice/useSavedSections.ts).
 *
 * - Filtros *Palavras · Vocabulary · Grammar · Speaking · Writing*, só os que
 *   têm alguma coisa, com a contagem e `aria-pressed`; abre no primeiro com
 *   itens.
 * - Palavras: *Ver* abre o WordEntry num modal com *Conversar sobre ela*;
 *   *Retirar* pede confirmação (components/dashboard/practice/word/
 *   SavedWordModals.tsx).
 * - Secções: por nível → unidade; cada uma abre e fecha no sítio
 *   (`aria-expanded`), desenhada com o ReferenceSheetSection, com *Guardada*
 *   no título para retirar; ao retirar sai da lista e o aviso é anunciado.
 */
import React, { useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Bookmark, ChevronDown, Eye, Trash2 } from "lucide-react";
import { useAuthFetch } from "../../../hooks/auth/useAuthFetch";
import { useLearnerSettings } from "../../../hooks/dashboard/practice/useLearnerSettings";
import { usePracticePageExit } from "../../../hooks/dashboard/practice/usePracticePageExit";
import {
  useSavedSections,
  type SavedSectionItem,
  type SectionRef,
} from "../../../hooks/dashboard/practice/useSavedSections";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { MODAL_LOADING_DURATION } from "../../../components/common/Modal";
import PageTransition from "../../../components/transitions/PageTransition";
import PageHeader from "../../../components/dashboard/PageHeader";
import { PracticePageModals } from "../../../components/dashboard/practice/PracticePageModals";
import { useChatBlockGate } from "../../../hooks/chat/useChatBlockGate";
import { ActivityBusyModal } from "../../../components/chat/ActivityBusyModal";
import { useActivityLock } from "../../../hooks/system/useActivityLock";
import { ChatBlockedModal } from "../../../components/chat/ChatBlockedModal";
import { PracticeCloseButton, PracticeEmptyState } from "../../../components/dashboard/practice/PracticePageExit";
import { Chip } from "../../../components/dashboard/practice/word/WordEntry";
import { RemoveSavedWordModal, ViewSavedWordModal } from "../../../components/dashboard/practice/word/SavedWordModals";
import { buildWordDiscussionTopic, type SavedWord } from "../../../lib/savedWord";
import { PracticeLevelGroup, PracticeUnitHeading } from "../../../components/dashboard/practice/PracticeLevelGroup";
import { ReferenceSheetSection } from "../../../components/common/reference/ReferenceSheetSection";
import { SavedSectionsError } from "../../../components/common/reference/SaveSectionButton";
import { SavedSectionsContext } from "../../../hooks/dashboard/practice/savedSectionsContext";
import { SpeechVoiceContext, defaultVoice } from "../../../lib/speechVoice";
import { CEFR_LEVELS, type ChatLocationState } from "../../../types";
import { FILTER_KEYS, SAVED_FILTERS, savedCounts, type SavedFilter } from "../../../lib/savedFilters";

/** Uma unidade com as secções guardadas dela. */
interface SavedUnit {
  code: string;
  title: string;
  order: number;
  items: SavedSectionItem[];
}

/** As secções de um filtro por nível → unidade, pela ordem do servidor. */
function groupSections(items: SavedSectionItem[]) {
  const levels: Array<{ level: string; units: SavedUnit[]; total: number }> = [];
  for (const item of items) {
    let level = levels.find((entry) => entry.level === item.level);
    if (!level) {
      level = { level: item.level, units: [], total: 0 };
      levels.push(level);
    }
    let unit = level.units.find((entry) => entry.code === item.unit_code);
    if (!unit) {
      unit = { code: item.unit_code, title: item.unit_title, order: item.unit_order, items: [] };
      level.units.push(unit);
    }
    unit.items.push(item);
    level.total += 1;
  }
  return levels;
}

/** As palavras por nível CEFR, pela ordem do curso; as sem nível vão para o fim. */
function groupWords(words: SavedWord[]) {
  const rank = (level: string | null | undefined) => {
    const index = (CEFR_LEVELS as readonly string[]).indexOf(level ?? "");
    return index === -1 ? CEFR_LEVELS.length : index;
  };
  return [...words].sort(
    (a, b) => rank(a.level) - rank(b.level) || a.word.localeCompare(b.word),
  );
}

/** O cartão Guardados: as palavras e as secções de ficha que o aluno guardou. */
const Saved: React.FC = () => {
  const navigate = useNavigate();
  const authFetch = useAuthFetch();
  const { t } = useTranslation();
  const { leaving, leave } = usePracticePageExit();
  // A porta do free talk: a conversa sobre uma palavra guardada não abre com a
  // conta bloqueada.
  const chatGate = useChatBlockGate();
  // A porta das actividades: a conta não corre duas ao mesmo tempo
  // (hooks/system/useActivityLock.ts).
  const activityGate = useActivityLock(null);
  const { variant, ready } = useLearnerSettings();
  const sections = useSavedSections(variant, ready);

  const [words, setWords] = useState<SavedWord[]>([]);
  const [wordsLoaded, setWordsLoaded] = useState(false);
  const [wordsFailed, setWordsFailed] = useState(false);
  const [entering, setEntering] = useState(true);
  // O filtro do URL (`?filter=`), posto pelos atalhos das outras páginas do
  // Practice: quem vem da gramática abre nas secções de gramática. Vale como
  // escolha inicial; a partir daí mandam os botões.
  const [searchParams] = useSearchParams();
  const requested = searchParams.get("filter");
  const [filter, setFilter] = useState<SavedFilter | null>(
    SAVED_FILTERS.includes(requested as SavedFilter) ? (requested as SavedFilter) : null,
  );
  const [open, setOpen] = useState<number[]>([]);
  const [viewing, setViewing] = useState<SavedWord | null>(null);
  const [removing, setRemoving] = useState<SavedWord | null>(null);
  const [removeBusy, setRemoveBusy] = useState(false);
  const [removeFailed, setRemoveFailed] = useState(false);
  const [status, setStatus] = useState("");

  useEffect(() => {
    if (!ready) return;
    let cancelled = false;
    void (async () => {
      try {
        const res = await authFetch(`/api/vocabulary/bank/?variant=${encodeURIComponent(variant)}`);
        const list = res.ok ? await res.json().catch(() => null) : null;
        if (cancelled) return;
        setWords(Array.isArray(list) ? list : []);
        setWordsFailed(!Array.isArray(list));
      } catch {
        if (!cancelled) setWordsFailed(true);
      } finally {
        if (!cancelled) setWordsLoaded(true);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [ready, variant, authFetch]);

  const loaded = wordsLoaded && sections.loaded;
  useEffect(() => {
    if (!loaded) return;
    const timer = window.setTimeout(() => setEntering(false), MODAL_LOADING_DURATION);
    return () => window.clearTimeout(timer);
  }, [loaded]);

  const counts = useMemo(() => savedCounts(words.length, sections.items), [words.length, sections.items]);
  const available = SAVED_FILTERS.filter((key) => counts[key] > 0);
  // O filtro escolhido, ou o primeiro com itens (também quando o escolhido esvazia).
  const active: SavedFilter | null = filter && counts[filter] > 0 ? filter : (available[0] ?? null);

  // Retirar pelo *Guardada* do título: a secção sai da lista e o aviso é lido.
  const sectionsValue = useMemo(
    () => ({
      ...sections,
      toggle: async (ref: SectionRef) => {
        const ok = await sections.toggle(ref);
        if (ok) setStatus(t("savedSectionRemoved"));
        return ok;
      },
    }),
    [sections, t],
  );

  const removeWord = async () => {
    if (!removing) return;
    setRemoveBusy(true);
    setRemoveFailed(false);
    try {
      const res = await authFetch(`/api/vocabulary/${removing.id}/`, { method: "DELETE" });
      // 404: já não estava guardada (outro separador); sai daqui também.
      if (!res.ok && res.status !== 404) throw new Error(String(res.status));
      setWords((prev) => prev.filter((item) => item.id !== removing.id));
      setViewing(null);
      setRemoving(null);
      setStatus(t("savedWordRemoved"));
    } catch {
      setRemoveFailed(true);
    } finally {
      setRemoveBusy(false);
    }
  };

  const chatAbout = async (word: SavedWord) => {
    // A conversa sobre a palavra é free talk: com a conta bloqueada recebe o
    // aviso e não sai desta página.
    if (!(await chatGate.checkBeforeEntering())) return;
    if (!(await activityGate.checkBeforeEntering("free-talk"))) return;
    navigate("/practice/free-talk", {
      state: {
        discussionTopic: buildWordDiscussionTopic(word),
        lessonName: word.word,
        practiceMode: true,
        variant,
      } satisfies ChatLocationState,
    });
  };

  const toggleOpen = (id: number) => setOpen((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  const failed = wordsFailed || sections.loadFailed;

  // As secções do filtro escolhido, por nível e unidade. Os registos com id
  // negativo são os que estão a ser guardados neste momento e ainda não têm id
  // do servidor: não se desenham aqui. Sem `useMemo`: é um filtro sobre uma
  // lista curta, e o compilador do React não consegue preservar a memoização
  // manual desta lista, que o `sectionsValue` abaixo volta a embrulhar.
  const savedLevels = groupSections(
    sections.items.filter((item) => item.skill === active && item.id > 0),
  );
  // Gaveta aberta, como nas páginas de skill: uma de cada vez. Abre na
  // primeira, que é a do nível mais baixo que tem alguma coisa guardada.
  // "" quer dizer que o aluno fechou a que estava aberta.
  const [openLevel, setOpenLevel] = useState<string | null>(null);
  const activeLevel = openLevel ?? savedLevels[0]?.level ?? null;

  return (
    <>
      <PracticePageModals card={t("savedCardTitle")} entering={entering} leaving={leaving} />
      <ChatBlockedModal
        isOpen={chatGate.blocked}
        blockedUntil={chatGate.blockedUntil}
        onClose={chatGate.dismiss}
      />
      <ActivityBusyModal busyWith={activityGate.busyWith} onClose={activityGate.dismiss} />
      <ViewSavedWordModal
        word={removing ? null : viewing}
        onClose={() => setViewing(null)}
        onRemove={(word) => {
          setRemoveFailed(false);
          setRemoving(word);
        }}
        onChat={(word) => void chatAbout(word)}
      />
      <RemoveSavedWordModal
        word={removing}
        busy={removeBusy}
        failed={removeFailed}
        onConfirm={() => void removeWord()}
        onCancel={() => setRemoving(null)}
      />

      <PageTransition>
        <div className="w-full mt-4 lg:mt-10 pb-32">
          <div className="w-full px-6 md:px-12 max-w-7xl mx-auto mb-10">
            <div className="flex items-start justify-between gap-4">
              <PageHeader title={t("savedCardTitle")} description={t("savedCardDesc")} />
              {/* Com um filtro com itens, o X é a saída; sem nada guardado, a
                  saída é o botão do estado vazio. */}
              {active && <PracticeCloseButton onLeave={() => leave("/dashboard/practice")} />}
            </div>
          </div>

          <div className="max-w-5xl mx-auto px-6 space-y-8">
            <p role="status" className="sr-only">
              {status}
            </p>
            {/* Falha parcial: uma das duas listas não veio, mas a outra tem
                itens e a página continua a mostrá-los. */}
            {failed && active && (
              <p role="alert" className="text-sm font-bold text-red-200">
                {t("savedLoadFailed")}
              </p>
            )}

            {loaded && !active && (
              <PracticeEmptyState
                icon={<Bookmark size={32} />}
                title={failed ? undefined : t("savedEmptyTitle")}
                body={failed ? t("savedLoadFailed") : t("savedEmptyBody")}
                alert={failed}
                onLeave={() => leave("/dashboard/practice")}
              />
            )}

            {active && (
              <>
                <div role="group" aria-label={t("savedFiltersLabel")} className="flex flex-wrap gap-2">
                  {available.map((key) => (
                    <button
                      key={key}
                      type="button"
                      onClick={() => setFilter(key)}
                      aria-pressed={active === key}
                      className={`min-h-11 rounded-xl border px-4 text-sm font-bold transition-colors ${
                        active === key
                          ? "border-indigo-300/60 bg-indigo-600 text-white"
                          : "border-white/30 bg-white/5 text-white/90 hover:bg-white/10"
                      }`}
                    >
                      {t(FILTER_KEYS[key])} <span className="opacity-80">({counts[key]})</span>
                    </button>
                  ))}
                </div>

                {active === "words" ? (
                  /* Uma palavra é uma coisa só — não tem unidade nem ficha por
                     trás —, por isso é um cartão e não uma gaveta: a grelha
                     mostra-as todas de uma vez, com o nível no chip. */
                  <ul className="grid gap-4 sm:grid-cols-2">
                    {groupWords(words).map((entry) => (
                      <li
                        key={entry.id}
                        className="flex flex-col gap-3 rounded-2xl border border-white/15 bg-[rgba(10,14,26,0.55)] p-5"
                      >
                        <span className="flex flex-wrap items-center gap-2">
                          <span lang="en" className="min-w-0 break-words text-lg font-bold text-white">
                            {entry.word}
                          </span>
                          {entry.level && <Chip tone="level">{entry.level}</Chip>}
                          {entry.details?.type && (
                            <Chip tone="type" lang="en">
                              {entry.details.type}
                            </Chip>
                          )}
                        </span>
                        {entry.definitions?.[0] && (
                          <span lang="en" className="flex-1 text-sm text-white/80">
                            {entry.definitions[0]}
                          </span>
                        )}
                        <span className="flex items-center justify-end gap-2">
                          <button
                            type="button"
                            onClick={() => setViewing(entry)}
                            aria-label={t("viewWordLabel").replace("{word}", entry.word)}
                            className="flex min-h-11 items-center gap-2 rounded-xl border border-white/40 bg-white/5 px-4 text-xs font-black uppercase tracking-wider text-white hover:bg-white/10"
                          >
                            <Eye size={16} aria-hidden="true" />
                            {t("viewWord")}
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setRemoveFailed(false);
                              setRemoving(entry);
                            }}
                            aria-label={t("removeWordLabel").replace("{word}", entry.word)}
                            className="flex h-11 w-11 items-center justify-center rounded-xl border border-red-400/40 bg-red-500/10 text-red-200 hover:bg-red-500/20"
                          >
                            <Trash2 size={16} aria-hidden="true" />
                          </button>
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <SpeechVoiceContext.Provider value={defaultVoice(variant)}>
                    <SavedSectionsContext.Provider value={sectionsValue}>
                      <SavedSectionsError />
                      {/* As secções guardadas lêem-se como as das páginas de
                          skill e as do material de estudo: gaveta de nível,
                          unidade com o nome do roadmap, e cada secção a abrir
                          no sítio. É o mesmo material, e o Practice inteiro
                          organiza-se da mesma maneira. */}
                      <div className="space-y-6">
                        {savedLevels.map((level) => (
                          <PracticeLevelGroup
                            key={level.level}
                            level={level.level}
                            summary={t("savedLevelCount").replace("{count}", String(level.total))}
                            open={level.level === activeLevel}
                            onToggle={() => setOpenLevel(level.level === activeLevel ? "" : level.level)}
                            idPrefix={`saved-level-${level.level}`}
                          >
                            {level.units.map((unit) => (
                              <div key={unit.code} className="space-y-3">
                                <PracticeUnitHeading order={unit.order} title={unit.title} />
                                {unit.items.map((item) => {
                                  const expanded = open.includes(item.id);
                                  const panelId = `saved-section-${item.id}`;
                                  return (
                                    <div key={item.id} className="rounded-xl border border-white/10 bg-white/5">
                                      <button
                                        type="button"
                                        onClick={() => toggleOpen(item.id)}
                                        aria-expanded={expanded}
                                        aria-controls={panelId}
                                        className="flex min-h-11 w-full items-center justify-between gap-3 px-4 py-3 text-left"
                                      >
                                        <span lang="en" className="font-bold text-white">
                                          {item.section.title.replace(/\*/g, "")}
                                        </span>
                                        <ChevronDown
                                          size={16}
                                          aria-hidden="true"
                                          className={`shrink-0 text-white/80 transition-transform ${expanded ? "rotate-180" : ""}`}
                                        />
                                      </button>
                                      {expanded && (
                                        <div id={panelId} className="border-t border-white/10 p-4">
                                          <ReferenceSheetSection
                                            section={item.section}
                                            headingId={`${panelId}-title`}
                                            headingLevel={4}
                                            saveRef={{ unit_code: item.unit_code, skill: item.skill, section: item.section_id }}
                                          />
                                        </div>
                                      )}
                                    </div>
                                  );
                                })}
                              </div>
                            ))}
                          </PracticeLevelGroup>
                        ))}
                      </div>
                    </SavedSectionsContext.Provider>
                  </SpeechVoiceContext.Provider>
                )}
              </>
            )}
          </div>
        </div>
      </PageTransition>
    </>
  );
};

export default Saved;

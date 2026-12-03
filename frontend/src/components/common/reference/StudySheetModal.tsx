/**
 * src/components/common/reference/StudySheetModal.tsx
 *
 * O material de estudo de uma skill do Practice: as fichas das unidades que o
 * aluno já desbloqueou (GET /api/practice/reference-sheets/), desenhadas com o
 * mesmo ReferenceSheetSection da lição e do modal do step. Mesma ficha, mesma
 * cara — a teoria é uma só, e é a excepção à regra de não trazer nada das
 * lições para o Practice: o exercício não se repete, a matéria por trás sim.
 *
 * **Agrupado por nível → unidade → secção**, sempre, mesmo quando só há uma
 * unidade desbloqueada: uma lista corrida de secções de níveis diferentes
 * mistura matéria que o aluno aprendeu em alturas diferentes, e ele deixa de
 * saber a que unidade pertence o que está a ler. A lição a que o material
 * pertence (Vocabulário, Gramática, …) vai no título do modal — é a quarta
 * coordenada, e sem ela o material de duas lições da mesma unidade parecia o
 * mesmo. As secções são os resumos das páginas do fim do livro (Grammar
 * Focus, Vocabulary Focus, Writing Plus), que já vêm organizados de lá.
 *
 * **Cada secção abre e fecha no sítio**, como as secções guardadas
 * (pages/dashboard/practice/Saved.tsx). Desenhadas todas abertas, as fichas
 * das unidades desbloqueadas são um scroll sem fim onde não se encontra nada:
 * o que o aluno quer é uma secção, e o que lhe aparece é a matéria toda. Com a
 * ficha de uma unidade só — o botão de dentro de um exercício — as secções
 * abrem já abertas: ali o aluno pediu aquela unidade e não há nada que
 * procurar.
 *
 * `unitId` limita a uma unidade e `sectionId` a uma secção dela — é assim que o
 * botão dentro de um exercício o abre: traz a matéria **daquele** exercício, e
 * não a da unidade inteira, que é mais do que ele trata.
 */
import React, { useEffect, useState } from "react";
import { BookOpen, ChevronDown } from "lucide-react";
import { useAuthFetch } from "../../../hooks/auth/useAuthFetch";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { Modal, MODAL_LOADING_DURATION } from "../../common/Modal";
import { ReferenceSheetSection } from "./ReferenceSheetSection";
import { SpeechVoiceContext, defaultVoice } from "../../../lib/speechVoice";
import { lessonStepMeta } from "../../chat/lesson/lessonStepMeta";
import type { ReferenceSheet } from "../../../lib/lessonScript";
import { useSavedSections, type UseSavedSectionsReturn } from "../../../hooks/dashboard/practice/useSavedSections";
import { SavedSectionsError } from "./SaveSectionButton";
import { SavedSectionsContext } from "../../../hooks/dashboard/practice/savedSectionsContext";
import { PracticeUnitHeading } from "../../dashboard/practice/PracticeLevelGroup";

/** Uma ficha de estudo como o servidor a envia, com a unidade a que pertence. */
interface StudySheet {
  /** Código da unidade (ex.: "B1_U1"). */
  unit_id: string;
  /** Título da unidade, mostrado no cabeçalho da ficha. */
  unit_title: string;
  /** Número da unidade dentro do nível, como o roadmap a nomeia. */
  unit_order: number;
  /** Nível CEFR da unidade, usado para agrupar as fichas. */
  level: string;
  /** A ficha em si: título e secções. */
  sheet: ReferenceSheet;
}

/** Step da lição de cada skill, para o título dizer de que lição é o material. */
const SKILL_TO_STEP: Record<string, string> = { grammar: "grammar_in_context" };

/** As fichas por nível, pela ordem em que o servidor as mandou. */
function byLevel(sheets: StudySheet[]): Array<{ level: string; sheets: StudySheet[] }> {
  const groups: Array<{ level: string; sheets: StudySheet[] }> = [];
  for (const sheet of sheets) {
    const last = groups[groups.length - 1];
    if (last && last.level === sheet.level) last.sheets.push(sheet);
    else groups.push({ level: sheet.level, sheets: [sheet] });
  }
  return groups;
}

/**
 * Carrega as fichas ao abrir e desenha-as agrupadas por nível, unidade e
 * secção. Uma falha do pedido mostra a mensagem de erro em vez do conteúdo.
 */
export const StudySheetModal: React.FC<{
  /** Modal visível; as fichas são recarregadas de cada vez que passa a true. */
  isOpen: boolean;
  /** Fechar o modal. */
  onClose: () => void;
  /** Skill do Practice cujas fichas se pedem ("vocabulary", "grammar", …). */
  skill: string;
  /** Variante do inglês da conta ("uk" ou "us"). */
  variant: string;
  /** Uma unidade só (o botão dentro de um exercício); omitido traz todas as desbloqueadas. */
  unitId?: string;
  /**
   * Uma secção só dessa unidade — a matéria do exercício de onde o botão foi
   * carregado. Omitida, vem a ficha inteira.
   */
  sectionId?: string;
  /**
   * As secções guardadas de quem abre o modal. Sem isto, o modal faz a sua
   * própria leitura: uma página que já tenha a lista passa-a, e as duas
   * bandas mostram o mesmo estado de *Guardada* sem repetir o pedido.
   */
  savedSections?: UseSavedSectionsReturn;
}> = ({ isOpen, onClose, skill, variant, unitId, sectionId, savedSections }) => {
  const authFetch = useAuthFetch();
  const { t } = useTranslation();
  /** Ecrã de carregamento por cima do conteúdo. */
  const [loading, setLoading] = useState(true);
  /** Fichas recebidas, pela ordem em que o servidor as mandou. */
  const [sheets, setSheets] = useState<StudySheet[]>([]);
  /** O pedido falhou — mostra a mensagem de erro. */
  const [failed, setFailed] = useState(false);
  // O *Guardar* de cada secção: uma leitura enquanto o modal está aberto, e
  // nenhuma quando quem o abre já tem a lista.
  const ownSavedSections = useSavedSections(variant, isOpen && !savedSections);
  const saved = savedSections ?? ownSavedSections;
  /** Chaves das secções abertas ("unidade-secção"). */
  const [openSections, setOpenSections] = useState<string[]>([]);
  const toggleSection = (key: string) =>
    setOpenSections((prev) => (prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]));

  useEffect(() => {
    if (!isOpen) return;
    let cancelled = false;
    /** Temporizador que tira o ecrã de carregamento; cancelado ao fechar. */
    let loaderTimer: number | undefined;
    const load = async () => {
      setLoading(true);
      setFailed(false);
      setSheets([]);
      try {
        const params = new URLSearchParams({ skill, variant });
        if (unitId) params.set("unit_id", unitId);
        if (sectionId) params.set("section_id", sectionId);
        const res = await authFetch(`/api/practice/reference-sheets/?${params.toString()}`);
        if (!res.ok) throw new Error(String(res.status));
        const data = (await res.json()) as { sheets?: StudySheet[] };
        if (cancelled) return;
        const list = Array.isArray(data.sheets) ? data.sheets : [];
        setSheets(list);
        // Uma unidade só (o botão de dentro de um exercício, que traz a secção
        // daquele exercício): as secções dela abrem já abertas, porque o aluno
        // pediu aquela matéria e não há nada que procurar. Com várias, todas
        // fechadas.
        setOpenSections(
          list.length === 1
            ? (list[0].sheet.sections ?? []).map((section) => `${list[0].unit_id}-${section.id}`)
            : [],
        );
      } catch {
        if (!cancelled) {
          setSheets([]);
          setFailed(true);
        }
      } finally {
        if (!cancelled) loaderTimer = window.setTimeout(() => setLoading(false), MODAL_LOADING_DURATION);
      }
    };
    void load();
    // Fechar o modal cancela o temporizador: sem isto, um temporizador de uma
    // abertura anterior tirava o ecrã de carregamento da abertura seguinte.
    return () => {
      cancelled = true;
      if (loaderTimer !== undefined) window.clearTimeout(loaderTimer);
    };
  }, [isOpen, skill, variant, unitId, sectionId, authFetch]);

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      loading={loading}
      loadingTitle={t("studySheetLoading")}
      labelledBy="study-sheet-modal-title"
      size="full"
      showCloseButton
    >

      <div className="mb-6 flex items-center gap-4">
        <div className="resource-icon-badge-blue">
          <BookOpen size={22} aria-hidden="true" />
        </div>
        <div>
          <h2 id="study-sheet-modal-title" className="section-title">
            {t("studyMaterial")}
          </h2>
          <p className="mt-0.5 text-sm text-white/80">{t(lessonStepMeta(SKILL_TO_STEP[skill] ?? skill).labelKey)}</p>
        </div>
      </div>

      <SpeechVoiceContext.Provider value={defaultVoice(variant)}>
        <SavedSectionsContext.Provider value={saved}>
        <SavedSectionsError />
        <div className="space-y-8">
          {/* Enquanto o pedido corre não se desenha corpo nenhum: o estado
              vazio é uma conclusão, e só vale depois de as fichas chegarem. */}
          {loading ? null : failed ? (
            <p role="alert" className="py-12 text-center text-white/90">
              {t("studySheetFailed")}
            </p>
          ) : sheets.length === 0 ? (
            <p className="py-12 text-center italic text-white/80">{t("studySheetEmpty")}</p>
          ) : (
            byLevel(sheets).map((group) => (
              <section key={group.level} className="space-y-5">
                {/* O nível só se anuncia quando há mais do que um: dentro de um
                    exercício, ou com uma unidade só, o título seria ruído. */}
                {sheets.length > 1 && (
                  <h3 className="text-sm font-black uppercase tracking-wider text-emerald-300">{group.level}</h3>
                )}
                {group.sheets.map((item) => (
                  <div key={item.unit_id} className="space-y-4 rounded-2xl border border-white/10 bg-black/20 p-4">
                    {/* Com uma secção só — o material de um exercício — a
                        unidade não se anuncia: é a unidade do exercício que o
                        aluno tem à frente, e o cabeçalho do modal já diz de
                        que lição é a matéria. */}
                    {!sectionId && (
                      <div className="space-y-1">
                        <PracticeUnitHeading
                          order={item.unit_order}
                          title={item.unit_title}
                          headingId={`study-sheet-unit-${item.unit_id}`}
                        />
                        <p lang="en" className="text-sm text-white/80">
                          {item.sheet.title}
                        </p>
                      </div>
                    )}
                    <div className="space-y-3">
                      {(item.sheet.sections ?? []).map((section) => {
                        const key = `${item.unit_id}-${section.id}`;
                        const expanded = openSections.includes(key);
                        return (
                          <div key={key} className="rounded-xl border border-white/10 bg-white/5">
                            <button
                              type="button"
                              onClick={() => toggleSection(key)}
                              aria-expanded={expanded}
                              aria-controls={`study-sheet-${key}-panel`}
                              className="flex min-h-11 w-full items-center justify-between gap-3 px-4 py-3 text-left"
                            >
                              <span lang="en" className="font-bold text-white">
                                {section.title.replace(/\*/g, "")}
                              </span>
                              <ChevronDown
                                size={16}
                                aria-hidden="true"
                                className={`shrink-0 text-white/80 transition-transform ${expanded ? "rotate-180" : ""}`}
                              />
                            </button>
                            {expanded && (
                              <div id={`study-sheet-${key}-panel`} className="border-t border-white/10 p-4">
                                <ReferenceSheetSection
                                  section={section}
                                  headingId={`study-sheet-${key}`}
                                  headingLevel={4}
                                  saveRef={
                                    section.id ? { unit_code: item.unit_id, skill, section: section.id } : undefined
                                  }
                                />
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </section>
            ))
          )}
        </div>
        </SavedSectionsContext.Provider>
      </SpeechVoiceContext.Provider>
    </Modal>
  );
};

/**
 * src/pages/dashboard/practice/PracticeSkill.tsx
 *
 * A página de um skill no Practice (Vocabulário, Gramática, Leitura,
 * Compreensão oral, Fala, Escrita): os exercícios do banco que o aluno já
 * desbloqueou nesse skill (GET /api/practice/bank/list/), numa gaveta por
 * nível e, dentro dela, por unidade e por formato. Um exercício abre a aula
 * de exercícios nesse exercício, e a aula acaba nele.
 *
 * As três coordenadas são as que o aluno tem para escolher: o nível diz-lhe
 * quando aprendeu aquilo, a unidade diz-lhe o quê, e o formato diz-lhe o que
 * vai fazer. Sem o formato, dois exercícios da mesma unidade sobre o mesmo
 * tema são duas linhas iguais.
 *
 * Os **exercícios** são só os do banco, nunca os das lições: um exercício que
 * está aqui sai da lição, e o contrário também. Os textos, as
 * transcrições e as gravações das lições reveem-se no roadmap, no modal
 * \"Conteúdo da lição\".
 *
 * O **material de estudo é a excepção**: a ficha de uma unidade é
 * a mesma nas duas bandas, e tem de estar à mão de quem pratica. O botão do
 * topo abre-a no StudySheetModal, com o mesmo ReferenceSheetSection da lição,
 * agrupada por nível e unidade. Só nas skills que têm ficha — a Leitura e a
 * Compreensão oral não têm, porque a matéria delas são os textos e as
 * transcrições, e esses vivem no modal do step.
 *
 * A saída volta ao Practice com o modal de saída, e é uma só: com exercícios na
 * lista é o X do cabeçalho; sem nada para mostrar o X não aparece e a saída é o
 * botão do estado vazio (PracticePageExit). A entrada tem o modal de
 * carregamento com o nome do cartão, como as outras páginas do Practice
 * (PracticePageModals).
 * Nenhum pedido sai antes de a variante da conta ser
 * conhecida (useLearnerSettings): uma conta US nunca recebe conteúdo UK.
 */
import React, { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { BookOpen, CheckCircle2, ChevronRight, Circle, Inbox } from "lucide-react";
import { useAuthFetch } from "../../../hooks/auth/useAuthFetch";
import { useLearnerSettings } from "../../../hooks/dashboard/practice/useLearnerSettings";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import PageTransition from "../../../components/transitions/PageTransition";
import { PracticePageModals } from "../../../components/dashboard/practice/PracticePageModals";
import { PracticeCloseButton, PracticeEmptyState } from "../../../components/dashboard/practice/PracticePageExit";
import { PracticeLevelGroup, PracticeUnitHeading } from "../../../components/dashboard/practice/PracticeLevelGroup";
import { StudySheetModal } from "../../../components/common/reference/StudySheetModal";
import { usePracticePageExit } from "../../../hooks/dashboard/practice/usePracticePageExit";
import { useSavedSections } from "../../../hooks/dashboard/practice/useSavedSections";
import { useChatBlockGate } from "../../../hooks/chat/useChatBlockGate";
import { ActivityBusyModal } from "../../../components/chat/ActivityBusyModal";
import { useActivityLock } from "../../../hooks/system/useActivityLock";
import { ChatBlockedModal } from "../../../components/chat/ChatBlockedModal";
import { SavedShortcut } from "../../../components/dashboard/practice/SavedShortcut";
import { renderBold } from "../../../components/chat/assessment/utils/markdown";
import { CEFR_LEVELS } from "../../../types";
import { BANK_TYPE_ORDER, bankTypeLabelKey, type BankSkill } from "../../../lib/practiceBank";

// Um exercício na resposta de GET /api/practice/bank/list/
// (selectors/practice/practice_bank.py: practice_bank_list). Vem sem conteúdo
// e sem respostas: só o que a lista da página mostra.
interface BankListItem {
  /** Identificador do exercício no banco, usado para o abrir. */
  id: number;
  /** Código da unidade a que o exercício pertence (ex.: "A1_U1"). */
  unit_code: string;
  /** Título da unidade, mostrado no cabeçalho do grupo. */
  unit_title: string;
  /** Número da unidade dentro do nível, como o roadmap a nomeia. */
  unit_order: number;
  /** Nível CEFR da unidade. */
  level: string;
  /** Formato do exercício (os tipos do banco do Practice). */
  exercise_type: string;
  /** Tema do exercício, tirado do conteúdo; string vazia quando não tem. */
  topic: string;
  /** True se o aluno já tentou este exercício alguma vez. */
  done: boolean;
  /** Data ISO da última tentativa, ou null se nunca foi tentado. */
  last_attempt: string | null;
}

/**
 * Skills com ficha de conteúdo. A Leitura e a Compreensão oral não têm: a
 * matéria delas são os textos e as transcrições, que se reveem no modal do
 * step no roadmap. Sem isto, o botão abria um modal vazio.
 */
const SKILLS_WITH_SHEET = ["vocabulary", "grammar", "speaking", "writing"] as const;

/** Título e descrição de cada skill (as chaves dos cartões do Practice). */
const SKILL_COPY: Record<BankSkill, { title: string; description: string }> = {
  vocabulary: { title: "myVocabulary", description: "myVocabularyDesc" },
  grammar: { title: "myGrammar", description: "myGrammarDesc" },
  reading: { title: "myReading", description: "myReadingDesc" },
  listening: { title: "myListening", description: "myListeningDesc" },
  speaking: { title: "mySpeaking", description: "mySpeakingDesc" },
  writing: { title: "myWriting", description: "myWritingDesc" },
};

/** A página de um skill: lista os exercícios desbloqueados desse skill, por nível e unidade. */
const PracticeSkill: React.FC<{ skill: BankSkill }> = ({ skill }) => {
  const navigate = useNavigate();
  const authFetch = useAuthFetch();
  const { t } = useTranslation();
  const { variant, ready } = useLearnerSettings();
  const { leaving, leave } = usePracticePageExit();
  // A porta das conversas: a aula de um exercício não abre com a conta
  // bloqueada.
  const chatGate = useChatBlockGate();
  // A porta das actividades: a conta não corre duas ao mesmo tempo
  // (hooks/system/useActivityLock.ts).
  const activityGate = useActivityLock(null);
  // Lida aqui e passada ao modal: a contagem do atalho e o *Guardada* de cada
  // secção vêm da mesma lista.
  const savedSections = useSavedSections(variant, ready);

  const [exercises, setExercises] = useState<BankListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);
  const [sheetOpen, setSheetOpen] = useState(false);

  useEffect(() => {
    if (!ready) return;
    let cancelled = false;
    const load = async () => {
      try {
        const params = new URLSearchParams({ skill, variant });
        const listRes = await authFetch(`/api/practice/bank/list/?${params.toString()}`);
        if (!listRes.ok) throw new Error(String(listRes.status));
        const data = await listRes.json();
        if (cancelled) return;
        setExercises(Array.isArray(data?.exercises) ? data.exercises : []);
        setFailed(false);
      } catch {
        if (!cancelled) setFailed(true);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [ready, variant, skill, authFetch]);

  // Por nível (ordem CEFR) → unidade → formato do exercício. O formato é o que
  // distingue dois exercícios da mesma unidade sobre o mesmo tema: sem ele a
  // lista parece repetida, e é por ele que o aluno escolhe o que quer treinar.
  const groups = useMemo(() => {
    type TypeGroup = { type: string; items: BankListItem[] };
    type UnitGroup = { title: string; order: number; types: Map<string, TypeGroup> };
    const byLevel = new Map<string, Map<string, UnitGroup>>();
    for (const item of exercises) {
      const units = byLevel.get(item.level) ?? new Map<string, UnitGroup>();
      const unit =
        units.get(item.unit_code) ??
        { title: item.unit_title, order: item.unit_order, types: new Map<string, TypeGroup>() };
      const type = unit.types.get(item.exercise_type) ?? { type: item.exercise_type, items: [] };
      type.items.push(item);
      unit.types.set(item.exercise_type, type);
      units.set(item.unit_code, unit);
      byLevel.set(item.level, units);
    }
    /** Um formato que não está na ordem fixa vai para o fim. */
    const rank = (type: string) => {
      const index = BANK_TYPE_ORDER.indexOf(type);
      return index === -1 ? BANK_TYPE_ORDER.length : index;
    };
    return CEFR_LEVELS.filter((level) => byLevel.has(level)).map((level) => {
      const units = [...(byLevel.get(level) ?? new Map<string, UnitGroup>()).entries()].map(
        ([code, unit]) => ({
          code,
          title: unit.title,
          order: unit.order,
          types: [...unit.types.values()].sort((a, b) => rank(a.type) - rank(b.type)),
        }),
      );
      const items = units.flatMap((unit) => unit.types.flatMap((type) => type.items));
      return { level, units, total: items.length, done: items.filter((item) => item.done).length };
    });
  }, [exercises]);

  // Gaveta aberta. Uma só de cada vez: com seis níveis, abrir várias põe no
  // ecrã o mesmo amontoado que as gavetas resolvem. Abre no primeiro nível que
  // ainda tem exercícios por fazer — é onde o aluno vai —, e no primeiro de
  // todos quando já não há nenhum.
  // null: o aluno ainda não escolheu, e vale o nível calculado. "": fechou a
  // gaveta que estava aberta, e nenhuma fica — um código de nível nunca é "".
  const [openLevel, setOpenLevel] = useState<string | null>(null);
  const defaultLevel =
    (groups.find((group) => group.done < group.total) ?? groups[0])?.level ?? null;
  // Enquanto o aluno não escolher, vale o nível calculado: a lista chega depois
  // do primeiro render e o estado não pode ser semeado no useState.
  const activeLevel = openLevel ?? defaultLevel;

  // Abrir um exercício é abrir a aula dele, que é uma conversa: com a conta
  // bloqueada fica o aviso e não se sai desta página.
  const openExercise = async (id: number) => {
    if (!(await chatGate.checkBeforeEntering())) return;
    if (!(await activityGate.checkBeforeEntering("practice-bank"))) return;
    navigate(`/practice/${skill}/exercises?exerciseId=${id}`);
  };

  const copy = SKILL_COPY[skill];
  // O skill desta página quando ele tem ficha, já no tipo dos filtros dos
  // Guardados: os quatro com ficha são também quatro dos filtros.
  const sheetSkill = SKILLS_WITH_SHEET.find((entry) => entry === skill) ?? null;
  const hasSheet = sheetSkill !== null;
  const doneCount = exercises.filter((item) => item.done).length;
  const savedCount = savedSections.items.filter((item) => item.skill === skill).length;
  // A mesma condição decide o corpo e a saída: com a lista à vista, o X do
  // cabeçalho; sem ela, o botão do estado vazio.
  const hasContent = !loading && !failed && exercises.length > 0;

  return (
    <PageTransition>
      <PracticePageModals card={t(copy.title)} entering={loading} leaving={leaving} />
      <ChatBlockedModal
        isOpen={chatGate.blocked}
        blockedUntil={chatGate.blockedUntil}
        onClose={chatGate.dismiss}
      />
      <ActivityBusyModal busyWith={activityGate.busyWith} onClose={activityGate.dismiss} />
      {hasSheet && (
        <StudySheetModal
          isOpen={sheetOpen}
          onClose={() => setSheetOpen(false)}
          skill={skill}
          variant={variant}
          savedSections={savedSections}
        />
      )}
      <div className="mt-4 w-full pb-32 lg:mt-10">
        <header className="mx-auto mb-10 flex w-full max-w-5xl items-start justify-between gap-4 px-6">
          <div>
            <h1 className="text-4xl font-black uppercase tracking-tight text-white md:text-5xl">{t(copy.title)}</h1>
            <p className="mt-2 text-base text-white/80">{t(copy.description)}</p>
          </div>
          <div className="flex shrink-0 items-center gap-3">
            {/* Só as skills com ficha têm secções para guardar, e o atalho só
                aparece quando há alguma: o filtro dos Guardados é o skill. */}
            {sheetSkill && !loading && (
              <SavedShortcut filter={sheetSkill} count={savedCount} onLeave={leave} />
            )}
            {hasSheet && !loading && (
              <button
                type="button"
                onClick={() => setSheetOpen(true)}
                className="flex min-h-11 items-center gap-2 rounded-xl border border-white/40 bg-white/5 px-3 text-xs font-bold uppercase tracking-wider text-white transition-colors hover:bg-white/10"
              >
                <BookOpen size={16} aria-hidden="true" />
                {t("studyMaterial")}
              </button>
            )}
            {hasContent && <PracticeCloseButton onLeave={() => leave("/dashboard/practice")} />}
          </div>
        </header>

        <div className="mx-auto max-w-5xl space-y-6 px-6">
          {loading ? null : failed ? (
            <PracticeEmptyState
              icon={<Inbox size={32} />}
              body={t("practiceSkillFailed")}
              alert
              onLeave={() => leave("/dashboard/practice")}
            />
          ) : exercises.length === 0 ? (
            <PracticeEmptyState
              icon={<Inbox size={32} />}
              body={t("practiceSkillEmpty")}
              onLeave={() => leave("/dashboard/practice")}
            />
          ) : (
            <>
              <p className="text-sm font-bold text-white/80">
                {t("practiceSkillProgress")
                  .replace("{done}", String(doneCount))
                  .replace("{total}", String(exercises.length))}
              </p>

              {groups.map((group) => (
                <PracticeLevelGroup
                  key={group.level}
                  level={group.level}
                  summary={t("practiceSkillProgress")
                    .replace("{done}", String(group.done))
                    .replace("{total}", String(group.total))}
                  open={group.level === activeLevel}
                  onToggle={() => setOpenLevel(group.level === activeLevel ? "" : group.level)}
                  idPrefix={`practice-level-${group.level}`}
                >
                  {group.units.map((unit) => (
                    <div key={unit.code} className="space-y-4">
                      <PracticeUnitHeading order={unit.order} title={unit.title} />
                      {unit.types.map((type) => (
                        <div key={type.type} className="space-y-2">
                          <h4 className="text-xs font-black uppercase tracking-widest text-white/60">
                            {t(bankTypeLabelKey(type.type))}
                          </h4>
                          <ul className="grid gap-4 sm:grid-cols-2">
                            {type.items.map((item, _index, all) => {
                              // Dentro do mesmo formato, dois exercícios da
                              // unidade podem tratar o mesmo tema: aí o número
                              // separa-os.
                              const sameTopic = all.filter((other) => other.topic === item.topic);
                              const order = sameTopic.length > 1 ? sameTopic.indexOf(item) + 1 : 0;
                              return (
                                <li key={item.id}>
                                  <button
                                    type="button"
                                    onClick={() => void openExercise(item.id)}
                                    className="flex min-h-16 w-full items-center gap-3 rounded-2xl border border-white/10 bg-white/5 p-5 text-left transition-colors hover:bg-white/10"
                                  >
                                    {item.done ? (
                                      <CheckCircle2 size={20} aria-hidden="true" className="shrink-0 text-emerald-300" />
                                    ) : (
                                      <Circle size={20} aria-hidden="true" className="shrink-0 text-white/60" />
                                    )}
                                    <span lang="en" className="flex-1 font-bold text-white">
                                      {renderBold(item.topic)}
                                      {order > 0 && <span className="text-white/80"> ({order})</span>}
                                    </span>
                                    <span className="text-xs font-bold text-white/80">
                                      {item.done ? t("practiceSkillDone") : t("practiceSkillNew")}
                                    </span>
                                    <ChevronRight size={18} aria-hidden="true" className="shrink-0 text-white/60" />
                                  </button>
                                </li>
                              );
                            })}
                          </ul>
                        </div>
                      ))}
                    </div>
                  ))}
                </PracticeLevelGroup>
              ))}
            </>
          )}

        </div>
      </div>
    </PageTransition>
  );
};

export default PracticeSkill;

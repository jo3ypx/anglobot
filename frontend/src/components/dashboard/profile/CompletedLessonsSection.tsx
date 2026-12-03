/**
 * src/components/dashboard/profile/CompletedLessonsSection.tsx
 *
 * Secção "Lições concluídas" da página de Perfil, em três camadas: uma gaveta
 * por nível, dentro dela uma gaveta por unidade, e dentro dessa uma linha por
 * lição concluída, com a data e o relatório que o aluno viu no fim do step (o
 * botão abre-o). Um step sem relatório gravado aparece só com o nome.
 *
 * **A ordem é a data mais recente em cima**, nos níveis e nas unidades. As
 * lições dentro de uma unidade são a excepção e seguem a ordem do roadmap: uma
 * unidade lê-se na ordem em que se estuda. Quem ordena é o servidor
 * (selectors/user/progress.py: completed_steps_by_unit_get), e por isso agrupar
 * por nível pela ordem em que as unidades chegam dá os níveis já ordenados.
 *
 * **A data de uma unidade é a da sua lição mais recente**, que é a que a
 * ordena. A data em que a unidade fechou é a do Progress Check e vive na
 * secção dele; mostrá-la aqui era ordenar por uma data e apresentar outra.
 *
 * O "progress_check" não aparece nesta lista: não é uma lição e tem secção
 * própria. Quem o tira é o servidor, no mesmo selector.
 *
 * Cada linha abre também o **conteúdo** da lição (StepContentModal), o mesmo
 * modal do cartão do step no roadmap: material de estudo, as gravações desse
 * step e o que o aluno escreveu. Sem isto, rever uma lição obriga a ir ao
 * roadmap e a encontrar lá o nível, a unidade e o cartão — um percurso que
 * piora a cada unidade nova, enquanto esta lista já tem a unidade e o step à
 * mão. Qual dos dois modais abre fica com o aluno: o resumo do fim é o que ele
 * recebeu nesse dia, o conteúdo é a lição em si.
 *
 * O estado de quais resumos estão abertos vive no Profile.tsx e chega por
 * prop, como nas secções do exame e do Progress Check. Qual step tem o
 * conteúdo aberto é estado local: é um de cada vez e ninguém de fora precisa
 * de saber qual.
 */
import React, { useState } from "react";
import { BookOpen, CheckCircle2, ChevronDown, Circle, FileText } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { STEP_CONFIG } from "../roadmap/roadmapUtils";
import { StepReport } from "../../chat/lesson/StepReport";
import { StepContentModal } from "../roadmap/StepContentModal";
import { InfoToggle } from "./InfoTile";
import { ProfileLevelDrawer } from "./ProfileLevelDrawer";
import { profilePanelId, profileShortDate } from "../../../lib/profileLists";
import type { CompletedStepDetail, CompletedUnitDetail } from "../../../hooks/dashboard/profile/profileTypes";

/**
 * As lições de uma unidade, como a lista as desenha: o detalhe de cada uma
 * quando o servidor o mandou, e só os identificadores quando não.
 */
function unitLessons(unit: CompletedUnitDetail): CompletedStepDetail[] {
  return unit.steps_detail.length
    ? unit.steps_detail
    : unit.steps.map((stepId) => ({ step_id: stepId, completed_at: null, report: null }));
}

/**
 * A data da lição mais recente da unidade, ou null se nenhuma a tiver.
 *
 * É a data que o cabeçalho mostra e por que a lista está ordenada. As lições
 * vêm pela ordem do roadmap e não pela data, por isso a mais recente não é a
 * da primeira linha: procura-se em todas.
 */
function unitNewestAt(unit: CompletedUnitDetail): string | null {
  const datas = unitLessons(unit)
    .map((step) => step.completed_at)
    .filter((data): data is string => Boolean(data));
  return datas.length ? datas.reduce((a, b) => (a > b ? a : b)) : null;
}

/**
 * O contador das lições, com a forma do singular.
 *
 * Uma unidade com a Introduction feita e mais nada mostrava "1 lessons". O
 * contador aparece na gaveta do nível e no cabeçalho da unidade, e é a mesma
 * função nos dois para não concordarem só por acaso.
 *
 * @param n Quantas lições.
 * @param t O tradutor da interface.
 */
function lessonsCount(n: number, t: (key: string) => string): string {
  return n === 1
    ? t("completedLessonsCountOne")
    : t("completedLessonsCount").replace("{n}", String(n));
}

/** Um nível com as suas unidades, como as gavetas o desenham. */
interface LevelGroup {
  /** Código CEFR do nível ("A1"), ou "" quando o servidor não o soube. */
  level: string;
  /** As unidades desse nível, pela ordem em que o servidor as mandou. */
  units: CompletedUnitDetail[];
}

/**
 * Agrupa as unidades por nível **sem as reordenar**.
 *
 * O servidor já as manda da mais recente para a mais antiga, por isso a ordem
 * em que os níveis aparecem aqui é a da sua unidade mais recente — que é
 * exactamente a ordem que a secção quer. Reordenar seria repetir o trabalho e
 * arriscar discordar dele.
 */
function groupByLevel(units: CompletedUnitDetail[]): LevelGroup[] {
  const groups: LevelGroup[] = [];
  for (const unit of units) {
    const last = groups.find((g) => g.level === unit.level);
    if (last) last.units.push(unit);
    else groups.push({ level: unit.level, units: [unit] });
  }
  return groups;
}


/** Props da `CompletedLessonsSection`. */
interface CompletedLessonsSectionProps {
  /** Unidades com lições concluídas, pela ordem em que o servidor as mandou. */
  units: CompletedUnitDetail[];
  /** Os dados ainda estão a carregar; mostra os esqueletos. */
  loading: boolean;
  /** Chaves "unit_code:step_id" com o resumo aberto. */
  expandedKeys: string[];
  /** Abre ou fecha o resumo do step indicado. */
  onToggle: (key: string) => void;
  /** A explicação da secção está aberta. */
  infoOpen: boolean;
  /** Abre ou fecha a explicação da secção. */
  onToggleInfo: () => void;
  /**
   * Variante do inglês da conta, que o modal do conteúdo precisa de saber: o
   * material de uma lição é diferente em UK e US.
   */
  variant: string;
}

/**
 * Desenha uma entrada por unidade, com os seus steps concluídos; o step
 * aberto mostra por baixo o resumo que o motor das lições gerou.
 */
export const CompletedLessonsSection: React.FC<CompletedLessonsSectionProps> = ({
  units,
  loading,
  expandedKeys,
  onToggle,
  infoOpen,
  onToggleInfo,
  variant,
}) => {
  const { t } = useTranslation();
  /**
   * A lição com o conteúdo aberto, ou null. Guarda a unidade inteira e o step
   * porque o modal precisa do código e do título da unidade, e não só do step.
   */
  const [openStep, setOpenStep] = useState<
    { unit: CompletedUnitDetail; stepId: string; stepLabel: string } | null
  >(null);
  /**
   * Códigos das unidades com a lista de lições aberta. Começa vazio: com os
   * sete steps de cada unidade sempre à vista, a lista cresce uma unidade de
   * cada vez e deixa de se poder percorrer. Fechadas, a secção mostra as
   * unidades e abre-se a que interessa.
   */
  const [openUnits, setOpenUnits] = useState<string[]>([]);
  const toggleUnit = (code: string) =>
    setOpenUnits((open) => (open.includes(code) ? open.filter((c) => c !== code) : [...open, code]));
  // O número do canto conta as linhas desenhadas: são lições, não unidades.
  const total = units.reduce((count, unit) => count + unitLessons(unit).length, 0);
  const levels = groupByLevel(units);

  return (
    <div className="profile-section">
      <InfoToggle
        id="completed-lessons"
        metric={t("completedLessons")}
        info={t("completedLessonsInfo")}
        open={infoOpen}
        onToggle={onToggleInfo}
        trailing={
          !loading && (
            <span className="ml-auto px-3 py-1 bg-emerald-500/10 border border-emerald-500/20 rounded-full text-emerald-300 text-xs font-black uppercase tracking-widest">
              {total}
            </span>
          )
        }
      >
        <BookOpen size={24} className="text-emerald-300" aria-hidden="true" />
        <h3 className="text-xl font-bold italic uppercase tracking-tighter">
          {t("completedLessons")}
        </h3>
      </InfoToggle>
      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div
              key={i}
              className="h-14 bg-white/5 rounded-2xl animate-pulse"
            />
          ))}
        </div>
      ) : units.length === 0 ? (
        <div className="flex flex-col items-center py-8 gap-3">
          <CheckCircle2 size={36} className="text-white/80" />
          <p className="text-white/80 text-sm italic">
            {t("noLessonsYet")}
          </p>
        </div>
      ) : (
        // Uma gaveta por nível e, dentro dela, uma caixa por unidade com steps
        // concluídos ("Unit N — Título"), com os steps por baixo. O visto verde
        // só aparece com a unidade terminada (`unit_completed`). A lista tem
        // scroll próprio, nos dois eixos.
        //
        // O `min-w-max` da camada de dentro é o que faz o scroll horizontal
        // funcionar em ecrãs estreitos. Sem ele, as caixas das unidades enchem
        // a largura do contentor e o conteúdo largo — o cabeçalho com a data, e
        // os títulos compridos das lições — ficava cortado pelo
        // `overflow-hidden` que arredonda os cantos dessas caixas, sem chegar a
        // alargar o contentor nem a fazer aparecer barra nenhuma. Com ele, a
        // pilha toda toma a largura do conteúdo mais largo e o contentor passa
        // a ter o que rolar. Em ecrãs largos não muda nada: `min-width` só pesa
        // quando o conteúdo é mais largo do que o espaço disponível.
        <div className="max-h-96 overflow-auto custom-scrollbar pr-4">
          <div className="min-w-max space-y-3">
          {levels.map((group, levelIndex) => {
          const levelLessons = group.units.reduce((n, u) => n + unitLessons(u).length, 0);
          // A data do nível é a da unidade mais recente, que é a primeira: o
          // servidor já as mandou ordenadas.
          return (
          <ProfileLevelDrawer
            key={group.level || "sem-nivel"}
            level={group.level}
            summary={lessonsCount(levelLessons, t)}
            date={unitNewestAt(group.units[0])}
            accentClass="text-emerald-300"
            defaultOpen={levelIndex === 0}
            panelId={profilePanelId("completed-level", group.level)}
          >
          {group.units.map((unit) => {
          const unitOpen = openUnits.includes(unit.unit_code);
          const unitPanelId = profilePanelId("completed-unit", unit.unit_code);
          const unitTitle = `${t("unitLabel")} ${unit.unit_order} — ${unit.unit_title}`;
          return (
            <div
              key={unit.unit_code}
              className="bg-white/5 border border-white/5 rounded-2xl overflow-hidden"
            >
              {/* O cabeçalho da unidade é o botão que abre e fecha a lista das
                  suas lições; a data da unidade concluída fica no mesmo sítio. */}
              <button
                type="button"
                onClick={() => toggleUnit(unit.unit_code)}
                aria-expanded={unitOpen}
                aria-controls={unitPanelId}
                className="flex w-full min-w-max min-h-11 items-center justify-between gap-4 px-6 py-4 text-left hover:bg-white/5 transition-colors"
              >
                <div className="flex items-center gap-4 min-w-0">
                  {unit.unit_completed ? (
                    <CheckCircle2
                      size={18}
                      className="text-emerald-300 shrink-0"
                    />
                  ) : (
                    <Circle
                      size={18}
                      className="text-white/80 shrink-0"
                    />
                  )}
                  <div className="min-w-0">
                    <p className="text-white text-sm font-bold truncate">
                      {unitTitle}
                    </p>
                    <p className="text-white/80 text-xs uppercase tracking-widest font-bold mt-0.5">
                      {lessonsCount(unitLessons(unit).length, t)}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-4 shrink-0">
                  {/* A data da lição mais recente da unidade, que é a que a
                      ordena. A data em que a unidade fechou é a do Progress
                      Check e está na secção dele. */}
                  {unitNewestAt(unit) && (
                    <span className="text-white/80 text-xs font-bold uppercase tracking-widest">
                      {profileShortDate(unitNewestAt(unit))}
                    </span>
                  )}
                  <ChevronDown
                    size={18}
                    aria-hidden="true"
                    className={`text-white/80 transition-transform ${unitOpen ? "rotate-180" : ""}`}
                  />
                </div>
              </button>
              {/* Uma linha por lição concluída, com a data e o relatório do
                  fim, desenhado pelo mesmo StepReport que o modal do fim
                  usa. */}
              <ul id={unitPanelId} hidden={!unitOpen} className="border-t border-white/5">
                {unitLessons(unit).map((step) => {
                  const key = `${unit.unit_code}:${step.step_id}`;
                  const open = expandedKeys.includes(key);
                  const hasReport = step.report !== null;
                  const panelId = `completed-step-${key.replace(/[^a-zA-Z0-9_-]/g, "-")}`;
                  const stepLabel = t(STEP_CONFIG[step.step_id]?.labelKey ?? step.step_id);
                  return (
                    <li key={key} className="border-b border-white/5 last:border-b-0">
                      <div className="flex items-center gap-3 px-6 py-3">
                        <span className="flex-1 min-w-0 truncate text-sm font-bold text-white">
                          {stepLabel}
                        </span>
                        {step.completed_at && (
                          <span className="shrink-0 text-xs font-bold uppercase tracking-widest text-white/80">
                            {profileShortDate(step.completed_at)}
                          </span>
                        )}
                        {/* Abre a lição em si, no mesmo modal do roadmap. Está
                            em todas as linhas, com relatório ou sem ele: uma
                            lição sem resumo guardado tem material de estudo na
                            mesma. */}
                        <button
                          type="button"
                          onClick={() => setOpenStep({ unit, stepId: step.step_id, stepLabel })}
                          aria-label={`${t(
                            step.step_id === "lesson_intro"
                              ? "stepContentButtonIntro"
                              : "stepContentButton",
                          )}: ${stepLabel}`}
                          className="flex min-h-11 shrink-0 items-center gap-1.5 rounded-lg px-3 text-xs font-black uppercase tracking-widest text-emerald-300 hover:bg-white/5"
                        >
                          <FileText size={13} aria-hidden="true" />
                          {t(
                            step.step_id === "lesson_intro"
                              ? "stepContentButtonIntro"
                              : "stepContentButton",
                          )}
                        </button>
                        {hasReport && (
                          <button
                            type="button"
                            onClick={() => onToggle(key)}
                            aria-expanded={open}
                            aria-controls={panelId}
                            aria-label={`${t(open ? "hideFeedback" : "showFeedback")}: ${stepLabel}`}
                            className="min-h-11 shrink-0 rounded-lg px-3 text-xs font-black uppercase tracking-widest text-indigo-200 hover:bg-white/5"
                          >
                            {t(open ? "hideFeedback" : "showFeedback")}
                          </button>
                        )}
                      </div>
                      {open && hasReport && (
                        <div id={panelId} className="px-6 pb-4">
                          <StepReport report={step.report} />
                        </div>
                      )}
                    </li>
                  );
                })}
              </ul>
            </div>
          );
          })}
          </ProfileLevelDrawer>
          );
          })}
          </div>
        </div>
      )}

      {/* Um só modal para a secção inteira, com os dados da linha que o
          abriu: montar um por linha punha dezenas de modais fechados na
          árvore, cada um com os seus efeitos. */}
      {openStep && (
        <StepContentModal
          isOpen
          onClose={() => setOpenStep(null)}
          unitCode={openStep.unit.unit_code}
          unitTitle={openStep.unit.unit_title}
          step={openStep.stepId}
          stepLabel={openStep.stepLabel}
          variant={variant}
        />
      )}
    </div>
  );
};

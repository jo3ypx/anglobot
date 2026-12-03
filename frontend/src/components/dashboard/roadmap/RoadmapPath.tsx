/**
 * src/components/dashboard/roadmap/RoadmapPath.tsx
 *
 * Percurso do roadmap: separador de cada nível (expandido ou resumido), gaveta
 * de cada unidade, cartões dos steps, cartão do Progress Check e cartão do
 * exame de nível. O estado do nível e as acções vêm de Lessons.tsx por prop; o
 * das gavetas das unidades vive aqui, porque mais ninguém precisa de saber
 * qual está aberta.
 *
 * **Aberto só onde o aluno vai.** O nível actual está sempre aberto e não
 * colapsa; os outros nascem fechados. Dentro de um nível aberto, a unidade
 * actual está sempre aberta e não colapsa; as outras nascem fechadas, com uma
 * linha que diz quantas lições têm. Sem isto um nível com seis unidades punha
 * quase cinquenta cartões num scroll só.
 *
 * **Uma unidade em construção não é gaveta.** Mostra os steps que já tem e o
 * blur a seguir, como antes: não há nada para fechar, e o blur tem de ficar à
 * vista para se perceber porque é que o percurso acaba ali.
 *
 * **A âncora do step actual (`CURRENT_ANCHOR_ID`) nunca cai dentro de uma
 * gaveta fechada**, e é por isso que a unidade actual não colapsa: o botão
 * flutuante de Lessons.tsx faz scroll até ela, e um elemento com `hidden` não
 * tem posição no ecrã.
 *
 * O que ainda não existe fica tapado com blur (UnderConstruction): dentro de um
 * nível, a primeira unidade em construção (unit.under_construction) mostra os
 * steps que já tem e, a seguir, o blur tapa o resto até ao fim do nível — o
 * Progress Check dela, as unidades seguintes e o exame. Um nível sem nenhum
 * step fica todo tapado. Um nível construído sem exame (level.has_exam) mostra
 * o blur no lugar do cartão do exame.
 *
 * Duas excepções: uma unidade **só Introduction**
 * (unit.intro_only) não tem Progress Check e por isso não desenha esse cartão;
 * e com a feature flag `level_exam_unlocked` o cartão do exame aparece mesmo
 * com unidades por fazer (demonstrações), por baixo do blur em vez de ficar
 * tapado por ele.
 */

import React, { useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { useFeatureFlags } from "../../../hooks/system/useFeatureFlags";
import { cefrLabelKey } from "../../../lib/cefrLabels";
import type {
  RoadmapResponse,
  RoadmapLevel,
  RoadmapUnit,
  EnglishVariant,
} from "../../../hooks/dashboard/roadmap/useRoadmap";
import {
  getUnitSteps,
  getStepStatus,
  getProgressCheckStatus,
  unitIsOpen,
  CURRENT_ANCHOR_ID,
} from "./roadmapUtils";
import { StepCard } from "./StepCard";
import { Connector } from "./Connector";
import { ProgressCheckCard } from "./ProgressCheckCard";
import { FinalExamCard } from "./FinalExamCard";
import { UnderConstruction } from "./UnderConstruction";

/** Props do `RoadmapPath`. */
interface RoadmapPathProps {
  /** O roadmap inteiro: níveis, unidades e o ponto onde o aluno vai. */
  roadmap: RoadmapResponse;
  /** Variante do inglês da conta. */
  activeVariant: EnglishVariant;
  /** Chaves "unidade:recurso" já abertas, para tirar o ponto de notificação. */
  viewedResources: Set<string>;
  /** Diz se um nível está expandido. */
  isLevelExpanded: (
    level: RoadmapLevel,
    levelIndex: number,
    totalLevels: number,
  ) => boolean;
  /** Abre ou fecha um nível ao carregar no seu cabeçalho. */
  toggleLevel: (
    levelId: string,
    currentlyExpanded: boolean,
    isCurrentLevel: boolean,
  ) => void;
  /** Abre a lição de um step pela primeira vez. */
  startStep: (unit: RoadmapUnit, step: string) => void | Promise<void>;
  /** Reabre um step já concluído, em modo de revisão. */
  reviewStep: (unit: RoadmapUnit, step: string) => void;
  /** Regista que um recurso de um step foi aberto. */
  markResourceOpened: (unitCode: string, resourceKey: string) => void;
}

/**
 * Desenha o percurso: um bloco por nível e, dentro dos expandidos, os cartões
 * de cada unidade, o Progress Check e, no fim do nível, o exame.
 */
export const RoadmapPath: React.FC<RoadmapPathProps> = ({
  roadmap,
  activeVariant,
  viewedResources,
  isLevelExpanded,
  toggleLevel,
  startStep,
  reviewStep,
  markResourceOpened,
}) => {
  const { t } = useTranslation();
  // Demonstrações: com a flag ligada o exame aparece à mesma (o servidor só
  // exige que o nível tenha exame nesta variante).
  const { level_exam_unlocked: examUnlocked } = useFeatureFlags();
  // Unidades que o aluno abriu ou fechou à mão. O que não estiver aqui nasce
  // fechado; a unidade actual ignora isto e está sempre aberta.
  //
  // Fica com os outros hooks, **antes** do `return null` do roadmap vazio: um
  // hook depois de uma saída antecipada muda de ordem entre dois renders, e o
  // React conta-os pela ordem.
  const [unitToggles, setUnitToggles] = useState<Record<string, boolean>>({});
  const toggleUnit = (unitId: string) =>
    setUnitToggles((abertas) => ({ ...abertas, [unitId]: !(abertas[unitId] ?? false) }));

  if (!roadmap.levels.length) return null;

  const completedSteps = roadmap.completed_steps ?? [];
  const currentUnitId = roadmap.current_unit_id;
  // Sem step actual (aluno novo), o step actual é o primeiro da lista,
  // lesson_intro.
  const currentStepId = roadmap.current_step_id ?? "lesson_intro";

  const elements: React.ReactNode[] = [];
  let globalStepCounter = 1;
  // Só o primeiro elemento actual recebe CURRENT_ANCHOR_ID, mesmo que os dados
  // tenham mais do que um.
  let currentRefAssigned = false;
  // O último nível (o actual) tem uma unidade em construção: o exame fica
  // debaixo do blur dela e não se desenha à parte.
  let lastLevelUnderConstruction = false;

  roadmap.levels.forEach((level, levelIndex) => {
    const totalLevels = roadmap.levels.length;
    const isCurrentLevel = levelIndex === totalLevels - 1;
    const expanded = isLevelExpanded(level, levelIndex, totalLevels);
    const unitsCompleted = level.units.every(
      (u) => u.lock_status === "completed",
    );
    // O visto do separador é o do **exame aprovado**, e não o das unidades
    // todas feitas: é o exame que certifica o nível, como o Progress Check
    // certifica a unidade. Quem acabou as unidades e não fez o exame vê o
    // cartão dele a seguir, por fazer.
    const fullyCompleted = level.exam_passed;
    const unitCount = level.units.length;
    const levelTitle = `${level.cefr} — ${t(cefrLabelKey(level.cefr))}`;
    // O nome acessível de um botão junta o texto dos filhos cortando os espaços
    // das pontas de cada um, e o selo do nível concluído é um <span> à parte:
    // sem o aria-label lia-se "B1 — Intermediate✓ Completed".
    const levelLabel = fullyCompleted
      ? `${levelTitle} · ${t("levelCompletedBadge")}`
      : levelTitle;

    elements.push(
      <button
        key={`level-sep-${level.id}`}
        type="button"
        onClick={
          isCurrentLevel
            ? undefined
            : () => toggleLevel(level.id, expanded, isCurrentLevel)
        }
        disabled={isCurrentLevel}
        aria-disabled={isCurrentLevel}
        aria-label={levelLabel}
        // O nível actual nunca colapsa; os outros dizem se estão abertos.
        aria-expanded={isCurrentLevel ? undefined : expanded}
        className={`min-h-11 min-w-11 w-full flex items-center gap-3 ${levelIndex > 0 ? "mt-16" : "mt-2"} mb-4 group ${isCurrentLevel ? "" : "cursor-pointer"}`}
      >
        <div className="h-px flex-1 bg-white/10" />
        <span
          className={`flex items-center gap-2 text-xs font-black uppercase tracking-[0.3em] px-6 py-2 rounded-full border transition-colors ${
            fullyCompleted
              ? "text-white/80 border-white/10 bg-white/[0.03] group-hover:bg-white/[0.06]"
              : "text-white/80 border-white/15 bg-white/5 group-hover:bg-white/10"
          }`}
        >
          {!isCurrentLevel &&
            (expanded ? (
              <ChevronDown size={14} aria-hidden="true" />
            ) : (
              <ChevronRight size={14} aria-hidden="true" />
            ))}
          {levelTitle}
          {fullyCompleted && (
            <span className="text-emerald-400/70 normal-case tracking-normal font-semibold">
              ✓ {t("levelCompletedBadge")}
            </span>
          )}
        </span>
        <div className="h-px flex-1 bg-white/10" />
      </button>,
    );

    if (!expanded) {
      // Nível resumido: uma linha com o número de unidades, que expande o nível
      // ao clicar.
      elements.push(
        <button
          key={`level-summary-${level.id}`}
          type="button"
          onClick={() => toggleLevel(level.id, expanded, isCurrentLevel)}
          className="w-full mb-4 py-3 px-6 text-center text-white/80 text-xs font-medium hover:text-white/80 transition-colors"
        >
          {unitCount} {unitCount === 1 ? t("unitSingular") : t("unitPlural")} · {t("tapToReviewLevel")}
        </button>,
      );
      return;
    }

    // As unidades de um nível aparecem directamente, sem sub-níveis. Depois da
    // primeira unidade em construção, o resto do nível fica tapado.
    let stepsInLevel = 0;
    for (const unit of level.units) {
      const steps = getUnitSteps(unit);
      stepsInLevel += steps.length;

      // Unidade em construção sem nenhum step: o blur começa logo aqui, sem
      // cabeçalho (é o nível inteiro quando nada antes dela tem steps).
      if (unit.under_construction && steps.length === 0) {
        const anchor = !currentRefAssigned && unit.id === currentUnitId;
        if (anchor) currentRefAssigned = true;
        elements.push(
          <UnderConstruction
            key={`under-construction-${unit.id}`}
            kind={stepsInLevel === 0 ? "level" : "unit"}
            id={anchor ? CURRENT_ANCHOR_ID : undefined}
          />,
        );
        if (isCurrentLevel) lastLevelUnderConstruction = true;
        break;
      }

      // A unidade actual não colapsa: é onde a âncora do step actual vive, e o
      // botão de voltar à lição não teria para onde fazer scroll.
      const isCurrentUnit = unit.id === currentUnitId;
      // Uma unidade em construção fica sem gaveta: o blur a seguir aos steps
      // que ela já tem é a explicação de o percurso acabar ali.
      const isDrawer = !unit.under_construction;
      const unitOpen = unitIsOpen(
        unit.id, currentUnitId, unit.under_construction, unitToggles,
      );
      const unitPanelId = `roadmap-unit-${unit.id.replace(/[^a-zA-Z0-9_-]/g, "-")}`;
      const unitTitle = `${t("unitHeaderLabel").replace("{number}", String(unit.order))} — ${
        unit.lock_status === "locked" ? t("lessonLocked") : unit.title
      }`;

      elements.push(
        isDrawer && !isCurrentUnit ? (
          <button
            key={`unit-header-${unit.id}`}
            type="button"
            onClick={() => toggleUnit(unit.id)}
            aria-expanded={unitOpen}
            aria-controls={unitPanelId}
            // O nome acessível de um botão junta o texto dos filhos cortando os
            // espaços das pontas de cada um: sem isto lia-se "Unit 1 — Hello!·
            // 7 lessons".
            aria-label={`${unitTitle} · ${
              steps.length === 1
                ? t("unitStepsCountOne")
                : t("unitStepsCount").replace("{n}", String(steps.length))
            }`}
            className="min-h-11 w-full mb-4 mt-4 flex items-center justify-center gap-2 rounded-2xl px-4 py-2 text-center transition-colors hover:bg-white/5"
          >
            <h2 className="text-xs font-black uppercase tracking-[0.2em] text-white/80">
              {unitTitle}
            </h2>
            <span className="text-xs font-medium normal-case tracking-normal text-white/80">
              ·{" "}
              {steps.length === 1
                ? t("unitStepsCountOne")
                : t("unitStepsCount").replace("{n}", String(steps.length))}
            </span>
            {unitOpen ? (
              <ChevronDown size={14} aria-hidden="true" className="text-white/80" />
            ) : (
              <ChevronRight size={14} aria-hidden="true" className="text-white/80" />
            )}
          </button>
        ) : (
          <div
            key={`unit-header-${unit.id}`}
            className="w-full py-2 px-4 mb-4 mt-4 text-center"
          >
            <h2 className="text-xs font-black uppercase tracking-[0.2em] text-white/80">
              {unitTitle}
            </h2>
          </div>
        ),
      );

      // Os cartões da unidade entram num array próprio, que o painel da gaveta
      // embrulha. Fechada, o painel leva `hidden` e com ele desaparecem os
      // conectores de dentro — o traço do percurso não fica cortado a meio.
      const unitCards: React.ReactNode[] = [];

      steps.forEach((step, stepIdx) => {
        const stepStatus = getStepStatus(
          unit,
          stepIdx,
          completedSteps,
          currentUnitId,
          currentStepId,
        );
        const isCurrent = stepStatus === "current" && !currentRefAssigned;
        if (isCurrent) currentRefAssigned = true;

        // w-full é necessário: o contentor de Lessons.tsx usa items-center, por
        // isso uma <div> sem largura encolhe ao conteúdo e o w-full do StepCard
        // deixa de ter efeito. Sem ele, os cartões ficam mais estreitos do que o
        // separador de nível e o cabeçalho da unidade.
        unitCards.push(
          <div className="w-full" key={`${unit.id}-${step}`} id={isCurrent ? CURRENT_ANCHOR_ID : undefined}>
            <StepCard
              step={step}
              globalStepNumber={globalStepCounter++}
              unitTitle={unit.title}
              status={stepStatus}
              onStart={() => void startStep(unit, step)}
              onReview={() => reviewStep(unit, step)}
              unitCode={unit.id}
              variant={activeVariant}
              viewedResourceKeys={viewedResources}
              onResourceOpened={(resourceKey) =>
                markResourceOpened(unit.id, resourceKey)
              }
            />
          </div>,
        );
        if (stepIdx < steps.length - 1) {
          unitCards.push(
            <Connector
              key={`conn-step-${unit.id}-${stepIdx}`}
              completed={stepStatus === "completed"}
            />,
          );
        }
      });

      if (unit.under_construction) {
        // O resto da unidade (e do nível) ainda não existe. Sem gaveta: os
        // cartões e o blur ficam à vista, que é o que explica o fim do percurso.
        const anchor = !currentRefAssigned && unit.id === currentUnitId;
        if (anchor) currentRefAssigned = true;
        elements.push(
          <React.Fragment key={`unit-cards-${unit.id}`}>{unitCards}</React.Fragment>,
          <React.Fragment key={`under-construction-${unit.id}`}>
            <Connector tall />
            <UnderConstruction kind="unit" id={anchor ? CURRENT_ANCHOR_ID : undefined} />
          </React.Fragment>,
        );
        if (isCurrentLevel) lastLevelUnderConstruction = true;
        break;
      }

      /** Fecha a unidade: os cartões dela dentro do painel que a gaveta abre. */
      const pushUnitPanel = () =>
        elements.push(
          <div
            key={`unit-panel-${unit.id}`}
            id={unitPanelId}
            hidden={!unitOpen}
            className="w-full"
          >
            {unitCards}
          </div>,
        );

      // Unidade só com a Introduction: não há Progress Check nenhum para
      // desenhar, e é a Introduction que a conclui. `continue`, e não
      // `return`: isto está dentro do ciclo das unidades, e um return saltava
      // o resto do nível.
      if (unit.intro_only) {
        pushUnitPanel();
        continue;
      }

      const progressStatus = getProgressCheckStatus(
        unit,
        completedSteps,
        currentUnitId,
        currentStepId,
      );
      const progressIsCurrent =
        progressStatus === "current" && !currentRefAssigned;
      if (progressIsCurrent) {
        currentRefAssigned = true;
      }

      unitCards.push(
        <React.Fragment key={`progress-${unit.id}`}>
          <Connector tall completed={progressStatus !== "locked"} />
          <div className="w-full" id={progressIsCurrent ? CURRENT_ANCHOR_ID : undefined}>
            <ProgressCheckCard
              label={t("unitProgressCheckLabel").replace("{number}", String(unit.order))}
              status={progressStatus}
              level={level.cefr}
              unitCode={unit.id}
              variant={activeVariant}
              onStart={() => void startStep(unit, "progress_check")}
            />
          </div>
          <Connector tall completed={progressStatus === "completed"} />
        </React.Fragment>,
      );
      pushUnitPanel();
    }

    // O exame de um nível anterior fica no percurso, no fim do nível a que
    // pertence: é lá que o aluno o fez, e sem ele o caminho de um nível já
    // certificado acabava na última unidade, sem dizer onde subiu de nível. O
    // do nível actual é desenhado depois do ciclo, porque é ele que leva a
    // âncora do step actual e o caso do nível em construção.
    if (!isCurrentLevel && level.has_exam) {
      elements.push(
        <React.Fragment key={`level-exam-${level.id}`}>
          <Connector tall completed={level.exam_passed} />
          <div className="w-full">
            <FinalExamCard
              level={level.cefr}
              variant={activeVariant}
              locked={!unitsCompleted}
              completed={level.exam_passed}
            />
          </div>
        </React.Fragment>,
      );
    }
  });

  if (lastLevelUnderConstruction && !examUnlocked) return <>{elements}</>;

  const lastLevel = roadmap.levels[roadmap.levels.length - 1];
  const allComplete =
    lastLevel?.units.every((u) => u.lock_status === "completed") ?? false;
  const examIsCurrent = allComplete && !currentRefAssigned;
  if (examIsCurrent) {
    currentRefAssigned = true;
  }

  if (!lastLevel?.has_exam) {

    // Nível construído sem exame nesta variante: o lugar do exame fica tapado.
    elements.push(
      <React.Fragment key="final-exam">
        <Connector tall completed={allComplete} />
        <UnderConstruction kind="exam" id={examIsCurrent ? CURRENT_ANCHOR_ID : undefined} />
      </React.Fragment>,
    );
    return <>{elements}</>;
  }

  elements.push(
    <React.Fragment key="final-exam">
      <Connector tall completed={allComplete} />
      <div className="w-full" id={examIsCurrent ? CURRENT_ANCHOR_ID : undefined}>
        <FinalExamCard
          level={roadmap.current_roadmap_level}
          variant={activeVariant}
          locked={!allComplete}
          completed={lastLevel?.exam_passed ?? false}
        />
      </div>
    </React.Fragment>,
  );

  return <>{elements}</>;
};

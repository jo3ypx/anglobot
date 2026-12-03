/**
 * src/pages/dashboard/Lessons.tsx
 *
 * Página de lições: roadmap de níveis, unidades e steps (RoadmapPath), com
 * expansão dos níveis, scroll até ao step actual e navegação para as lições,
 * o Progress Check e a revisão.
 */
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { ChatLocationState } from "../../types";
import { useNavigate } from "react-router-dom";
import { Loader2, Locate } from "lucide-react";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { useAuthFetch } from "../../hooks/auth/useAuthFetch";
import PageTransition from "../../components/transitions/PageTransition";
import PageHeader from "../../components/dashboard/PageHeader";
import { FlagIcon } from "../../components/common/FlagIcon";
import { ENGLISH_META_BY_VARIANT } from "../../lib/languageMeta";
import { useRoadmap, type RoadmapUnit, type RoadmapLevel } from "../../hooks/dashboard/roadmap/useRoadmap";
import {
  CURRENT_ANCHOR_ID,
  levelIsExpanded,
} from "../../components/dashboard/roadmap/roadmapUtils";
import { RoadmapPath } from "../../components/dashboard/roadmap/RoadmapPath";
import { markIntentionalAssessmentNav } from "../../hooks/chat/assessment/assessmentSessionStorage";
import { useChatBlockGate } from "../../hooks/chat/useChatBlockGate";
import { ChatBlockedModal } from "../../components/chat/ChatBlockedModal";
import { ActivityBusyModal } from "../../components/chat/ActivityBusyModal";
import { useActivityLock } from "../../hooks/system/useActivityLock";
import type { ActivityKind } from "../../lib/activityLock";

/** A página de lições: pede o roadmap e desenha os níveis, as unidades e os steps. */
const Lessons: React.FC = () => {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const authFetch = useAuthFetch();

  const {
    roadmap,
    loading,
    error,
    activeVariant,
    currentRoadmapLevel,
    fetchRoadmap,
  } = useRoadmap();

  // Recursos já vistos ("unitCode:resourceKey"). Estado local optimista, reposto
  // a partir de roadmap.viewed_step_resources sempre que o roadmap é carregado,
  // para o ponto de notificação desaparecer logo ao abrir um modal.
  const [viewedResources, setViewedResources] = useState<Set<string>>(
    new Set(),
  );

  // Navegação do roadmap:
  // 1. manualToggles: níveis expandidos ou recolhidos à mão, guardados à parte
  // dos dados do roadmap (um novo carregamento não os repõe);
  // 2. pendingScrollRef e scrollToCurrent: o botão flutuante expande o nível do
  // step actual e faz scroll até ele depois do render seguinte.
  //
  // A página abre no topo, com o percurso todo à vista. Ir ao step actual é o
  // que o botão flutuante faz, quando o aluno o pede.
  const [manualToggles, setManualToggles] = useState<Record<string, boolean>>(
    {},
  );
  const pendingScrollRef = useRef(false);

  // Nível expandido ou recolhido: **o actual está sempre aberto e os outros
  // nascem fechados**. Um nível tocado à mão segue o manualToggles.
  //
  // A regra de antes abria também o nível anterior e todos os que tivessem uma
  // unidade por acabar. Quem avança deixa unidades por fechar atrás de si — uma
  // conta com seis níveis abria quase todos ao mesmo tempo, e o percurso ficava
  // uma lista de dezenas de cartões onde não se encontra o sítio onde se vai.
  // É a mesma regra das listas do Perfil: aberto só onde estás.
  const isLevelExpanded = useCallback(
    (level: RoadmapLevel, levelIndex: number, totalLevels: number): boolean =>
      levelIsExpanded(level.id, levelIndex, totalLevels, manualToggles),
    [manualToggles],
  );

  // Expande ou recolhe um nível. O nível actual nunca recolhe, seja quem for que
  // chame.
  const toggleLevel = (
    levelId: string,
    currentlyExpanded: boolean,
    isCurrentLevel: boolean,
  ) => {
    if (isCurrentLevel) return;
    setManualToggles((prev) => ({ ...prev, [levelId]: !currentlyExpanded }));
  };

  // Nível actual: o que contém current_unit_id, ou o último quando o roadmap
  // está concluído (current_unit_id null). Calculado com useMemo, fora do render
  // do percurso.
  const currentLevelId = useMemo((): string | null => {
    if (!roadmap?.levels.length) return null;
    const match = roadmap.levels.find((level) =>
      level.units.some((u) => u.id === roadmap.current_unit_id),
    );
    if (match) return match.id;
    return roadmap.levels[roadmap.levels.length - 1]?.id ?? null;
  }, [roadmap]);

  const scrollToCurrent = (levelIdToExpand: string | null) => {
    if (levelIdToExpand) {
      setManualToggles((prev) =>
        prev[levelIdToExpand] === true ? prev : { ...prev, [levelIdToExpand]: true },
      );
    }
    pendingScrollRef.current = true;
  };

  // Corre depois de cada render, mas só actua com pendingScrollRef marcado
  // (clique no botão flutuante): o nível expandido só existe no DOM depois do
  // render.
  useEffect(() => {
    if (pendingScrollRef.current) {
      pendingScrollRef.current = false;
      requestAnimationFrame(() => {
        const anchor = document.getElementById(CURRENT_ANCHOR_ID);
        anchor?.scrollIntoView({
          behavior: "smooth",
          block: "center",
        });
        // O foco vai com o scroll: para o botão do step actual, ou para o
        // próprio cartão (sem o puxar outra vez para a vista).
        const target =
          anchor?.querySelector<HTMLElement>("button:not([disabled])") ?? anchor ?? null;
        if (target && target === anchor && !anchor.hasAttribute("tabindex")) anchor.setAttribute("tabindex", "-1");
        target?.focus({ preventScroll: true });
      });
    }
  });

  useEffect(() => {
    // Função aninhada para o setState não ficar no corpo síncrono do efeito
    // (regra react-hooks/set-state-in-effect).
    const run = () => {
      setViewedResources(new Set(roadmap?.viewed_step_resources ?? []));
    };
    run();
  }, [roadmap?.viewed_step_resources]);

  // useCallback: é passado aos StepCard no render e só lê authFetch
  // no clique.
  const markResourceOpened = useCallback(
    (unitCode: string, resourceKey: string) => {
      const key = `${unitCode}:${resourceKey}`;
      setViewedResources((prev) => {
        if (prev.has(key)) return prev;
        return new Set(prev).add(key);
      });
      authFetch("/api/progress/resource-seen/", {
        method: "POST",
        json: { variant: activeVariant, unit_code: unitCode, resource_key: resourceKey },
      }).catch(() => {
        // Uma falha não repõe o ponto de notificação: na próxima visita volta a
        // aparecer, se o backend não gravou.
      });
    },
    [activeVariant, authFetch],
  );

  /* ─── NAVEGAÇÃO ────────────────────────────────────────────────────────── */

  // A porta das conversas: um step não abre com a conta bloqueada.
  const chatGate = useChatBlockGate();
  // A porta das actividades: a conta não corre duas ao mesmo tempo. A rota já
  // barra pelo ActivityGate; aqui o aluno é barrado no cartão, sem chegar a
  // sair da página (hooks/system/useActivityLock.ts).
  const activityGate = useActivityLock(null);

  // A actividade que o aluno tentou abrir, para o aviso do bloqueio poder dizer
  // o que se perde: num Progress Check a tentativa aberta conta para os dois
  // dias de espera, e isso não se vê num aviso que só fala de uma hora.
  const [blockedActivity, setBlockedActivity] = useState<ActivityKind | null>(null);

  const startStep = async (unit: RoadmapUnit, step: string) => {
    // Um step é uma conversa: com a conta bloqueada recebe o aviso e não abre
    // (hooks/chat/useChatBlockGate.ts). A revisão de um step feito não passa
    // por aqui — é só de leitura, e não há nada para escrever.
    setBlockedActivity(step === "progress_check" ? "progress_check" : "lesson");
    if (!(await chatGate.checkBeforeEntering())) return;
    if (!(await activityGate.checkBeforeEntering(
      step === "progress_check" ? "progress_check" : "lesson",
    ))) return;
    if (step === "progress_check") {
      // Assinala a navegação como intencional, para o efeito de
      // redirecção de useChatSession.ts não a tratar como um refresh
      // (ver hooks/chat/assessment/assessmentSessionStorage.ts).
      markIntentionalAssessmentNav();
      // Progress check — rota dedicada
      navigate(`/progress-check/${unit.id}`, {
        state: {
          lessonName: `${unit.title} — Progress Check`,
          unitId: unit.id,
          variant: activeVariant,
          unitOrder: unit.order,
        } satisfies ChatLocationState,
      });
    } else {
      // Lição normal
      navigate(`/lesson/${unit.id}/${step}`, {
        state: {
          lessonName: unit.title,
          unitId: unit.id,
          stepId: step,
          variant: activeVariant,
        } satisfies ChatLocationState,
      });
    }
  };

  // Abre a lição em modo só de leitura (reviewMode: true): useChatSession mostra
  // a conversa gravada em vez de começar uma nova. Não existe revisão do
  // Progress Check.
  const reviewStep = (unit: RoadmapUnit, step: string) => {
    navigate(`/lesson/${unit.id}/${step}`, {
      state: {
        lessonName: unit.title,
        unitId: unit.id,
        stepId: step,
        variant: activeVariant,
        reviewMode: true,
      } satisfies ChatLocationState,
    });
  };

  /* ─── DESENHO DO CAMINHO — ver RoadmapPath.tsx ───────────────────────────── */

  const variantLabel =
    activeVariant === "UK" ? t("britishEnglish") : t("americanEnglish");

  return (
    <PageTransition>
      <ChatBlockedModal
        isOpen={chatGate.blocked}
        blockedUntil={chatGate.blockedUntil}
        activity={blockedActivity}
        onClose={chatGate.dismiss}
      />
      <ActivityBusyModal busyWith={activityGate.busyWith} onClose={activityGate.dismiss} />
      <div className="w-full mt-4 lg:mt-10 pb-32">
        <div className="w-full px-6 md:px-12 max-w-7xl mx-auto mb-12">
          <PageHeader
            title={t("lessons")}
            description={
              <div className="flex items-center gap-3">
                <FlagIcon
                  countryCode={ENGLISH_META_BY_VARIANT[activeVariant === "US" ? "US" : "UK"].countryCode}
                  size={32}
                  label={variantLabel}
                  className="rounded shadow-md"
                />
                <span>{t("lessonsDesc")}</span>
              </div>
            }
          />
        </div>

        {/* Os cartões do roadmap e o separador de nível usam w-full dentro
            deste contentor, por isso têm todos a mesma largura. */}
        <div className="flex flex-col items-center w-full max-w-5xl mx-auto px-4">
          <div className="w-full py-4 px-6 bg-[#2A2D3E]/40 border border-white/10 rounded-2xl text-center backdrop-blur-sm mb-8 shadow-lg">
            <span className="text-gray-300 font-bold tracking-tight">
              {t("learningPathTitle")
                .replace("{level}", currentRoadmapLevel)
                .replace("{variant}", variantLabel)}
            </span>
          </div>

          {loading && (
            <div className="flex flex-col items-center gap-4 py-24 text-white/80">
              <Loader2 size={40} className="animate-spin text-indigo-300" />
              <span className="text-sm font-medium">
                {t("loadingYourPath")}
              </span>
            </div>
          )}

          {error && !loading && (
            <div className="w-full p-6 bg-red-500/10 border border-red-500/20 rounded-2xl text-center">
              <p className="text-red-300 text-sm font-medium mb-3">{error}</p>
              <button
                onClick={() => fetchRoadmap(activeVariant)}
                className="min-h-11 min-w-11 px-6 py-2 bg-red-500/20 border border-red-400/30 text-red-300 rounded-xl text-xs font-bold uppercase tracking-widest hover:bg-red-500/30 transition-all"
              >
                {t("retry")}
              </button>
            </div>
          )}

          {roadmap && !loading && (
            <RoadmapPath
              roadmap={roadmap}
              activeVariant={activeVariant}
              viewedResources={viewedResources}
              isLevelExpanded={isLevelExpanded}
              toggleLevel={toggleLevel}
              startStep={startStep}
              reviewStep={reviewStep}
              markResourceOpened={markResourceOpened}
            />
          )}
        </div>

        {/* Botão flutuante para voltar ao step actual (scrollToCurrent),
            visível depois de o roadmap carregar. */}
        {roadmap && !loading && (
          <button
            type="button"
            onClick={() => scrollToCurrent(currentLevelId)}
            aria-label={t("backToCurrentLesson")}
            className="fixed bottom-24 md:bottom-8 right-4 md:right-8 z-40 flex items-center gap-2 px-4 py-3 rounded-full bg-indigo-700 hover:bg-indigo-400 text-white shadow-lg shadow-indigo-500/30 transition-all active:scale-95"
          >
            <Locate size={18} aria-hidden="true" />
            <span className="hidden md:inline text-xs font-bold uppercase tracking-wider">
              {t("backToCurrentLesson")}
            </span>
          </button>
        )}
      </div>
    </PageTransition>
  );
};

export default Lessons;

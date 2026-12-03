/**
 * src/hooks/chat/exam/useExamIntro.ts
 *
 * Mensagens do bot antes de cada módulo do exame de nível:
 * - antes do primeiro módulo: boas-vindas, regras gerais, regras do
 *   módulo e pergunta de confirmação;
 * - antes dos módulos seguintes: regras do módulo e pergunta de
 *   confirmação.
 *
 * Os textos com conteúdo variável são gerados pelo modelo a partir dos
 * prompts de `examMessages.ts`.
 */
import { useCallback } from "react";
import type { MessageType, LessonContext } from "../../../types";
import type { CallLLMParams } from "../useChatMessages";
import { getModuleDuration } from "../../../lib/examDurations";
import { clearExamSessionStarted } from "../assessment/assessmentSessionStorage";
import { delay, getModuleLabel } from "../assessment/assessmentUtils";
import type { AuthFetch } from "../../auth/useAuthFetch";
import type { ExamExercise, ExamFlowStep } from "./examTypes";
import { translate } from "../../../i18n/translate";
import {
  GENERAL_RULES,
  buildExamLessonContext,
  buildModuleRulesPrompt,
  getNextModule,
} from "./examMessages";

/** Parâmetros de `useExamIntro`. */
export interface ExamIntroParams {
  /** Nível CEFR do exame. */
  level: string;
  /** Variante do inglês ("UK" ou "US"). */
  variant: string;
  /** Modo do chat enviado ao modelo. */
  chatMode: string;
  /** Identificador da unidade enviado ao modelo. */
  unitId: string | null;
  /** Primeiro nome do candidato, usado nas boas-vindas. */
  firstName: string;
  /** Escreve a conversa, onde entram as mensagens da introdução. */
  setMessages: React.Dispatch<React.SetStateAction<MessageType[]>>;
  /** Liga e desliga o indicador de escrita entre as mensagens. */
  setIsLoading: (loading: boolean) => void;
  /** Pede ao /api/chat/ as mensagens de abertura. */
  callLLM: (params: CallLLMParams) => Promise<string>;
  /** Regista o módulo que a introdução acabou de apresentar. */
  setCurrentModule: (module: string) => void;
  /** Faz avançar o momento do exame à medida que a introdução corre. */
  setExamStep: (step: ExamFlowStep) => void;
  /** Guarda o contexto do módulo, que o cabeçalho e o modelo usam. */
  setExamLessonContext: (ctx: LessonContext | null) => void;
  /** Define a duração do temporizador (`useModuleTimer.resetTimer`). */
  resetTimer: (totalSeconds: number, remainingSeconds?: number) => void;
  /** Função `authFetch` para os pedidos autenticados. */
  authFetch: AuthFetch;
}

/** Funções devolvidas por `useExamIntro`. */
export interface ExamIntro {
  /**
   * Mostra as quatro mensagens antes do primeiro módulo e termina no step
   * "confirm". Lê a duração e o número de exercícios de
   * GET /api/exam/module-info/, que não cria sessão nem conta para o
   * período de espera. Em caso de erro, o step passa a "error".
   *
   * @param mod Primeiro módulo.
   */
  showModuleIntro: (mod: string) => Promise<void>;
  /**
   * Mostra as regras de um módulo seguinte e a pergunta de confirmação, e
   * termina no step "confirm". Não trata erros: quem chama é responsável
   * por os apanhar.
   *
   * @param mod Módulo que vai começar.
   * @param exercises Exercícios do módulo, devolvidos por /api/exam/start/.
   * @param ctx Contexto de lição do módulo.
   */
  showModuleTransition: (
    mod: string,
    exercises: ExamExercise[],
    ctx: LessonContext,
  ) => Promise<void>;
}

/** Cria as funções que mostram as mensagens antes de cada módulo. */
export function useExamIntro({
  level,
  variant,
  chatMode,
  unitId,
  firstName,
  setMessages,
  setIsLoading,
  callLLM,
  setCurrentModule,
  setExamStep,
  setExamLessonContext,
  resetTimer,
  authFetch,
}: ExamIntroParams): ExamIntro {
  const showModuleIntro = useCallback(
    async (mod: string) => {
      // Ainda não existe sessão neste ecrã: apaga a marca de sessão
      // iniciada que tenha ficado de uma tentativa anterior deste nível.
      clearExamSessionStarted(level);

      setCurrentModule(mod);
      setExamStep("loading");
      setIsLoading(true);

      try {
        const res = await authFetch(
          `/api/exam/module-info/?level=${level}&module=${mod}&variant=${variant}`,
        );
        const data = await res.json();
        if (!res.ok) {
          throw new Error(data.message ?? "Failed to load module info");
        }

        const durationMinutes: number =
          data.duration_minutes ?? getModuleDuration(mod, level);
        const numParts: number = data.num_parts ?? 0;
        const isLastModule = getNextModule(mod) === null;

        // Ainda não há sessão nem exercícios; o contexto só identifica o
        // módulo.
        const ctx: LessonContext = buildExamLessonContext(level, variant, mod, {
          module: mod,
          level,
          variant,
        });
        setExamLessonContext(ctx);

        const newTotal = durationMinutes * 60;
        resetTimer(newTotal);
        setIsLoading(false);

        // Mensagem 1: boas-vindas.
        setIsLoading(true);
        const welcome = await callLLM({
          message:
            `Write a short welcome message (plain prose, 2–4 sentences, NO markdown headers, NO bullet points) for a candidate about to take their ${level} Level Exam. ` +
            (firstName
              ? `Address them by their first name, "${firstName}". `
              : "") +
            `Wrap the exam name in bold markdown exactly like this: "**${level} Level Exam**" (do not reword it). ` +
            "Mention that this is a comprehensive proficiency assessment across four modules: **Listening**, **Reading & Use of English**, **Writing**, and **Speaking** — wrap each of these four module names in bold markdown exactly as written here, do not reword or reorder them. " +
            "Mention that their final level will be certified based on their performance across all four modules. " +
            "Formal but warm register. No preamble, no self-introduction, start directly with the welcome.",
          history: [],
          chatMode,
          activeStepId: "level_exam",
          lessonContext: ctx,
          unitId,
          variant,
        });
        setMessages([{ id: Date.now(), text: welcome, sender: "ai" }]);
        setExamStep("welcome");
        setIsLoading(false);
        await delay();

        // Mensagem 2: regras gerais.
        setIsLoading(true);
        const generalRules = await callLLM({
          message:
            'Start with exactly this opening line: "Let\'s remember the general guidelines:" ' +
            "Then present these EXACT rules as a markdown bullet list (one per line, starting with '- '), reproducing each one verbatim — do not reword, merge, split, add, or remove any of them: " +
            GENERAL_RULES.map((r) => `"${r}"`).join("; ") +
            ". No preamble, no self-introduction, start directly with the opening line.",
          history: [],
          chatMode,
          activeStepId: "level_exam",
          lessonContext: ctx,
          unitId,
          variant,
        });
        setMessages((prev) => [
          ...prev,
          { id: Date.now(), text: generalRules, sender: "ai" },
        ]);
        setIsLoading(false);
        await delay();

        // Mensagem 3: regras do primeiro módulo.
        setIsLoading(true);
        const moduleRules = await callLLM({
          message: buildModuleRulesPrompt(
            `Start with exactly this opening line: "The first module is **${getModuleLabel(mod)}**. Here are the instructions:"`,
            level,
            mod,
            durationMinutes,
            numParts,
            isLastModule,
          ),
          history: [],
          chatMode,
          activeStepId: "level_exam",
          lessonContext: ctx,
          unitId,
          variant,
        });
        setMessages((prev) => [
          ...prev,
          { id: Date.now(), text: moduleRules, sender: "ai" },
        ]);
        setExamStep("instructions");
        setIsLoading(false);
        await delay();

        // Mensagem 4: pergunta de confirmação. O "I'm ready" que se segue
        // pede fullscreen e cria a sessão.
        setIsLoading(true);
        await delay();
        setMessages((prev) => [
          ...prev,
          {
            id: Date.now(),
            text: "**Are you ready to begin your exam?**",
            sender: "ai",
          },
        ]);
        setIsLoading(false);
        setExamStep("confirm");
      } catch (err) {
        console.error("useExamFlow — showModuleIntro failed:", err);
        setExamStep("error");
        setMessages([
          {
            id: Date.now(),
            text: translate("examLoadFailed"),
            sender: "ai",
          },
        ]);
        setIsLoading(false);
      }
    },
    [level, variant, callLLM, chatMode, unitId, firstName, setMessages, setIsLoading, setCurrentModule, setExamStep, setExamLessonContext, resetTimer, authFetch],
  );

  const showModuleTransition = useCallback(
    async (mod: string, exercises: ExamExercise[], ctx: LessonContext) => {
      // Duração pela tabela local e número de exercícios contado nos
      // exercícios já recebidos.
      const realDurationMinutes = getModuleDuration(mod, level);
      const realNumParts = new Set(exercises.map((e) => e.exercise_number))
        .size;
      const isLastModule = getNextModule(mod) === null;

      setIsLoading(true);
      const transitionOpening = isLastModule
        ? `Start with exactly this opening line: "The last module is **${getModuleLabel(mod)}**."`
        : `Start with exactly this opening line: "The next module is **${getModuleLabel(mod)}**."`;
      const moduleRules = await callLLM({
        message: buildModuleRulesPrompt(
          transitionOpening,
          level,
          mod,
          realDurationMinutes,
          realNumParts,
          isLastModule,
        ),
        history: [],
        chatMode,
        activeStepId: "level_exam",
        lessonContext: ctx,
        unitId,
        variant,
      });
      setMessages([{ id: Date.now(), text: moduleRules, sender: "ai" }]);
      setExamStep("instructions");
      setIsLoading(false);
      await delay();

      // Pergunta de confirmação. O guard continua activo desde o primeiro
      // módulo, por isso o "I'm ready" seguinte não volta a pedir fullscreen.
      setIsLoading(true);
      await delay();
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now(),
          text: "**Are you ready to begin?**",
          sender: "ai",
        },
      ]);
      setIsLoading(false);
      setExamStep("confirm");
    },
    [level, variant, callLLM, chatMode, unitId, setMessages, setIsLoading, setExamStep],
  );

  return { showModuleIntro, showModuleTransition };
}

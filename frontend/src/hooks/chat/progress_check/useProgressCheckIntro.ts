/**
 * src/hooks/chat/progress_check/useProgressCheckIntro.ts
 *
 * Mensagens do bot antes de cada módulo do Progress Check:
 * - antes do primeiro módulo: boas-vindas, regras gerais, regras do
 *   módulo e pergunta de confirmação;
 * - antes dos módulos seguintes: regras do módulo e pergunta de
 *   confirmação.
 *
 * Os textos com conteúdo variável são gerados pelo modelo a partir dos
 * prompts de `progressCheckMessages.ts`.
 */
import { useCallback } from "react";
import type { ProgressCheckExercise } from "../../../components/chat/assessment/progress_check/ProgressCheckExercise";
import { getProgressCheckModuleDuration } from "../../../lib/progressCheckDurations";
import type { MessageType } from "../../../types";
import type { CallLLMParams } from "../useChatMessages";
import { clearProgressCheckSessionStarted } from "../assessment/assessmentSessionStorage";
import { delay, getModuleLabel } from "../assessment/assessmentUtils";
import type { AuthFetch } from "../../auth/useAuthFetch";
import type { ProgressCheckFlowStep } from "./progressCheckTypes";
import {
  GENERAL_RULES_PC,
  buildModuleRulesPromptPC,
  buildProgressCheckMessageContext,
  getNextModulePC,
} from "./progressCheckMessages";
import { translate } from "../../../i18n/translate";

/** Parâmetros de `useProgressCheckIntro`. */
export interface ProgressCheckIntroParams {
  /** Código da unidade (CurriculumUnit.code). */
  unitCode: string;
  /** Variante do inglês ("UK" ou "US"). */
  variant: string;
  /** Nível CEFR, usado nas durações e no contexto enviado ao modelo. */
  level: string;
  /** Título da unidade mostrado no cabeçalho do chat. */
  unitLabel?: string;
  /** Número da unidade dentro do nível. */
  unitOrder?: number | null;
  /** Primeiro nome do aluno, usado nas boas-vindas. */
  firstName: string;
  /** Ordem dos módulos. */
  moduleOrder: string[];
  /** Modo do chat enviado ao modelo. */
  chatMode: string;
  /** Identificador da unidade enviado ao modelo. */
  unitId: string | null;
  /** Escreve a conversa, onde entram as mensagens da introdução. */
  setMessages: React.Dispatch<React.SetStateAction<MessageType[]>>;
  /** Liga e desliga o indicador de escrita entre as mensagens. */
  setIsLoading: (loading: boolean) => void;
  /** Pede ao /api/chat/ as mensagens de abertura. */
  callLLM: (params: CallLLMParams) => Promise<string>;
  /** Faz avançar o momento do Progress Check à medida que a introdução corre. */
  setStep: (step: ProgressCheckFlowStep) => void;
  /** Escreve a mensagem de erro mostrada na página; null tira-a. */
  setErrorMessage: (message: string | null) => void;
  /** Função `authFetch` para os pedidos autenticados. */
  authFetch: AuthFetch;
}

/** Funções devolvidas por `useProgressCheckIntro`. */
export interface ProgressCheckIntro {
  /**
   * Mostra as quatro mensagens antes do primeiro módulo e termina no step
   * "confirm". Lê a duração e o número de exercícios de
   * GET /api/progress-check/module-info/, que não cria sessão nem conta
   * para o período de espera. Erros de pedido terminam no step "error".
   *
   * @param module Primeiro módulo.
   */
  showModuleIntro: (module: string) => Promise<void>;
  /**
   * Mostra as regras de um módulo seguinte e a pergunta de confirmação, e
   * termina no step "confirm". Não trata erros: quem chama é responsável
   * por os apanhar.
   *
   * @param module Módulo que vai começar.
   * @param lessonExercises Exercícios do módulo, devolvidos pelo
   *   /api/progress-check/start/.
   */
  showModuleTransition: (
    module: string,
    lessonExercises: ProgressCheckExercise[],
  ) => Promise<void>;
}

/** Cria as funções que mostram as mensagens antes de cada módulo. */
export function useProgressCheckIntro({
  unitCode,
  variant,
  level,
  unitLabel,
  unitOrder,
  firstName,
  moduleOrder,
  chatMode,
  unitId,
  setMessages,
  setIsLoading,
  callLLM,
  setStep,
  setErrorMessage,
  authFetch,
}: ProgressCheckIntroParams): ProgressCheckIntro {
  const showModuleIntro = useCallback(
    async (module: string) => {
      // Ainda não existe sessão neste ecrã: apaga a marca de sessão
      // iniciada que tenha ficado de uma tentativa anterior desta unidade.
      clearProgressCheckSessionStarted(unitCode);
      setStep("loading");
      setErrorMessage(null);
      try {
        const res = await authFetch(
          `/api/progress-check/module-info/?unit_code=${encodeURIComponent(unitCode)}&module=${module}&variant=${variant}`,
        );
        const data = await res.json();
        if (!res.ok) {
          setStep("error");
          setErrorMessage(translate("progressCheckLoadInfoFailed"));
          return;
        }

        const durationMinutes: number =
          data.duration_minutes ?? getProgressCheckModuleDuration(module, level);
        const numExercises: number = data.num_exercises ?? 0;
        const isLastModule = getNextModulePC(module, moduleOrder) === null;
        setIsLoading(false);

        const { unitPhrase, lessonContext: ctx } = buildProgressCheckMessageContext(
          unitLabel,
          unitOrder,
          module,
          level,
          variant,
        );

        // Mensagem 1: boas-vindas.
        setIsLoading(true);
        const welcome = await callLLM({
          message:
            `Write a short welcome message (plain prose, 2–4 sentences, NO markdown headers, NO bullet points) for a student about to take their ${
              unitPhrase ? `${unitPhrase} ` : ""
            }Progress Check. ` +
            (firstName ? `Address them by their first name, "${firstName}". ` : "") +
            `Wrap the unit name in bold markdown exactly like this, verbatim — do not reword, reorder, or duplicate any part of it: "**${
              unitPhrase ? `${unitPhrase} ` : ""
            }Progress Check**". ` +
            "Mention that this is a short, formative check of what they've learned in this unit, across four modules: **Listening**, **Reading & Use of English**, **Writing**, and **Speaking** — wrap each of these four module names in bold markdown exactly as written here, do not reword or reorder them. " +
            "Warm, encouraging register — like a supportive tutor, never formal or exam-like. No preamble, no self-introduction, start directly with the welcome.",
          history: [],
          chatMode,
          activeStepId: "progress_check_instructions",
          lessonContext: ctx,
          unitId,
          variant,
        });
        setMessages([{ id: Date.now(), text: welcome, sender: "ai" }]);
        setIsLoading(false);
        await delay();

        // Mensagem 2: regras gerais.
        setIsLoading(true);
        const generalRules = await callLLM({
          message:
            'Start with exactly this opening line: "Let\'s remember the general guidelines:" ' +
            "Then present these EXACT rules as a markdown bullet list (one per line, starting with '- '), reproducing each one verbatim — do not reword, merge, split, add, or remove any of them: " +
            GENERAL_RULES_PC.map((r) => `"${r}"`).join("; ") +
            ". No preamble, no self-introduction, start directly with the opening line.",
          history: [],
          chatMode,
          activeStepId: "progress_check_instructions",
          lessonContext: ctx,
          unitId,
          variant,
        });
        setMessages((prev) => [...prev, { id: Date.now(), text: generalRules, sender: "ai" }]);
        setIsLoading(false);
        await delay();

        // Mensagem 3: regras do primeiro módulo.
        setIsLoading(true);
        const moduleRules = await callLLM({
          message: buildModuleRulesPromptPC(
            `Start with exactly this opening line: "The first module is **${getModuleLabel(module)}**. Here are the instructions:"`,
            module,
            durationMinutes,
            numExercises,
            isLastModule,
          ),
          history: [],
          chatMode,
          activeStepId: "progress_check_instructions",
          lessonContext: ctx,
          unitId,
          variant,
        });
        setMessages((prev) => [...prev, { id: Date.now(), text: moduleRules, sender: "ai" }]);
        setIsLoading(false);
        await delay();

        // Mensagem 4: pergunta de confirmação.
        setIsLoading(true);
        await delay();
        setMessages((prev) => [
          ...prev,
          { id: Date.now(), text: "**Are you ready to begin?**", sender: "ai" },
        ]);
        setIsLoading(false);
        setStep("confirm");
      } catch {
        setStep("error");
        setErrorMessage(translate("progressCheckLoadNetworkError"));
      }
    },
    [unitCode, variant, level, unitLabel, unitOrder, setMessages, setIsLoading, callLLM, chatMode, unitId, firstName, moduleOrder, setStep, setErrorMessage, authFetch],
  );

  const showModuleTransition = useCallback(
    async (module: string, lessonExercises: ProgressCheckExercise[]) => {
      // Duração pela tabela local e número de exercícios contado nos
      // exercícios já recebidos.
      const realDurationMinutes = getProgressCheckModuleDuration(module, level);
      const realNumExercises = new Set(
        lessonExercises.map((e) => e.exercise_number),
      ).size;
      const isLastModule = getNextModulePC(module, moduleOrder) === null;

      const { lessonContext: ctx } = buildProgressCheckMessageContext(
        unitLabel,
        unitOrder,
        module,
        level,
        variant,
      );

      setIsLoading(true);
      const transitionOpening = isLastModule
        ? `Start with exactly this opening line: "The last module is **${getModuleLabel(module)}**."`
        : `Start with exactly this opening line: "The next module is **${getModuleLabel(module)}**."`;
      const moduleRules = await callLLM({
        message: buildModuleRulesPromptPC(
          transitionOpening,
          module,
          realDurationMinutes,
          realNumExercises,
          isLastModule,
        ),
        history: [],
        chatMode,
        activeStepId: "progress_check_instructions",
        lessonContext: ctx,
        unitId,
        variant,
      });
      setMessages([{ id: Date.now(), text: moduleRules, sender: "ai" }]);
      setIsLoading(false);
      await delay();

      // Pergunta de confirmação. O guard continua activo desde o primeiro
      // módulo, por isso o "I'm ready" seguinte não volta a pedir fullscreen.
      setIsLoading(true);
      await delay();
      setMessages((prev) => [
        ...prev,
        { id: Date.now(), text: "**Are you ready to begin?**", sender: "ai" },
      ]);
      setIsLoading(false);
      setStep("confirm");
    },
    [variant, level, unitLabel, unitOrder, setMessages, setIsLoading, callLLM, chatMode, unitId, moduleOrder, setStep],
  );

  return { showModuleIntro, showModuleTransition };
}

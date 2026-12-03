/**
 * src/components/chat/assessment/shared/ui/SpokenQuestionSequence.tsx
 *
 * Sequência de perguntas faladas do Speaking, uma de cada vez, com o que já
 * foi dito acima em forma de conversa. Usada pelo exame (Interview, Long Turn,
 * Picture Discussion e Picture Discussion Description) e pelo Progress Check.
 *
 * Três regras que decidem a forma deste componente:
 *
 * **A transcrição não avança sozinha.** Chegada a transcrição, o candidato
 * lê-a e carrega para seguir. Gravar outra vez substitui a resposta, que é o
 * que o botão do microfone já faz; sem este passo a pergunta mudava antes de
 * ele ler o que ficou escrito.
 *
 * **A última pergunta fecha a parte.** O interlocutor diz a frase de fecho e
 * `onComplete` corre. Sem isso o candidato responde à última e fica no ecrã
 * sem nada que lhe diga que acabou.
 *
 * **O relógio da parte é um guia.** Chegado a zero, avisa e não bloqueia: o
 * limite duro é o do módulo, que o servidor conta a partir de
 * `ExamSession.module_started_at` (services/exam/exam.py). Um relógio de parte
 * a bloquear tirava a prova a quem ainda tinha tempo de módulo por gastar.
 *
 * A frase entre perguntas vem de `transitionEndpoint` e não leva a resposta do
 * candidato: num exame o interlocutor não comenta o que ouviu
 * (services/ai/engines/speaking_generation.py: generate_transition_phrase). Sem
 * `transitionEndpoint`, não há frase nenhuma e a pergunta seguinte entra
 * directamente.
 */

import { useState, useCallback, useEffect, useRef } from "react";
import { Mic } from "lucide-react";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";
import { useAuthFetch } from "../../../../../hooks/auth/useAuthFetch";
import { renderBold } from "../../utils/markdown";
import { SpeechToTextField } from "./SpeechToTextField";
import { ExerciseTimer } from "./ExerciseTimer";
import { StickyExerciseBar } from "./StickyExerciseBar";
import { ExerciseTimeUpNotice } from "./ExerciseTimeUpNotice";

/** Frase usada quando o pedido da transição falha ou não há endpoint. */
const TRANSITION_FALLBACK = "Thank you. Now,";

/** Tempo que a frase de transição fica no ecrã antes da pergunta seguinte. */
const TRANSITION_MS = 1400;

/**
 * Desenha a conversa até agora, a pergunta actual e o microfone, e devolve o
 * controlo ao exercício quando a última pergunta fecha.
 */
export const SpokenQuestionSequence: React.FC<{
  /** As perguntas da parte, pela ordem em que são feitas. */
  questions: string[];
  /** Chave da resposta a cada pergunta, pelo índice (0 é a primeira). */
  questionKey: (index: number) => string;
  /** Respostas do módulo, para ler a transcrição de cada pergunta. */
  answers: Record<string, string>;
  /** Guarda a transcrição de uma pergunta. */
  onSelect: (key: string, value: string) => void;
  /** Sessão em curso, enviada com o áudio. */
  sessionId: number | null;
  /** Duração do guia desta parte, em segundos. */
  durationSeconds: number;
  /** Muda para reiniciar o guia (troca de parte dentro do exercício). */
  resetKey: string | number;
  /** Endpoint de transcrição; o Progress Check passa o seu. */
  transcribeEndpoint?: string;
  /** Endpoint da frase entre perguntas; sem ele não há frase. */
  transitionEndpoint?: string;
  /** Corre quando o candidato fecha a última pergunta. */
  onComplete?: () => void;
}> = ({
  questions,
  questionKey,
  answers,
  onSelect,
  sessionId,
  durationSeconds,
  resetKey,
  transcribeEndpoint,
  transitionEndpoint,
  onComplete,
}) => {
  const { t } = useTranslation();
  const authFetch = useAuthFetch();

  const [currentIndex, setCurrentIndex] = useState(0);
  /** A transcrição desta pergunta já chegou e espera confirmação. */
  const [answerReady, setAnswerReady] = useState(false);
  const [transitionPhrase, setTransitionPhrase] = useState<string | null>(null);
  const [isAdvancing, setIsAdvancing] = useState(false);
  /** O guia chegou a zero; avisa e não bloqueia o microfone. */
  const [guideExpired, setGuideExpired] = useState(false);
  /** A parte fechou: fica a frase de fecho e mais nada. */
  const [isFinished, setIsFinished] = useState(false);
  const mountedRef = useRef(true);

  // Sair do exercício enquanto a frase de transição está a ser pedida: o
  // temporizador que a segue não mexe em estado de um componente desmontado.
  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const isLastQuestion = currentIndex >= questions.length - 1;
  const key = questionKey(currentIndex);

  /** A frase do interlocutor, do servidor ou a de reserva. */
  const transitionText = useCallback(async () => {
    if (!transitionEndpoint) return TRANSITION_FALLBACK;
    try {
      const res = await authFetch(transitionEndpoint, { method: "POST" });
      const data = await res.json();
      return String(data.phrase ?? TRANSITION_FALLBACK);
    } catch {
      return TRANSITION_FALLBACK;
    }
  }, [authFetch, transitionEndpoint]);

  const handleContinue = useCallback(async () => {
    if (isAdvancing) return;
    setIsAdvancing(true);

    if (isLastQuestion) {
      // Fecho da parte: a frase fica no ecrã e o exercício segue para onde o
      // pai o mandar (a parte seguinte, ou a barra de navegação do módulo).
      setTransitionPhrase(t("spokenPartClosing"));
      setIsFinished(true);
      setIsAdvancing(false);
      onComplete?.();
      return;
    }

    const phrase = transitionEndpoint ? await transitionText() : null;
    if (!mountedRef.current) return;
    if (phrase) setTransitionPhrase(phrase);

    window.setTimeout(
      () => {
        if (!mountedRef.current) return;
        setCurrentIndex((i) => i + 1);
        setAnswerReady(false);
        setTransitionPhrase(null);
        setIsAdvancing(false);
      },
      phrase ? TRANSITION_MS : 0,
    );
  }, [
    isAdvancing,
    isLastQuestion,
    onComplete,
    t,
    transitionEndpoint,
    transitionText,
  ]);

  if (questions.length === 0) return null;

  /** As perguntas já fechadas, com a resposta de cada uma. */
  const answered = questions.slice(0, currentIndex);

  return (
    <div className="space-y-5">
      <StickyExerciseBar className="flex items-center justify-end gap-2">
        <ExerciseTimer
          durationSeconds={durationSeconds}
          resetKey={resetKey}
          onExpire={() => setGuideExpired(true)}
        />
      </StickyExerciseBar>
      {guideExpired && !isFinished && <ExerciseTimeUpNotice guide />}

      {/* A conversa até agora: cada pergunta com o que o candidato respondeu. */}
      {answered.length > 0 && (
        <div className="space-y-3">
          {answered.map((question, index) => (
            <div key={questionKey(index)} className="space-y-2">
              <div className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3">
                <p className="text-xs font-black uppercase tracking-wider text-indigo-300">
                  AngloBot
                </p>
                <p className="text-base leading-relaxed text-white/90">
                  {renderBold(question)}
                </p>
              </div>
              <div className="rounded-2xl border border-indigo-300/30 bg-indigo-500/10 px-4 py-3">
                <p className="text-xs font-black uppercase tracking-wider text-white/70">
                  {t("speakerYou")}
                </p>
                <p className="text-base leading-relaxed text-white">
                  {answers[questionKey(index)] ?? ""}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}

      {transitionPhrase && (
        <div className="flex items-center gap-2 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm italic text-white/80">
          <Mic size={14} className="shrink-0 text-indigo-300" aria-hidden="true" />
          {transitionPhrase}
        </div>
      )}

      {!isFinished && !transitionPhrase && (
        <div className="sticky bottom-0 z-20 exercise-block space-y-3 bg-[rgba(10,14,26,0.92)] p-5 backdrop-blur-xl">
          <p className="exercise-body-text">
            <span className="mr-2 font-black text-indigo-300">
              {currentIndex + 1}.
            </span>
            {renderBold(questions[currentIndex])}
          </p>
          <SpeechToTextField
            value={answers[key] ?? ""}
            onChange={(val) => onSelect(key, val)}
            onTranscriptReady={() => setAnswerReady(true)}
            sessionId={sessionId}
            questionKey={key}
            disabled={isAdvancing}
            endpoint={transcribeEndpoint}
          />
          {answerReady && (
            <div className="space-y-2">
              <p className="text-sm text-white/80">{t("spokenRecordAgainHint")}</p>
              <button
                type="button"
                onClick={() => void handleContinue()}
                disabled={isAdvancing}
                className="min-h-11 w-full rounded-2xl bg-indigo-700 px-6 text-xs font-black uppercase tracking-widest text-white transition-all hover:bg-indigo-800 active:scale-95 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {t(isLastQuestion ? "spokenFinishPart" : "spokenNextQuestion")}
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

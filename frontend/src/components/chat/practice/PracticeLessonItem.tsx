/**
 * src/components/chat/practice/PracticeLessonItem.tsx
 *
 * Um exercício da aula de exercícios do Practice (ChatInterface com purpose
 * "practice-bank"), no seu próprio bloco:
 * - a fala de abertura do bot, por cima;
 * - o exercício num cartão com o cabeçalho preso ao topo da conversa enquanto
 *   o cartão está à vista (nome do cartão da skill, tema e nível); as barras
 *   presas de dentro do exercício ficam por baixo dele (--sticky-exercise-top,
 *   global.css);
 * - por baixo, a conversa sobre este exercício (perguntas do aluno, respostas
 *   e a fala de fecho), com o indicador de escrita enquanto há um pedido.
 *
 * O cartão é o alvo do chip "Voltar ao exercício" (exerciseRef).
 */
import React from "react";
import ChatMessage from "../ChatMessage";
import { TypingIndicator } from "../TypingIndicator";
import { PracticeExerciseBlock } from "../../dashboard/practice/bank/PracticeExerciseBlock";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { PRACTICE_CARD_TITLES } from "../../../lib/practiceLesson";
import type { LessonScore, PracticeLessonItem as LessonItem } from "../../../lib/practiceLesson";
import type { AreaFeedback } from "../../../lib/practiceBank";
import { plainText, renderBold } from "../assessment/utils/markdown";
import { LanguageHintBox, ModerationNoticeBox } from "../lesson/script/ScriptNotices";

/** Props do `PracticeLessonItem`. */
interface PracticeLessonItemProps {
  /** O item da aula a desenhar: mensagem, exercício, aviso ou pista. */
  item: LessonItem;
  /** Variante do inglês, passada às mensagens e ao exercício. */
  variant: "UK" | "US";
  /** Perfil para as bolhas (tradução, leitura em voz alta, avatar). */
  nativeLanguage: string;
  /** URL do avatar do aluno; null mostra as iniciais de `userNames`. */
  userAvatar: string | null;
  /** Nomes do aluno, de onde saem as iniciais do avatar. */
  userNames: { firstName: string; lastName: string; username: string };
  /** Voz Piper da leitura em voz alta. */
  botVoice: string | null;
  /**
   * Avisa que o exercício acabou, com a pontuação (null quando não é pontuado)
   * e com o juízo por área da 1.ª correcção, quando o servidor o mandou.
   */
  onFinished: (key: string, score: LessonScore | null, feedback?: AreaFeedback | null) => void;
  /** Põe uma frase na caixa de texto (a versão inglesa da pista de língua). */
  onUseSentence?: (text: string) => void;
  /** A espera é de uma pergunta (o indicador de escrita está na conversa ao lado). */
  hideTyping?: boolean;
  /** Recebe o bloco inteiro (para o scroll até ao exercício novo). */
  itemRef?: (node: HTMLDivElement | null) => void;
  /** Recebe o cartão do exercício (para o chip de voltar ao exercício). */
  exerciseRef?: (node: HTMLElement | null) => void;
}

/** Desenha o item conforme o seu tipo: bolha, exercício, aviso ou pista. */
export const PracticeLessonItem: React.FC<PracticeLessonItemProps> = ({
  item,
  variant,
  nativeLanguage,
  userAvatar,
  userNames,
  botVoice,
  onFinished,
  onUseSentence,
  hideTyping = false,
  itemRef,
  exerciseRef,
}) => {
  const { t } = useTranslation();
  const { exercise } = item;
  const headingId = `practice-lesson-${item.key}`;
  // O cabeçalho em texto corrido, para o `title` e para o nome acessível: o
  // espaço depois dos dois pontos cai na fronteira dos dois `span`, e sem ele
  // o leitor de ecrã lê o prefixo colado ao tema.
  const headingText = `${t(PRACTICE_CARD_TITLES[exercise.skill])}: ${plainText(exercise.content.topic)}`;

  const bubble = (id: string | number, text: string, sender: "ai" | "user") => (
    <ChatMessage
      key={id}
      text={text}
      sender={sender}
      nativeLanguage={nativeLanguage}
      userAvatar={userAvatar}
      userNames={userNames}
      botVoice={botVoice}
    />
  );

  return (
    <div ref={itemRef} className="scroll-mt-2 space-y-4">
      {bubble(`${item.key}-open`, item.opening, "ai")}

      <section
        ref={exerciseRef}
        aria-labelledby={headingId}
        className="practice-lesson-card rounded-2xl border border-white/15 bg-black/20"
      >
        <header className="practice-lesson-header sticky top-0 z-30 flex items-center gap-3 rounded-t-2xl border-b border-white/10 bg-[rgba(10,14,26,0.92)] px-4 backdrop-blur-xl sm:px-6">
          {/* O prefixo vem na língua da interface e o tema em inglês: o `lang`
              fica no tema e não no cabeçalho inteiro. */}
          <h2
            id={headingId}
            aria-label={headingText}
            className="min-w-0 flex-1 truncate text-base font-bold text-white"
            title={headingText}
          >
            <span className="text-white/70">{t(PRACTICE_CARD_TITLES[exercise.skill])}: </span>
            <span lang="en">{renderBold(exercise.content.topic)}</span>
          </h2>
          <span className="shrink-0 rounded-lg border border-white/40 px-2 text-xs font-black leading-6 text-indigo-100">
            {exercise.level}
          </span>
        </header>
        <div className="p-4 sm:p-6">
          <PracticeExerciseBlock
            exercise={exercise}
            variant={variant}
            studySheet
            onFinished={(score, feedback) => onFinished(item.key, score, feedback)}
            learner={{ avatar: userAvatar, names: userNames }}
            /* O rodapé do exercício feito fica vazio: a aula acaba por baixo
               da conversa, no botão de concluir. Nos tipos de fluxo próprio
               isto tira os botões de navegação entre exercícios, que a aula
               não tem. */
            finalActions={<span />}
          />
        </div>
      </section>

      {/* As perguntas a meio do exercício e as respostas ficam na conversa ao
          lado (AsideConversation); aqui só o que é da aula (o fecho). */}
      {item.messages.filter((message) => !message.aside).map((message) =>
        message.notice ? (
          <ModerationNoticeBox key={message.id} notice={message.notice} />
        ) : message.hint ? (
          <LanguageHintBox key={message.id} english={message.hint.english} onUse={onUseSentence} />
        ) : (
          bubble(message.id, message.text, message.sender)
        ),
      )}

      {item.pending > 0 && !hideTyping && <TypingIndicator />}
    </div>
  );
};

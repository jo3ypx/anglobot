/**
 * src/components/dashboard/practice/bank/PracticeExerciseBlock.tsx
 *
 * Um exercício do banco do Practice dentro da aula de exercícios
 * (ChatInterface com purpose "practice-bank", bloco em
 * components/chat/practice/PracticeLessonItem.tsx): enunciado, material de
 * apoio, perguntas do tipo, correcção e acções.
 *
 * Na aula, o tema e o nível ficam no cabeçalho preso do bloco
 * e `onFinished` avisa quando a correcção fica final
 * — é aí que o bot fecha o exercício (lesson-turn "after_check").
 *
 * Fluxo:
 * 1. "Verificar" só fica activo com todas as perguntas respondidas;
 * 2. 1.ª correcção (attempt "first", registada): certo/errado, pista e
 *    explicação da opção escolhida; a resposta certa só nas perguntas que não
 *    podem ser tentadas outra vez; "X de Y certas";
 * 3. se houver perguntas a corrigir, só essas ficam editáveis e "Verificar
 *    outra vez" envia a nova tentativa (attempt "retry", não registada);
 * 4. no fim: respostas certas, definições (vocabulary), transcrição e áudio sem
 *    limite (listening). O rodapé fica sem botões: o exercício acaba em si
 *    mesmo e é o modal de conclusão que leva o aluno de volta à lista. Só
 *    `finalActions` pode pôr lá alguma coisa (numa lição: "Continuar").
 *
 * O guided_writing, o spoken_roleplay e o spoken_long_turn têm fluxo próprio e
 * substituem o corpo e o rodapé deste bloco (feedback e reescrita; fases
 * faladas e resumo) — são os únicos que ainda navegam entre exercícios.
 *
 * Numa lição com guião, o mesmo bloco corrige por `gradeRequest` (o motor das
 * lições usa a mesma correcção do banco), fecha com "Continuar" e pode ter um
 * texto de apoio de fora (`reference`) ao lado das perguntas. Um exercício já
 * feito abre com `initial` (respostas e correcção final), só de leitura.
 * O texto de apoio (email, artigo ou carta do reading, transcrição do
 * listening no fim) fica ao lado das perguntas em ecrãs largos
 * (ReferenceSplit), como os diálogos de onde vêm as opções de um
 * matching; num reading com vários textos, os textos ficam um por baixo do
 * outro e cada parte diz a que texto se refere. Todo o texto do exercício passa por renderBold:
 * o itálico e o negrito do livro vêm nos ficheiros em markdown.
 */
import React, { useRef, useState } from "react";
import { BookOpen } from "lucide-react";
import { useAuthFetch } from "../../../../hooks/auth/useAuthFetch";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import { API_BASE_URL, PRACTICE_MEDIA_PATH } from "../../../../lib/api";
import {
  exerciseMediaUrl,
  initialAnswers,
  missingAnswers,
  sameOptions,
  type AreaFeedback,
  type BankExercise,
  type GradeResult,
} from "../../../../lib/practiceBank";
import { plainText, renderBold } from "../../../chat/assessment/utils/markdown";
import { ReferenceSplit } from "../../../chat/assessment/shared/ui/ReferenceSplit";
import { StickyExerciseBar } from "../../../chat/assessment/shared/ui/StickyExerciseBar";
import { EmailWindow } from "../../../chat/assessment/shared/exercises/EmailWindow";
import { AlertModal } from "../../../common/AlertModal";
import { StudySheetModal } from "../../../common/reference/StudySheetModal";
import { ChoiceQuestion, DialogueChoice, ExampleChoice } from "./ChoiceItems";
import { MatchingGrid } from "./MatchingGrid";
import { GapVerbBox, GapVerbForm, GapWordBox, LetterOrder, SentenceCorrection, WordInsertion, WordOrder } from "./TypedItems";
import { ExcerptOrderItem } from "./ExcerptOrderItem";
import { StatementTable } from "./StatementTable";
import { GuidedWritingItem } from "./GuidedWritingItem";
import { SpokenRoleplayItem } from "./SpokenRoleplayItem";
import { PracticeAudioPlayer } from "./PracticeAudioPlayer";
import { LetterCard } from "./LetterCard";
import { GappedSentencesItems, KeyWordTransformationItems, WordFormationItem, WrittenGapSentences } from "./WrittenGapItems";
import { SpokenLongTurnItem } from "./SpokenLongTurnItem";
import { DialogueReference } from "./DialogueReference";

/** Props do `PracticeExerciseBlock`. */
interface PracticeExerciseBlockProps {
  /** O exercício a desenhar; o `exercise_type` escolhe o componente interno. */
  exercise: BankExercise;
  /** Variante do inglês da conta. */
  variant: "UK" | "US";
  /**
   * Avança para o exercício seguinte. Só os tipos entregues a um componente
   * próprio o usam (guided_writing, spoken_roleplay, spoken_long_turn), e só
   * sem `finalActions`: o rodapé dos tipos corrigidos aqui não navega para
   * lado nenhum.
   */
  onNext?: () => void;
  /** Recua para o exercício anterior. Mesma nota do `onNext`. */
  onBack?: () => void;
  /** Avatar e nomes do aluno (o comentário publicado num fórum do writing). */
  learner?: { avatar: string | null; names: { firstName: string; lastName: string; username: string } };
  /**
   * A correcção ficou final: com os números da 1.ª correcção nos tipos com
   * perguntas; null no writing (depois da reescrita) e na parte oral (resumo).
   */
  onFinished?: (
    score: { correct: number; total: number } | null,
    feedback?: AreaFeedback | null,
  ) => void;
  /**
   * Correcção por outro caminho que não o banco (um exercício de uma lição com
   * guião: POST /api/lesson/script/). Sem isto, corrige em /api/practice/bank/answer/.
   */
  gradeRequest?: (answers: Record<string, string>, attempt: "first" | "retry") => Promise<GradeResult>;
  /**
   * Botões do rodapé depois de o exercício ficar feito, que de outro modo fica
   * vazio (na lição: "Continuar"). Vale também nos tipos de fluxo próprio
   * (guided_writing, spoken_roleplay, spoken_long_turn), onde toma o lugar dos
   * botões de navegação entre exercícios: quem monta o bloco é que decide se
   * há para onde ir.
   */
  finalActions?: React.ReactNode;
  /**
   * Texto de apoio de fora do exercício (numa lição com guião: o chat, as
   * conversas ou a imagem de que as perguntas falam), ao lado das perguntas em
   * ecrãs largos, como o texto de um reading.
   */
  reference?: { node: React.ReactNode; label: string } | null;
  /**
   * Botão que abre o material de estudo **deste** exercício: a secção da ficha
   * que ele trata, e não a ficha da unidade inteira, que é mais matéria do que
   * o exercício pede. Sem secção (`exercise.study_section` a null) o botão não
   * aparece.
   *
   * Só no Practice. **Nunca numa lição com guião**: lá os cartões aparecem por
   * ordem, à medida que a matéria é dada, e um botão que abrisse a ficha
   * saltava à frente do que ainda não foi ensinado — e, num exercício de
   * vocabulário, entregava a resposta.
   */
  studySheet?: boolean;
  /**
   * Revisão de uma cópia gravada (lição já concluída, `reviewMode`): o
   * exercício é de leitura, seja qual for o estado da correcção guardada. As
   * perguntas ficam travadas, não há botão de corrigir e nada é enviado ao
   * servidor; o material de apoio e os leitores de áudio continuam a servir.
   */
  readOnly?: boolean;
  /**
   * Exercício já feito (numa lição com guião, depois de um refresh ou quando o
   * step segue): abre com as respostas do aluno e a correcção final, só de
   * leitura — as respostas e as explicações continuam à vista.
   */
  initial?: {
    /** Respostas do aluno, por chave de pergunta. */
    answers: Record<string, string>;
    /** Correcção de cada pergunta, como veio do servidor. */
    grade: GradeResult;
    /** Certas e total do exercício; null quando ele não é pontuado. */
    score: { correct: number; total: number } | null;
  } | null;
}

/**
 * Desenha um exercício do banco: o enunciado, o material de apoio que ele
 * tiver e as perguntas do seu tipo, mais os botões de navegar e de corrigir.
 */
export const PracticeExerciseBlock: React.FC<PracticeExerciseBlockProps> = ({
  exercise,
  variant,
  onNext,
  onBack,
  onFinished,
  learner,
  gradeRequest,
  finalActions,
  reference,
  studySheet = false,
  readOnly = false,
  initial = null,
}) => {
  const { t, lang } = useTranslation();
  const authFetch = useAuthFetch();
  const { content, exercise_type: type } = exercise;

  const [answers, setAnswers] = useState<Record<string, string>>(() =>
    initial ? { ...initialAnswers(type, content), ...initial.answers } : initialAnswers(type, content),
  );
  const [savedGrade, setGrade] = useState<GradeResult | null>(initial?.grade ?? null);
  // Em revisão a correcção conta sempre como final, mesmo que a guardada tenha
  // ficado a meio de uma nova tentativa: é `final` que faz o `isEditable`
  // travar as perguntas e o rodapé deixar de ter o botão de corrigir.
  const grade = readOnly && savedGrade ? { ...savedGrade, final: true } : savedGrade;
  const [firstScore, setFirstScore] = useState<{ correct: number; total: number } | null>(initial?.score ?? null);
  // O juízo por área vem só na 1.ª correcção, que é a que diz o que o aluno
  // sabia; guarda-se aqui para o fim, como a pontuação.
  const firstFeedbackRef = useRef<AreaFeedback | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [failed, setFailed] = useState(false);
  const [sheetOpen, setSheetOpen] = useState(false);

  const setAnswer = (number: number, value: string) => {
    if (readOnly) return;
    setAnswers((prev) => ({ ...prev, [String(number)]: value }));
  };

  // O guided_writing e o spoken_roleplay não têm perguntas: o corpo deles é
  // outro e não passa por esta contagem.
  const missing = missingAnswers(content.questions ?? [], answers).length;
  const final = grade?.final ?? false;
  const retrying = grade !== null && !final;

  const check = async () => {
    if (readOnly || submitting || missing > 0 || final) return;
    setSubmitting(true);
    try {
      const attempt = grade ? "retry" : "first";
      let data: GradeResult;
      if (gradeRequest) {
        data = await gradeRequest(answers, attempt);
      } else {
        const res = await authFetch("/api/practice/bank/answer/", {
          method: "POST",
          json: { exercise_id: exercise.id, answers, variant, attempt },
        });
        if (!res.ok) throw new Error(String(res.status));
        data = (await res.json()) as GradeResult;
      }
      // A pontuação mostrada é sempre a da 1.ª correcção (a registada).
      const shownScore = grade ? firstScore : { correct: data.correct_count, total: data.total };
      if (!grade) {
        setFirstScore(shownScore);
        firstFeedbackRef.current = data.feedback ?? null;
      }
      setGrade(data);
      if (data.final) onFinished?.(shownScore, firstFeedbackRef.current);
    } catch {
      setFailed(true);
    } finally {
      setSubmitting(false);
    }
  };

  // Sem barra com o tema e o nível: o tema já está no cabeçalho do bloco (ou na
  // fala do bot) e o nível é informação do motor, não do aluno. O que interessa
  // ao aluno é o enunciado. O tema continua a dar o nome à secção para os
  // leitores de ecrã (aria-label).
  // Material de estudo: a ficha da unidade **deste** exercício, num modal. O
  // botão fica junto ao enunciado, que é onde a dúvida aparece.
  // O material de estudo só se oferece quando este exercício tem matéria sua:
  // o servidor diz qual é a secção (selectors/practice/practice_bank.py:
  // exercise_study_section) e manda null quando não há nenhuma. Sem isto, o
  // botão aparecia também nas skills sem ficha e abria um modal vazio.
  const studySection = exercise.study_section ?? null;
  const header = studySheet && studySection ? (
    <div className="flex justify-end">
      <button
        type="button"
        onClick={() => setSheetOpen(true)}
        className="flex min-h-11 items-center gap-2 rounded-xl border border-white/40 bg-white/5 px-3 text-xs font-bold uppercase tracking-wider text-white transition-colors hover:bg-white/10"
      >
        <BookOpen size={14} aria-hidden="true" />
        {t("studyMaterial")}
      </button>
    </div>
  ) : null;

  const questionsByPart = (part: number) => (content.questions ?? []).filter((q) => (q.part ?? 0) === part);
  const topicLabel = plainText(content.topic);

  // O enunciado é o do ficheiro e mais nada. As regras de como se responde —
  // cada posição uma vez, a primeira já dada — estão escritas no `INSTRUCTIONS:`
  // da fixture, em inglês e na voz do livro, como as que o livro já traz
  // ("Use each idiom once."): assim o enunciado é uma língua só e lê-se de
  // seguida.
  const instructions = (
    <p lang="en" className="text-lg font-semibold leading-relaxed text-white">
      {renderBold(content.instructions)}
    </p>
  );

  let body: React.ReactNode;
  if (type === "gap_multiple_choice") {
    body = (
      <div className="space-y-4">
        {content.example?.stem && content.example.options && content.example.answer && (
          <ExampleChoice stem={content.example.stem} options={content.example.options} answer={content.example.answer} />
        )}
        {content.questions.map((q) => (
          <ChoiceQuestion key={q.number} question={q} value={answers[String(q.number)] ?? ""} onSelect={(v) => setAnswer(q.number, v)} grade={grade} />
        ))}
      </div>
    );
  } else if (type === "dialogue_multiple_choice") {
    body = (
      <DialogueChoice lines={content.lines ?? []} example={content.example} questions={content.questions} answers={answers} onSelect={setAnswer} grade={grade} />
    );
  } else if (type === "reading_multiple_choice" || type === "listening_multiple_choice") {
    const parts = (content.parts ?? []).map((part) => (typeof part === "string" ? { instructions: part, example: null } : part));
    // Listening com um áudio por parte: cada parte tem o seu leitor, preso ao
    // topo enquanto essa parte está à vista.
    const partPlayer = (audioFile: string | undefined) =>
      type === "listening_multiple_choice" && audioFile && content.audio ? (
        <StickyExerciseBar>
          <PracticeAudioPlayer
            src={`${API_BASE_URL}${PRACTICE_MEDIA_PATH}/${exercise.media_folder}/${audioFile}`}
            playsAllowed={content.audio.plays_allowed}
            unlimited={final}
          />
        </StickyExerciseBar>
      ) : null;
    const questions = (
      <div className="space-y-6">
        {parts.map((part, index) => (
          <section key={index} className="space-y-4">
            {partPlayer("audio_file" in part ? part.audio_file : undefined)}
            {"text" in part && part.text !== undefined && content.source?.texts?.[part.text] && (
              /* Reading com vários textos: a parte diz a que texto se refere. */
              <p className="text-sm font-black uppercase tracking-wider text-amber-200">
                {t("practiceTextNumber").replace("{number}", String(part.text + 1))}:{" "}
                <span lang="en" className="normal-case tracking-normal">{renderBold(content.source.texts[part.text].title)}</span>
              </p>
            )}
            <h3 className="flex gap-2 text-lg font-semibold leading-relaxed text-white">
              <span className="h-fit shrink-0 rounded-lg border border-white/40 px-2 text-xs font-black uppercase leading-6 tracking-wider text-indigo-200">
                {t("practicePart").replace("{number}", String(index + 1))}
              </span>
              <span lang="en">{renderBold(part.instructions)}</span>
            </h3>
            {"write" in part && part.write ? (
              /* Parte de escrita de um listening: frases num cartão, cada uma com a lacuna a escrever. */
              <WrittenGapSentences questions={questionsByPart(index)} answers={answers} onAnswer={setAnswer} grade={grade} />
            ) : part.box ? (
              /* Parte de caixa ("complete with the words in the box"): a caixa do
                 gap_word_box, sem se prender ao topo (o leitor já está preso). */
              <GapWordBox
                content={{ ...content, box: part.box, example: part.example, questions: questionsByPart(index) }}
                answers={answers}
                onAnswer={setAnswer}
                grade={grade}
                stickyBox={false}
              />
            ) : sameOptions(questionsByPart(index)) ? (
              /* Correspondência: terminações uma vez e letras por item, como no livro. */
              <MatchingGrid
                options={questionsByPart(index)[0].options ?? {}}
                example={part.example ? { stem: part.example.stem, answer: part.example.answer } : null}
                questions={questionsByPart(index)}
                answers={answers}
                onSelect={setAnswer}
                grade={grade}
                eachOnce={"each_once" in part && Boolean(part.each_once)}
              />
            ) : (
              <>
                {part.example?.options && <ExampleChoice stem={part.example.stem} options={part.example.options} answer={part.example.answer} />}
                {questionsByPart(index).map((q) => (
                  <ChoiceQuestion key={q.number} question={q} value={answers[String(q.number)] ?? ""} onSelect={(v) => setAnswer(q.number, v)} grade={grade} />
                ))}
              </>
            )}
          </section>
        ))}
      </div>
    );
    if (type === "reading_multiple_choice" && content.source) {
      const paragraphs = (content.source.text ?? "").split(/\n\s*\n/).map((paragraph, index) => (
        <p key={index} lang="en" className="whitespace-pre-line text-lg leading-relaxed text-white/90">
          {renderBold(paragraph)}
        </p>
      ));
      const source = content.source;
      let sourceView: React.ReactNode;
      if (source.type === "articles") {
        // Vários textos: um por baixo do outro, numerados, cada um com o seu título.
        sourceView = (
          <div className="space-y-4">
            {(source.texts ?? []).map((text, textIndex) => (
              <article key={textIndex} lang="en" className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-5">
                <p className="text-xs font-black uppercase tracking-widest text-amber-200">
                  <span lang={lang}>{t("practiceTextNumber").replace("{number}", String(textIndex + 1))}</span>
                </p>
                <h3 className="text-center text-xl font-black text-white">{renderBold(text.title)}</h3>
                {text.paragraphs ? (
                  <LetterCard paragraphs={text.paragraphs} />
                ) : (
                  text.text.split(/\n\s*\n/).map((paragraph, paragraphIndex) => (
                    <p key={paragraphIndex} className="whitespace-pre-line text-lg leading-relaxed text-white/90">
                      {renderBold(paragraph)}
                    </p>
                  ))
                )}
              </article>
            ))}
          </div>
        );
      } else if (source.type === "letter") {
        // Carta: saudação, parágrafos (numerados quando o livro os numera) e fecho.
        sourceView = <LetterCard paragraphs={source.paragraphs ?? []} />;
      } else if (source.type === "article" && source.paragraphs) {
        // Artigo com parágrafos numerados (as perguntas referem-se a eles).
        sourceView = <LetterCard title={source.title} paragraphs={source.paragraphs} />;
      } else if (source.type === "article") {
        // Artigo: título e parágrafos, como o texto de apoio do writing.
        sourceView = (
          <article lang="en" className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-5">
            {source.title && <h3 className="text-center text-xl font-black text-white">{renderBold(source.title)}</h3>}
            {paragraphs}
          </article>
        );
      } else {
        sourceView = (
          <EmailWindow from={source.from} to={source.to} text={source.text ?? ""}>
            <div className="space-y-3">{paragraphs}</div>
          </EmailWindow>
        );
      }
      body = (
        <ReferenceSplit
          referenceLabel={t("readingTextView")}
          mainLabel={t("questionsView")}
          reference={sourceView}
        >
          {questions}
        </ReferenceSplit>
      );
    } else if (type === "listening_multiple_choice" && content.audio) {
      // Um só áudio: o leitor fica por cima de todas as partes. Com um áudio por
      // parte (file a null), os leitores já estão dentro de cada parte.
      const player = content.audio.file ? (
        <StickyExerciseBar>
          <PracticeAudioPlayer
            src={`${API_BASE_URL}${PRACTICE_MEDIA_PATH}/${exercise.media_folder}/${content.audio.file}`}
            playsAllowed={content.audio.plays_allowed}
            unlimited={final}
          />
        </StickyExerciseBar>
      ) : null;
      const transcriptLine = (line: { speaker: string; text: string }, index: number) => (
        <div key={index} className="grid gap-x-3 sm:grid-cols-[7rem_minmax(0,1fr)]">
          <dt className="font-black text-indigo-200">{line.speaker}</dt>
          <dd className="m-0 text-lg leading-relaxed text-white/90">{renderBold(line.text)}</dd>
        </div>
      );
      body =
        final && grade?.transcript ? (
          <div className="space-y-4">
            {player}
            <ReferenceSplit
              referenceLabel={t("transcriptLabel")}
              mainLabel={t("questionsView")}
              referenceSide="right"
              defaultView="main"
              reference={
                <div lang="en" className="space-y-5 rounded-2xl border border-white/10 bg-black/20 p-5">
                  {grade.transcript.some((line) => line.part !== undefined) ? (
                    parts.map((_, partIndex) => (
                      <section key={partIndex} className="space-y-3">
                        <h4 className="text-xs font-black uppercase tracking-wider text-indigo-200">
                          {t("practicePart").replace("{number}", String(partIndex + 1))}
                        </h4>
                        <dl className="space-y-3">
                          {grade.transcript!.filter((line) => line.part === partIndex).map(transcriptLine)}
                        </dl>
                      </section>
                    ))
                  ) : (
                    <dl className="space-y-3">{grade.transcript.map(transcriptLine)}</dl>
                  )}
                </div>
              }
            >
              {questions}
            </ReferenceSplit>
          </div>
        ) : (
          <div className="space-y-4">
            {player}
            {questions}
          </div>
        );
    } else {
      body = questions;
    }
  } else if (type === "statement_choice") {
    body = (
      <StatementTable
        heading={content.heading ?? ""}
        options={content.options ?? {}}
        example={content.example?.stem && content.example.answer ? { stem: content.example.stem, answer: content.example.answer } : null}
        questions={content.questions ?? []}
        answers={answers}
        onSelect={setAnswer}
        grade={grade}
      />
    );
  } else if (type === "matching") {
    const grid = (
      <MatchingGrid
        options={content.options ?? {}}
        example={content.example?.stem && content.example.answer ? { stem: content.example.stem, answer: content.example.answer } : null}
        questions={content.questions ?? []}
        answers={answers}
        onSelect={setAnswer}
        grade={grade}
        eachOnce
        exchange={Boolean(content.exchange)}
      />
    );
    // Com os diálogos de onde vêm as opções, ficam ao lado da grelha, como o
    // texto de um reading.
    body = content.dialogues ? (
      <ReferenceSplit
        referenceLabel={t("practiceDialoguesView")}
        mainLabel={t("questionsView")}
        reference={<DialogueReference dialogues={content.dialogues} letters={Object.keys(content.options ?? {})} />}
      >
        {grid}
      </ReferenceSplit>
    ) : (
      grid
    );
  } else if (type === "gap_word_box") {
    body = (
      <GapWordBox
        content={content}
        answers={answers}
        onAnswer={setAnswer}
        grade={grade}
        mediaUrl={(file) => exerciseMediaUrl(exercise, file)}
      />
    );
  } else if (type === "gap_verb_box") {
    body = <GapVerbBox content={content} answers={answers} onAnswer={setAnswer} grade={grade} />;
  } else if (type === "word_order") {
    body = <WordOrder content={content} answers={answers} onAnswer={setAnswer} grade={grade} />;
  } else if (type === "sentence_correction") {
    body = <SentenceCorrection content={content} answers={answers} onAnswer={setAnswer} grade={grade} />;
  } else if (type === "letter_order") {
    body = <LetterOrder content={content} answers={answers} onAnswer={setAnswer} grade={grade} />;
  } else if (type === "excerpt_order") {
    body = <ExcerptOrderItem content={content} answers={answers} onAnswer={setAnswer} grade={grade} />;
  } else if (type === "word_insertion") {
    body = <WordInsertion content={content} answers={answers} onAnswer={setAnswer} grade={grade} />;
  } else if (type === "gap_verb_form") {
    body = <GapVerbForm content={content} answers={answers} onAnswer={setAnswer} grade={grade} />;
  } else if (type === "key_word_transformation") {
    body = <KeyWordTransformationItems content={content} answers={answers} onAnswer={setAnswer} grade={grade} />;
  } else if (type === "word_formation") {
    body = <WordFormationItem content={content} answers={answers} onAnswer={setAnswer} grade={grade} />;
  } else if (type === "gapped_sentences") {
    body = <GappedSentencesItems content={content} answers={answers} onAnswer={setAnswer} grade={grade} />;
  } else if (type === "guided_writing") {
    // O writing tem o seu próprio fluxo (feedback e reescrita), sem correcção
    // por perguntas: substitui o corpo e o rodapé deste bloco.
    return (
      <section aria-label={topicLabel} className="space-y-5">
        {header}
        {instructions}
        <GuidedWritingItem exercise={exercise} variant={variant} onNext={onNext} onBack={onBack} onFinished={() => onFinished?.(null)} finalActions={finalActions} learner={learner} />
      </section>
    );
  } else if (type === "spoken_roleplay") {
    // A parte oral tem o seu próprio fluxo (fases, microfone e resumo do
    // servidor), sem correcção por perguntas: substitui o corpo e o rodapé.
    return (
      <section aria-label={topicLabel} className="space-y-5">
        {header}
        {instructions}
        <SpokenRoleplayItem exercise={exercise} variant={variant} onNext={onNext} onBack={onBack} onFinished={() => onFinished?.(null)} finalActions={finalActions} />
      </section>
    );
  } else if (type === "spoken_long_turn") {
    // O long turn tem o seu próprio fluxo (cartão, relógio-guia, fases e resumo do servidor).
    return (
      <section aria-label={topicLabel} className="space-y-5">
        {header}
        {instructions}
        <SpokenLongTurnItem exercise={exercise} variant={variant} onNext={onNext} onBack={onBack} onFinished={() => onFinished?.(null)} finalActions={finalActions} />
      </section>
    );
  } else {
    body = null;
  }

  return (
    <section aria-label={topicLabel} className="space-y-5">
      {header}
      {instructions}

      {reference ? (
        <ReferenceSplit referenceLabel={reference.label} mainLabel={t("questionsView")} reference={reference.node}>
          {body}
        </ReferenceSplit>
      ) : (
        body
      )}

      {grade?.glosses && final && (
        <div className="rounded-2xl border border-white/10 bg-black/20 p-4">
          <h3 className="mb-2 text-xs font-black uppercase tracking-widest text-white/80">{t("practiceGlosses")}</h3>
          <dl lang="en" className="space-y-1">
            {Object.entries(grade.glosses).map(([word, definition]) => (
              <div key={word} className="text-white/90">
                <dt className="inline font-bold text-white">{word}</dt>: <dd className="inline">{renderBold(definition)}</dd>
              </div>
            ))}
          </dl>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-white/15 pt-4">
        <div aria-live="polite" className="text-sm font-bold">
          {firstScore && (
            <p className="text-lg text-white">
              {t("practiceScore").replace("{correct}", String(firstScore.correct)).replace("{total}", String(firstScore.total))}
            </p>
          )}
          {retrying && <p className="text-white/80">{t("practiceRetryHint")}</p>}
          {!grade && missing > 0 && (
            <p className="text-white/80">{t("practiceMissingAnswers").replace("{count}", String(missing))}</p>
          )}
        </div>
        <div className="flex flex-wrap gap-2">
          {/* Corrigido, o rodapé é só o que o pai mandar (finalActions): o
              exercício acaba em si mesmo, e quem o monta é que sabe o que vem
              a seguir. Em revisão vale a mesma regra. */}
          {readOnly || final ? (
            finalActions ?? null
          ) : (
            <button
              type="button"
              onClick={() => void check()}
              disabled={submitting || missing > 0}
              className="min-h-11 rounded-xl bg-indigo-700 px-5 text-sm font-black uppercase tracking-wider text-white hover:bg-indigo-800 disabled:cursor-not-allowed disabled:bg-black/20 disabled:text-white/80"
            >
              {grade ? t("practiceCheckAgain") : t("practiceCheckAnswers")}
            </button>
          )}
        </div>
      </div>

      <AlertModal
        isOpen={failed}
        onClose={() => setFailed(false)}
        title={t("practiceErrorTitle")}
        body={t("practiceAnswerFailed")}
        labelledBy="practice-answer-error-title"
      />

      {studySheet && studySection && (
        <StudySheetModal
          isOpen={sheetOpen}
          onClose={() => setSheetOpen(false)}
          skill={exercise.skill}
          variant={variant}
          unitId={exercise.unit_code}
          sectionId={studySection}
        />
      )}
    </section>
  );
};

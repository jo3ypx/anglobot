/**
 * src/components/dashboard/roadmap/StepContentModal.tsx
 *
 * O conteúdo de um step concluído, no roadmap, em três zonas com título:
 *
 *   1. **Material de estudo** — as fichas (palavras com o áudio, tabelas de
 *      gramática, dicas), o texto do reading e as transcrições do listening,
 *      pela ordem da lição (GET /api/lesson/step-content/). Um texto seguido
 *      leva os botões de ler em voz alta, ler devagar e traduzir (TextTools).
 *   2. **As tuas gravações** — as leituras e as fases da parte oral **deste
 *      step**, na mesma tabela que a lição abre (RecordingsModal): ouvir,
 *      analisar a pronúncia e apagar. As do Practice nunca aparecem aqui: é
 *      para isso que a gravação leva o `step` de onde veio.
 *
 *      No step da **Leitura** a zona traz também o microfone
 *      (StepReadingRecorder): é aqui que se volta a gravar depois de o step
 *      estar concluído, e por isso o modal passa nesse step a duas colunas —
 *      o texto fica à esquerda e o microfone à direita, para se poder ler e
 *      gravar sem andar para cima e para baixo. Em ecrã estreito o
 *      ReferenceSplit troca entre as duas vistas com as duas montadas, que dá
 *      no mesmo sem scroll.
 *
 *      A zona **fica sempre** nos steps onde se grava (Leitura e Fala), com
 *      gravações ou sem elas, e a contagem é refeita assim que a tabela muda.
 *      Escondê-la a zero faz a funcionalidade parecer perdida em vez de
 *      vazia, e contar só à abertura deixa no ecrã um número que já não é o
 *      verdadeiro.
 *   3. **O que escreveste** — o texto entregue no `guided_writing` e o feedback,
 *      desenhados como na lição (WritingFeedbackView).
 *
 * As **imagens de contexto ficam de fora** (o mapa, os balões, as fotografias
 * das perguntas): chegavam aqui soltas, sem a tabela nem as perguntas ao lado.
 * Uma imagem dentro de um cartão fica — foi escrita como material de estudo.
 *
 * É um só modal para todos os steps, seja qual for o skill.
 */
import React, { useCallback, useEffect, useState } from "react";
import { useStudyClockHold } from "../../../hooks/study/studyClockScope";
import { BookOpen, Mic, PenLine } from "lucide-react";
import { useAuthFetch } from "../../../hooks/auth/useAuthFetch";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { API_BASE_URL, LESSON_MEDIA_PATH } from "../../../lib/api";
import type { SheetBlock } from "../../../lib/lessonScript";
import { readableText } from "../../../lib/lessonScript";
import type { WritingFeedback } from "../../../lib/practiceBank";
import { SheetBlocks } from "../../common/reference/ReferenceSheetSection";
import { TextTools } from "../../common/reference/TextTools";
import { WritingFeedbackView } from "../../common/reference/WritingFeedbackView";
import { RecordingsModal } from "../../common/reference/RecordingsModal";
import { ReferenceSplit } from "../../chat/assessment/shared/ui/ReferenceSplit";
import { StepReadingRecorder } from "./StepReadingRecorder";
import { SpeechVoiceContext, defaultVoice } from "../../../lib/speechVoice";
import { PracticeAudioPlayer } from "../practice/bank/PracticeAudioPlayer";
import { Modal, MODAL_LOADING_DURATION } from "../../common/Modal";
import { useSavedSections } from "../../../hooks/dashboard/practice/useSavedSections";
import { SaveSectionButton, SavedSectionsError } from "../../common/reference/SaveSectionButton";
import { SavedSectionsContext } from "../../../hooks/dashboard/practice/savedSectionsContext";

/** Uma secção de conteúdo do step, como vem do servidor. */
interface ContentSection {
  /** Título da secção. */
  title: string;
  /** Blocos a desenhar, no formato das fichas. */
  blocks: SheetBlock[];
  /** Áudio da secção (a transcrição de um listening); null quando não tem. */
  audio: string | null;
  /** A secção vem de uma ficha: a ficha e a secção, para o *Guardar*. */
  ref?: { skill: string; section: string };
}

/** O texto que o aluno escreveu neste step e o feedback que recebeu. */
interface StepWriting {
  /** O texto entregue. */
  text: string;
  /** O feedback do texto; null quando o step não tem feedback guardado. */
  feedback: WritingFeedback | null;
}

/** Título de uma zona do modal; só é desenhado quando a zona tem alguma coisa. */
const ZoneTitle: React.FC<{ icon: React.ReactNode; children: React.ReactNode }> = ({ icon, children }) => (
  <h3 className="flex items-center gap-2 text-sm font-black uppercase tracking-wider text-emerald-300">
    {icon}
    {children}
  </h3>
);


/**
 * As zonas do card, empilhadas ou em duas colunas.
 *
 * Com `split`, a primeira zona — o material de estudo, onde vive o texto da
 * leitura — fica de um lado e tudo o resto do outro, pelo mesmo ReferenceSplit
 * que os exercícios com texto de apoio usam. É o que permite ler e gravar ao
 * mesmo tempo: em ecrã largo as duas colunas estão à vista, e em ecrã estreito
 * o interruptor troca entre elas com as duas montadas — nos dois casos sem se
 * andar para cima e para baixo dentro do card.
 *
 * Sem `split`, as zonas ficam empilhadas como sempre estiveram. É o caso de
 * todos os steps em que não se grava: aí a divisão só partiria o ecrã em duas
 * sem nada a ganhar.
 */
const StepZones: React.FC<{ split: boolean; children: React.ReactNode }> = ({ split, children }) => {
  const { t } = useTranslation();
  const zones = React.Children.toArray(children).filter(Boolean);
  if (!split || zones.length < 2) return <>{zones}</>;
  const [study, ...rest] = zones;
  return (
    <ReferenceSplit
      reference={study}
      referenceLabel={t("readingTextView")}
      mainLabel={t("stepContentZoneRecordings")}
    >
      <div className="space-y-8">{rest}</div>
    </ReferenceSplit>
  );
};

/**
 * Carrega o conteúdo do step ao abrir e desenha as suas zonas: as secções com
 * áudio e ferramentas de texto, o que o aluno escreveu com o feedback, e o
 * acesso às gravações. O relógio de estudo corre enquanto está aberto.
 */
export const StepContentModal: React.FC<{
  /** Modal visível; o conteúdo é recarregado de cada vez que passa a true. */
  isOpen: boolean;
  /** Fecha o modal. */
  onClose: () => void;
  /** Código da unidade. */
  unitCode: string;
  /** Título da unidade, mostrado no cabeçalho. */
  unitTitle: string;
  /** Step cujo conteúdo se pede. */
  step: string;
  /** Nome do step, já traduzido. */
  stepLabel: string;
  /** Variante do inglês da conta. */
  variant: string;
}> = ({ isOpen, onClose, unitCode, unitTitle, step, stepLabel, variant }) => {
  // Rever o conteúdo de um step é estudo: o relógio de estudo corre com o modal aberto.
  useStudyClockHold(isOpen);
  // O *Guardar* das secções que vêm de uma ficha: uma leitura com o modal aberto.
  const savedSections = useSavedSections(variant, isOpen);
  const authFetch = useAuthFetch();
  const { t } = useTranslation();
  const [loading, setLoading] = useState(true);
  const [sections, setSections] = useState<ContentSection[]>([]);
  const [writing, setWriting] = useState<StepWriting | null>(null);
  const [failed, setFailed] = useState(false);
  // Zona 2: quantas gravações este step tem, para a zona só aparecer quando
  // há alguma. A tabela em si vive no RecordingsModal, que é o mesmo dos dois
  // lados — aqui e no bloco da lição.
  const [recordings, setRecordings] = useState(0);
  const [recordingsOpen, setRecordingsOpen] = useState(false);
  /**
   * Quantas gravações este step tem. Fica numa função própria porque é lida
   * de dois sítios: à abertura do modal e a cada mudança da tabela (apagar uma
   * gravação, guardar outra).
   */
  const countRecordings = useCallback(async () => {
    try {
      const params = new URLSearchParams({ unit_id: unitCode, variant, step });
      const res = await authFetch(`/api/recordings/?${params.toString()}`);
      if (!res.ok) return;
      const list = (await res.json()) as unknown[];
      setRecordings(Array.isArray(list) ? list.length : 0);
    } catch {
      // Sem resposta, a contagem fica como está: mais vale o número de há
      // instantes do que um zero que não é verdade.
    }
  }, [authFetch, unitCode, variant, step]);
  useEffect(() => {
    if (!isOpen) return;
    let cancelled = false;
    /** Temporizador que tira o ecrã de carregamento; cancelado ao fechar. */
    let loaderTimer: number | undefined;
    // Os setState ficam dentro da função assíncrona, fora do corpo do efeito.
    const load = async () => {
      setLoading(true);
      setFailed(false);
      try {
        const params = new URLSearchParams({ unit_id: unitCode, step, variant });
        const res = await authFetch(`/api/lesson/step-content/?${params.toString()}`);
        if (!res.ok) throw new Error(String(res.status));
        const data = (await res.json()) as {
          sections: ContentSection[];
          writing?: StepWriting | null;
        };
        if (cancelled) return;
        setSections(Array.isArray(data.sections) ? data.sections : []);
        setWriting(data.writing?.text ? data.writing : null);
        // Quantas gravações este step tem — leituras e fases da parte oral.
        // A tabela é do RecordingsModal; aqui só se sabe quantas são.
        if (cancelled) return;
        await countRecordings();
      } catch {
        if (!cancelled) {
          setSections([]);
          setWriting(null);
          setRecordings(0);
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
  }, [isOpen, unitCode, step, variant, authFetch, countRecordings]);

  // Os steps em que se grava. A zona fica de pé nos dois mesmo sem gravações,
  // para a tabela continuar à mão depois de o aluno apagar a última; nos
  // outros steps só aparece se houver alguma coisa lá dentro.
  const showRecordings = step === "reading" || step === "speaking" || recordings > 0;
  // Só na Leitura: é o único step em que se grava a ler um texto, e portanto o
  // único em que ter o texto e o microfone à vista ao mesmo tempo é preciso.
  const isReading = step === "reading";

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      loading={loading}
      loadingTitle={t("stepContentLoading")}
      labelledBy="step-content-modal-title"
      size="full"
      showCloseButton
    >

      <div className="mb-6 flex items-center gap-4">
        <div className="resource-icon-badge-blue">
          <BookOpen size={22} aria-hidden="true" />
        </div>
        <div>
          <h2 id="step-content-modal-title" className="section-title">
            {stepLabel}
          </h2>
          <p className="mt-0.5 text-sm text-white/80">{unitTitle}</p>
        </div>
      </div>

      {/* Sem scroll próprio: o modal já faz o seu, e dois scrolls encaixados
          apertavam o conteúdo num terço do ecrã. */}
      <SpeechVoiceContext.Provider value={defaultVoice(variant)}>
        <SavedSectionsContext.Provider value={savedSections}>
        <SavedSectionsError />
        <div className="space-y-8">
          {failed ? (
            <p role="alert" className="py-12 text-center text-white/90">
              {t("stepContentFailed")}
            </p>
          ) : sections.length === 0 && !showRecordings && !writing ? (
            <p className="py-12 text-center italic text-white/80">{t("stepContentEmpty")}</p>
          ) : (
            <StepZones split={isReading && sections.length > 0}>
              {sections.length > 0 && (
                <section className="space-y-3" data-zone="study">
                  <ZoneTitle icon={<BookOpen size={16} aria-hidden="true" />}>
                    {t("stepContentZoneStudy")}
                  </ZoneTitle>
                  {sections.map((section, index) => {
                    // Frases (transcrição, texto do reading, conversa, os Can
                    // do objectives da Introduction): levam os botões de ler e
                    // traduzir, com o título junto, que também está em inglês.
                    // Uma tabela ou uma caixa de palavras não — o bloco `words`
                    // já tem TTS por palavra.
                    const body = readableText(section.blocks);
                    const spoken = body && section.title ? `${section.title}\n${body}` : body;
                    return (
                      <div key={index} className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-4">
                        {section.title ? (
                          <div className="flex flex-wrap items-start justify-between gap-3">
                            <h4 lang="en" className="text-lg font-black text-white">
                              {section.title}
                            </h4>
                            {section.ref && (
                              <SaveSectionButton
                                sectionRef={{ unit_code: unitCode, skill: section.ref.skill, section: section.ref.section }}
                                title={section.title}
                              />
                            )}
                          </div>
                        ) : (
                          section.audio &&
                          section.blocks.length === 0 && (
                            <h4 className="text-sm font-bold text-white/90">{t("stepContentAudio")}</h4>
                          )
                        )}
                        {section.audio && (
                          <PracticeAudioPlayer
                            src={`${API_BASE_URL}${LESSON_MEDIA_PATH}/${section.audio}`}
                            playsAllowed={0}
                            unlimited
                            showUnlimited={false}
                          />
                        )}
                        <SheetBlocks blocks={section.blocks} />
                        {spoken && <TextTools text={spoken} />}
                      </div>
                    );
                  })}
                </section>
              )}

              {showRecordings && (
                <section className="space-y-3">
                  <ZoneTitle icon={<Mic size={16} aria-hidden="true" />}>
                    {t("stepContentZoneRecordings")}
                  </ZoneTitle>
                  <div className="space-y-4 rounded-2xl border border-white/10 bg-black/20 p-4">
                    <div className="flex flex-wrap items-center gap-3">
                      <p className="text-sm text-white/80">
                        {recordings > 0
                          ? t("stepContentRecordingsCount").replace("{n}", String(recordings))
                          : t("stepContentRecordingsNone")}
                      </p>
                      <button
                        type="button"
                        onClick={() => setRecordingsOpen(true)}
                        className="ml-auto flex min-h-11 items-center gap-2 rounded-xl border border-white/40 bg-white/5 px-3 text-xs font-bold uppercase tracking-wider text-white transition-colors hover:bg-white/10"
                      >
                        <Mic size={14} aria-hidden="true" />
                        {t("yourRecordings")}
                      </button>
                    </div>
                    {isReading && (
                      <StepReadingRecorder
                        unitId={unitCode}
                        variant={variant}
                        step={step}
                        kept={recordings}
                        onSaved={() => void countRecordings()}
                      />
                    )}
                  </div>
                </section>
              )}

              {writing && (
                <section className="space-y-3">
                  <ZoneTitle icon={<PenLine size={16} aria-hidden="true" />}>
                    {t("stepContentZoneWriting")}
                  </ZoneTitle>
                  <div className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-4">
                    <p lang="en" className="whitespace-pre-line text-white/90">
                      {writing.text}
                    </p>
                    {writing.feedback && <WritingFeedbackView feedback={writing.feedback} />}
                  </div>
                </section>
              )}
            </StepZones>
          )}
        </div>
        </SavedSectionsContext.Provider>
      </SpeechVoiceContext.Provider>

      <RecordingsModal
        isOpen={recordingsOpen}
        onClose={() => setRecordingsOpen(false)}
        unitId={unitCode}
        variant={variant}
        step={step}
        // Apagar uma gravação na tabela reconta aqui, sem fechar nada.
        onChanged={() => void countRecordings()}
      />
    </Modal>
  );
};

/**
 * src/components/common/reference/ReferenceSheetSection.tsx
 *
 * Uma secção de uma ficha de conteúdo (lib/lessonScript.ts, ReferenceSheet):
 * o cartão de ensino de uma lição com guião mostra uma secção, e o painel de
 * referência do Practice mostra a ficha inteira, secção a secção, com este
 * mesmo componente.
 *
 * Blocos: texto, dica, palavras (bandeira, som — clip, se o houver, ou TTS na
 * voz do SpeechVoiceContext (lib/speechVoice.ts) — e sílaba acentuada),
 * exemplos, erros típicos (a forma errada riscada e a certa), tabelas, com
 * grupos (as terminações das nacionalidades, como no livro), conversas (uma
 * fala por linha, com o falante), chats de grupo (mensagens em balões, com a
 * bandeira de cada pessoa), perfis de uma rede social (`posts`: o ícone de
 * perfil, o nome e o texto de cada pessoa, como no livro) e imagens (com texto
 * alternativo).
 *
 * `SheetBlocks` desenha só os blocos, sem título: o texto de apoio ao lado das
 * perguntas de um exercício de uma lição e o modelo de um texto.
 *
 * Acessibilidade: a sílaba acentuada vai a negrito **e** sublinhada (não só
 * pela cor) e o leitor de ecrã ouve "acento em …"; o botão do clip diz a
 * palavra que toca; a forma errada tem o rótulo "Errado" além do risco.
 */
import React, { useContext, useEffect, useState } from "react";
import { Lightbulb, UserRound, Volume2 } from "lucide-react";
import { speak, stopSpeech } from "../../../lib/tts";
import { SpeechVoiceContext } from "../../../lib/speechVoice";
import { useAuthFetch } from "../../../hooks/auth/useAuthFetch";
import { FlagIcon } from "../FlagIcon";
import { SaveSectionButton } from "./SaveSectionButton";
import type { SectionRef } from "../../../hooks/dashboard/practice/useSavedSections";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { API_BASE_URL, LESSON_MEDIA_PATH } from "../../../lib/api";
import { claimAudio, releaseAudio } from "../../../lib/audioBus";
import { renderBold } from "../../chat/assessment/utils/markdown";
import {
  asWord,
  stressedSyllables,
  type SheetBlock,
  type SheetCell,
  type SheetSection,
  type SheetWord,
} from "../../../lib/lessonScript";

/**
 * Um só leitor para os clips, partilhado pela página: tocar uma palavra pára
 * a anterior. O leitor entra no barramento (lib/audioBus.ts), por isso também
 * pára a leitura em voz alta e o áudio do exercício, e é parado por eles.
 */
let clipPlayer: HTMLAudioElement | null = null;

/** Pára o clip a tocar. É esta função que entra e sai do barramento de áudio. */
function stopClip(): void {
  clipPlayer?.pause();
}

/**
 * Toca o clip de uma palavra, criando o leitor partilhado na primeira vez.
 * Pára o clip anterior e toma o barramento de áudio.
 *
 * @param path Caminho do ficheiro dentro da pasta de média das lições.
 * @returns A promessa do `play()`, que rejeita quando o ficheiro não toca.
 */
function playClip(path: string): Promise<void> {
  if (clipPlayer === null) {
    clipPlayer = new Audio();
    clipPlayer.addEventListener("ended", () => releaseAudio(stopClip));
  }
  clipPlayer.pause();
  clipPlayer.src = `${API_BASE_URL}${LESSON_MEDIA_PATH}/${path}`;
  claimAudio(stopClip);
  return clipPlayer.play();
}

/**
 * Botão de ouvir uma palavra que tem clip gravado. Se o ficheiro não tocar,
 * a mensagem de falha fica no `title` e é anunciada pelo leitor de ecrã.
 *
 * @param path Caminho do clip.
 * @param label Palavra que o clip diz, usada no rótulo do botão.
 */
const AudioButton: React.FC<{ path: string; label: string }> = ({ path, label }) => {
  const { t } = useTranslation();
  /** O último `play()` rejeitou. */
  const [failed, setFailed] = useState(false);

  /** Toca o clip e liga `failed` se ele não arrancar. */
  const play = () => {
    setFailed(false);
    playClip(path).catch(() => setFailed(true));
  };

  return (
    <button
      type="button"
      onClick={play}
      aria-label={t("sheetListen").replace("{word}", label)}
      title={failed ? t("sheetAudioFailed") : undefined}
      className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-white/25 bg-white/5 text-white hover:bg-white/15"
    >
      <Volume2 size={16} aria-hidden="true" />
      <span role="status" className="sr-only">
        {failed ? t("sheetAudioFailed") : ""}
      </span>
    </button>
  );
};

/** A palavra, com a sílaba acentuada marcada quando a ficha a dá. */
const WordText: React.FC<{ word: SheetWord }> = ({ word }) => {
  const { t } = useTranslation();
  const syllables = stressedSyllables(word);
  // Itálico: no material de estudo, uma palavra ou uma expressão em inglês é
  // um exemplo, e distingue-se assim do texto que a explica.
  if (!syllables) return <span lang="en" className="italic">{renderBold(word.text)}</span>;
  const stressed = syllables.find((s) => s.stressed)?.text ?? "";
  return (
    <span lang="en" className="italic">
      <span aria-hidden="true">
        {syllables.map((syllable, index) =>
          syllable.stressed ? (
            <strong key={index} className="font-black text-white underline decoration-2 underline-offset-4">
              {syllable.text}
            </strong>
          ) : (
            <span key={index} className="text-white/90">
              {syllable.text}
            </span>
          ),
        )}
      </span>
      <span className="sr-only">
        {word.text}, {t("sheetStress").replace("{syllable}", stressed)}
      </span>
    </span>
  );
};

/**
 * Uma célula da ficha: bandeira (quando a tem), a palavra com o acento marcado
 * e o botão do clip do livro, quando a palavra traz um.
 */
const WordCell: React.FC<{ cell: SheetCell }> = ({ cell }) => {
  /** A célula normalizada em palavra (as células podem vir como texto solto). */
  const word = asWord(cell);
  return (
    <span className="inline-flex items-center gap-2">
      {word.flag && <FlagIcon countryCode={word.flag} size={28} />}
      <WordText word={word} />
      {/* Só com um clip do livro. Nas tabelas, a leitura em voz alta é feita
          pelo `RowSpeakButton`, um por linha. */}
      {word.audio && <AudioButton path={word.audio} label={word.text} />}
    </span>
  );
};

/**
 * Lê em voz alta uma linha da tabela, na voz do bot da variante.
 *
 * O "Ler em voz alta" da secção lê o bloco inteiro de uma vez, e isso não serve
 * para tabelas de expressões: o aluno precisa de ouvir cada uma à parte, para
 * a comparar com a da linha de cima. Por isso há um botão por linha, pequeno e
 * discreto para não competir com o conteúdo, e um segundo toque cala a leitura
 * em curso.
 */
const RowSpeakButton: React.FC<{ text: string }> = ({ text }) => {
  const { t } = useTranslation();
  const authFetch = useAuthFetch();
  /** Id da voz do bot da variante da conta; sem ela não há leitura. */
  const voiceId = useContext(SpeechVoiceContext);
  const [isSpeaking, setIsSpeaking] = useState(false);

  // Sair da ficha a meio de uma leitura cala-a.
  useEffect(() => () => stopSpeech(), []);

  const handleClick = async () => {
    if (isSpeaking) {
      stopSpeech();
      setIsSpeaking(false);
      return;
    }
    if (!voiceId) return;
    setIsSpeaking(true);
    await speak(text, { voiceId, onEnd: () => setIsSpeaking(false), authFetch });
  };

  if (!voiceId) return null;
  return (
    <button
      type="button"
      onClick={handleClick}
      aria-label={
        (isSpeaking ? t("stopReadingAloud") : t("sheetListen").replace("{word}", text))
      }
      className={`ml-2 inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-white/15 align-middle hover:bg-white/15 ${
        isSpeaking ? "bg-white/15 text-white" : "bg-white/5 text-white/60"
      }`}
    >
      <Volume2 size={13} aria-hidden="true" />
    </button>
  );
};

/**
 * Texto com quebras de linha desenhado como um `<p>` por linha, com o negrito
 * do markdown já interpretado.
 */
const Lines: React.FC<{ text: string; className?: string }> = ({ text, className }) => (
  <>
    {text.split("\n").map((line, index) => (
      <p key={index} lang="en" className={className}>
        {renderBold(line)}
      </p>
    ))}
  </>
);

/**
 * Uma tabela da ficha. Cada grupo é um `<tbody>` com um cabeçalho de grupo;
 * uma tabela sem grupos é tratada como um grupo único sem rótulo.
 */
const TableBlock: React.FC<{ block: Extract<SheetBlock, { type: "table" }> }> = ({ block }) => {
  /** Grupos a desenhar; as linhas soltas formam um grupo sem rótulo. */
  const groups = block.groups ?? [{ label: "", rows: block.rows ?? [] }];
  return (
    <div className="overflow-x-auto">
      {/* table-fixed: colunas da mesma largura, para duas tabelas seguidas
          (positivo/negativo, perguntas/respostas) ficarem alinhadas. */}
      <table className="w-full min-w-[20rem] table-fixed border-collapse text-left text-base">
        <thead>
          <tr>
            {block.columns.map((column) => (
              <th
                key={column}
                scope="col"
                lang="en"
                className="border-b border-white/20 px-3 py-2 text-sm font-bold text-white/90"
              >
                {column}
              </th>
            ))}
          </tr>
        </thead>
        {groups.map((group, groupIndex) => (
          <tbody key={groupIndex}>
            {group.label && (
              <tr>
                <th
                  scope="rowgroup"
                  colSpan={block.columns.length}
                  lang="en"
                  className="bg-indigo-500/15 px-3 py-1.5 text-sm font-black text-indigo-100"
                >
                  {group.label}
                </th>
              </tr>
            )}
            {group.rows.map((row, rowIndex) => {
              // O que a linha diz, para a leitura em voz alta: as células pela
              // ordem em que estão, separadas por vírgula.
              const rowText = row
                .map((cell) => asWord(cell).text)
                .filter(Boolean)
                .join(", ");
              return (
                <tr key={rowIndex} className="border-b border-white/10">
                  {row.map((cell, cellIndex) => (
                    <td key={cellIndex} className="break-words px-3 py-2 align-middle text-white">
                      <WordCell cell={cell} />
                      {/* O botão vai na última célula: um por linha, e as
                          colunas mantêm a largura do `table-fixed`. */}
                      {cellIndex === row.length - 1 && rowText && (
                        <RowSpeakButton text={rowText} />
                      )}
                    </td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        ))}
      </table>
    </div>
  );
};

/**
 * As cores dos perfis de um bloco `posts`, pela ordem, como no livro (azul,
 * laranja, verde, rosa). A cor não diz nada que o nome não diga: é só para os
 * perfis se distinguirem de relance.
 */
const POST_COLORS = [
  { icon: "bg-sky-500", name: "text-sky-300" },
  { icon: "bg-orange-500", name: "text-orange-300" },
  { icon: "bg-lime-600", name: "text-lime-300" },
  { icon: "bg-pink-500", name: "text-pink-300" },
];

/**
 * Desenha um bloco da ficha conforme o seu `type`. Um tipo desconhecido não
 * desenha nada, para uma ficha nova não partir o ecrã.
 */
const Block: React.FC<{ block: SheetBlock }> = ({ block }) => {
  const { t } = useTranslation();
  switch (block.type) {
    case "text":
      return <Lines text={block.text} className="text-base leading-relaxed text-white" />;
    case "tip":
      return (
        <div className="flex gap-3 rounded-xl border border-amber-200/40 bg-amber-400/10 p-3">
          <Lightbulb size={18} aria-hidden="true" className="mt-0.5 shrink-0 text-amber-200" />
          <div className="space-y-1">
            <span className="sr-only">{t("sheetTip")}: </span>
            <Lines text={block.text} className="text-base leading-relaxed text-white" />
          </div>
        </div>
      );
    case "words":
      return (
        <ul className="flex flex-wrap gap-2">
          {block.items.map((item, index) => (
            <li key={index} className="rounded-xl border border-white/15 bg-white/5 px-3 py-2 text-base text-white">
              <WordCell cell={item} />
            </li>
          ))}
        </ul>
      );
    case "examples":
      return (
        <ul className="space-y-1 text-base text-white">
          {block.items.map((item, index) => (
            <li key={index} className="flex items-center gap-2">
              <span aria-hidden="true" className="text-indigo-200">
                •
              </span>
              <WordCell cell={item} />
            </li>
          ))}
        </ul>
      );
    case "not":
      return (
        <ul className="space-y-2">
          {block.items.map((item, index) => (
            <li key={index} className="rounded-xl border border-white/10 bg-black/20 p-3 text-base">
              <p className="text-white/85">
                <span className="mr-2 text-sm font-bold text-rose-200">{t("sheetWrong")}:</span>
                <s lang="en" className="italic">{renderBold(item.wrong)}</s>
              </p>
              <p className="text-white">
                <span className="mr-2 text-sm font-bold text-emerald-200">{t("sheetRight")}:</span>
                <span lang="en" className="italic">{renderBold(item.right)}</span>
              </p>
            </li>
          ))}
        </ul>
      );
    case "table":
      return <TableBlock block={block} />;
    case "dialogue":
      return (
        <dl lang="en" className="space-y-2 rounded-xl border border-white/10 bg-black/20 p-3">
          {block.lines.map((line, index) => (
            <div key={index} className="grid gap-x-3 sm:grid-cols-[7rem_minmax(0,1fr)]">
              <dt className="font-black text-indigo-200">{line.speaker}</dt>
              <dd className="m-0 text-base leading-relaxed text-white">{renderBold(line.text)}</dd>
            </div>
          ))}
        </dl>
      );
    case "chat":
      return (
        <section
          lang="en"
          aria-label={block.title ?? undefined}
          className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-3 sm:p-4"
        >
          {block.title && (
            <p className="text-center text-xs font-black uppercase tracking-widest text-white/80">{block.title}</p>
          )}
          <ul className="space-y-3">
            {block.messages.map((message, index) => (
              <li key={index} className="flex items-start gap-2">
                {message.flag ? (
                  <FlagIcon countryCode={message.flag} size={28} className="mt-1 shrink-0" />
                ) : (
                  <span aria-hidden="true" className="mt-1 h-[21px] w-7 shrink-0" />
                )}
                <div className="max-w-[90%] rounded-2xl rounded-tl-sm border border-white/15 bg-white/10 px-3 py-2">
                  <p className="text-sm font-black text-indigo-200">
                    {message.name}
                    {message.time && <span className="ml-2 font-normal text-white/80">{message.time}</span>}
                  </p>
                  <p className="text-base leading-relaxed text-white">{renderBold(message.text)}</p>
                </div>
              </li>
            ))}
          </ul>
        </section>
      );
    case "posts":
      return (
        <section
          lang="en"
          aria-label={block.title ?? undefined}
          className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-3 sm:p-4"
        >
          {block.title && <p className="text-center text-2xl font-black text-white">{block.title}</p>}
          <ul className="divide-y divide-white/15">
            {block.posts.map((post, index) => {
              const color = POST_COLORS[index % POST_COLORS.length];
              return (
                <li key={index} className="flex items-start gap-3 py-3 first:pt-0 last:pb-0">
                  <span
                    aria-hidden="true"
                    className={`mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-lg ${color.icon}`}
                  >
                    <UserRound size={24} className="text-white" />
                  </span>
                  <div className="min-w-0">
                    <p className={`text-lg font-black underline underline-offset-4 ${color.name}`}>{post.name}</p>
                    <p className="text-base leading-relaxed text-white">{renderBold(post.text)}</p>
                  </div>
                </li>
              );
            })}
          </ul>
        </section>
      );
    case "image":
      return (
        // A fotografia de apoio de um exercício: cresce até à largura da coluna
        // e só a altura a trava. Com o limite de altura antigo, uma fotografia
        // de retrato ficava pequena e deixava a coluna por aproveitar.
        <img
          src={`${API_BASE_URL}${LESSON_MEDIA_PATH}/${block.image}`}
          alt={block.alt}
          className="mx-auto h-auto max-h-[40rem] w-auto max-w-full rounded-2xl border border-white/10"
        />
      );
    default:
      return null;
  }
};

/** Só os blocos, sem título (texto de apoio de um exercício, modelo de um texto). */
export const SheetBlocks: React.FC<{ blocks: SheetBlock[] }> = ({ blocks }) => (
  <div className="space-y-4">
    {blocks.map((block, index) => (
      <Block key={index} block={block} />
    ))}
  </div>
);

/** Props do `ReferenceSheetSection`. */
interface ReferenceSheetSectionProps {
  /** Título e blocos da secção a desenhar. */
  section: Pick<SheetSection, "title" | "blocks">;
  /** Nível do título (h3 no chat, h2 no painel da ficha, h4 dentro de uma unidade nos Guardados). */
  headingLevel?: 2 | 3 | 4;
  /** Id do título, para outro elemento lhe poder apontar (`aria-labelledby`). */
  headingId?: string;
  /**
   * A referência da secção na ficha: com ela, e dentro de um
   * SavedSectionsContext, o título leva o botão *Guardar*.
   */
  saveRef?: SectionRef;
}

/**
 * Desenha o título da secção (com o botão *Guardar* quando há `saveRef`) e,
 * por baixo, os seus blocos pela ordem em que vêm na ficha.
 */
export const ReferenceSheetSection: React.FC<ReferenceSheetSectionProps> = ({
  section,
  headingLevel = 3,
  headingId,
  saveRef,
}) => {
  /** Etiqueta do título, escolhida pelo nível pedido. */
  const Heading = headingLevel === 2 ? "h2" : headingLevel === 4 ? "h4" : "h3";
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <Heading id={headingId} lang="en" className="text-xl font-black text-white">
          {renderBold(section.title)}
        </Heading>
        {saveRef && <SaveSectionButton sectionRef={saveRef} title={section.title.replace(/\*/g, "")} />}
      </div>
      {section.blocks.map((block, index) => (
        <Block key={index} block={block} />
      ))}
    </div>
  );
};

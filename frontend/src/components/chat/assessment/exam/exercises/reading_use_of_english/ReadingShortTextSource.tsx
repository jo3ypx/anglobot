// src/components/chat/assessment/exam/exercises/reading_use_of_english/ReadingShortTextSource.tsx
//
// Texto curto de ReadingShortTexts, com o aspecto do tipo de fonte (email,
// aviso, mensagem, etc.).

import { renderBold } from "../../../utils/markdown";
import { EmailWindow } from "../../../shared/exercises/EmailWindow";

/** Parte o texto em parágrafos por linhas em branco, ignorando os vazios. */
function splitParagraphsFE(text: string): string[] {
  return text
    .split(/\n\s*\n/)
    .map((p) => p.trim())
    .filter(Boolean);
}

/**
 * Escolhe o aspecto pelo `sourceType`: mensagem de telemóvel, email, ou o
 * cartão genérico com cabeçalho para os restantes tipos (avisos, bilhetes).
 */
export const ReadingShortTextSource: React.FC<{
  /** Tipo de fonte ("text_message", "email", …), que decide o aspecto. */
  sourceType: string;
  /** Cabeçalho do cartão; null quando a fonte não tem. */
  sourceHeading: string | null;
  /** Variante de estilo do tipo de fonte; null quando não há. */
  sourceStyle: string | null;
  /** Destinatário, só nos emails. */
  sourceTo: string | null;
  /** Remetente, só nos emails. */
  sourceFrom: string | null;
  /** Assunto, só nos emails. */
  sourceSubject: string | null;
  /** Corpo do texto, com os parágrafos separados por linhas em branco. */
  sourceText: string;
  /** "center" centra o texto; qualquer outro valor alinha à esquerda. */
  sourceAlign: string;
}> = ({
  sourceType, sourceHeading, sourceStyle, sourceTo, sourceFrom, sourceSubject, sourceText, sourceAlign,
}) => {
  const paragraphs = splitParagraphsFE(sourceText);
  const alignClass = sourceAlign === "center" ? "text-center" : "text-left";

  if (sourceType === "text_message") {
    const sender = paragraphs[paragraphs.length - 1] ?? "";
    return (
      <div
        className="max-w-[260px] mx-auto rounded-[2rem] border-4 border-white/15 bg-black/40 overflow-hidden shadow-xl"
        style={{ fontFamily: "'Inter', sans-serif" }}
      >
        <div className="flex justify-center pt-2 pb-1">
          <div className="w-10 h-1 rounded-full bg-white/15" />
        </div>
        <div className="flex flex-col items-center gap-1.5 pb-2 border-b border-white/10">
          <div className="w-10 h-10 rounded-full bg-indigo-700 border border-indigo-300/40 flex items-center justify-center text-white font-bold text-sm">
            {sender.charAt(0)}
          </div>
          <span className="text-white/80 text-sm font-semibold">{sender}</span>
        </div>
        <div className="px-3 py-4">
          <div className="bg-indigo-500/20 border border-indigo-400/40 rounded-2xl rounded-tl-sm px-3 py-2 max-w-[85%] space-y-1.5">
            {paragraphs.map((p, i) => (
              <p key={i} className="text-white text-base leading-snug [text-shadow:0_1px_2px_rgba(0,0,0,0.4)]">
                {renderBold(p)}
              </p>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (sourceType === "email") {
    return (
      <div className="max-w-sm mx-auto">
        <EmailWindow
          to={sourceTo ?? undefined}
          from={sourceFrom ?? undefined}
          subject={sourceSubject ?? undefined}
          text={sourceText}
        >
          {paragraphs.map((p, i) => (
            <p key={i} className="text-white text-lg leading-relaxed">{renderBold(p)}</p>
          ))}
        </EmailWindow>
      </div>
    );
  }

  if (sourceType === "note") {
    return (
      <div className="max-w-[220px] mx-auto" style={{ fontFamily: "'Comic Sans MS', 'Comic Sans', cursive" }}>
        <div className="relative rotate-1 bg-indigo-500/35 border border-indigo-400/40 shadow-xl aspect-square p-5 flex flex-col justify-center gap-1.5">
          <div
            className="absolute bottom-0 right-0 w-12 h-12 bg-black/30 blur-[3px]"
            style={{ clipPath: "polygon(100% 15%, 100% 100%, 15% 100%)" }}
          />
          <div
            className="absolute bottom-0 right-0 w-11 h-11 bg-indigo-600 shadow-lg"
            style={{ clipPath: "polygon(100% 0, 100% 100%, 0 100%)" }}
          />
          <div
            className="absolute bottom-0 right-0 w-11 h-11 bg-indigo-700/50"
            style={{ clipPath: "polygon(100% 30%, 100% 100%, 30% 100%)" }}
          />
          {paragraphs.map((p, i) => (
            <p key={i} className="text-white text-lg leading-snug [text-shadow:0_1px_2px_rgba(0,0,0,0.4)]">
              {renderBold(p)}
            </p>
          ))}
        </div>
      </div>
    );
  }

  // notice — 3 sub-estilos: placard / taped / simple
  const variant =
    sourceStyle || (sourceHeading === "NOTICES" ? "placard" : sourceHeading === "WANTED" ? "taped" : "simple");
  const fontStyle = { fontFamily: "'Atkinson Hyperlegible', sans-serif" };

  if (variant === "placard") {
    return (
      <div className="max-w-sm mx-auto p-4 bg-white/5 border-4 border-white/25 rounded-md" style={fontStyle}>
        <div className="relative pt-3">
          <div className="absolute -top-1 left-2 w-16 h-10 bg-white/10 border border-white/20 rounded-sm -rotate-6 z-0" />
          <div className="absolute -top-1 right-2 w-16 h-10 bg-white/10 border border-white/20 rounded-sm rotate-6 z-0" />
          <div className="relative z-10 flex justify-center mb-3">
            <div className="bg-indigo-700 border-2 border-indigo-300/50 rounded-sm px-4 py-1">
              <p className="text-white font-black text-sm uppercase tracking-widest">{sourceHeading}</p>
            </div>
          </div>
          <div className={`relative z-10 bg-indigo-500/50 border border-indigo-400/40 rounded-sm px-4 py-3 shadow-xl space-y-2 ${alignClass}`}>
            {paragraphs.map((p, i) => (
              <p key={i} className="text-white text-lg leading-snug [text-shadow:0_1px_2px_rgba(0,0,0,0.4)]">
                {renderBold(p)}
              </p>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (variant === "taped") {
    return (
      <div className="max-w-sm mx-auto" style={fontStyle}>
        <div className={`relative -rotate-1 bg-indigo-500/35 border border-indigo-400/40 rounded-sm px-4 py-4 shadow-xl ${alignClass}`}>
          <div className="absolute -top-2 left-6 w-12 h-5 bg-yellow-100/40 border border-yellow-100/60 rotate-3" />
          <div className="absolute -top-2 right-6 w-12 h-5 bg-yellow-100/40 border border-yellow-100/60 -rotate-2" />
          <p className="text-white font-black text-base uppercase tracking-widest text-center mb-2">{sourceHeading}</p>
          <div className="space-y-2">
            {paragraphs.map((p, i) => (
              <p key={i} className="text-white/90 text-lg leading-snug">{renderBold(p)}</p>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-sm mx-auto" style={fontStyle}>
      <div className={`bg-indigo-500/35 border-2 border-indigo-400/40 rounded-2xl px-5 py-4 shadow-xl ${alignClass}`}>
        {sourceHeading && <p className="text-white font-black text-xl uppercase tracking-wide mb-2 text-center">{sourceHeading}</p>}
        <div className="space-y-2.5">
          {paragraphs.map((p, i) => (
            <p key={i} className="text-white text-lg leading-snug">{renderBold(p)}</p>
          ))}
        </div>
      </div>
    </div>
  );
};

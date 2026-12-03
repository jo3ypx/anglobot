/**
 * src/components/chat/lesson/script/PictureGroupView.tsx
 *
 * Um troço do guião com fotografia: a fotografia e os blocos que falam dela.
 *
 * **A partir de 1024 px a fotografia fica numa coluna ao lado**, presa ao topo
 * enquanto o troço passa. É espaço que estava vazio, e assim o aluno responde
 * com ela à vista em vez de subir para a procurar.
 *
 * **Abaixo disso fica uma barra presa ao topo do troço**, aberta de início —
 * que é o momento em que o bot diz «Look at this photo» — e que se fecha com
 * um toque. Uma fotografia sempre aberta num ecrã estreito tirava à conversa e
 * à caixa de resposta a altura de que precisam, sobretudo com o teclado aberto.
 *
 * É o mesmo corte do `ReferenceSplit` dos exercícios: duas colunas em cima do
 * `lg`, interruptor por baixo dele.
 */
import React, { useState } from "react";
import { ChevronDown } from "lucide-react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";

/** O que o troço precisa para se desenhar. */
interface PictureGroupViewProps {
  /** Caminho da fotografia, já resolvido para a media das lições. */
  image: string;
  /** Texto alternativo da fotografia, escrito no guião. */
  alt: string;
  /** Guarda o elemento da fotografia, para o scroll até um evento o encontrar. */
  registerRef: (element: HTMLDivElement | null) => void;
  /** Os blocos do troço. */
  children: React.ReactNode;
}

/** Desenha a fotografia e os blocos que falam dela, conforme a largura. */
export const PictureGroupView: React.FC<PictureGroupViewProps> = ({
  image,
  alt,
  registerRef,
  children,
}) => {
  const { t } = useTranslation();
  /** A fotografia está aberta na barra do ecrã estreito. */
  const [open, setOpen] = useState(true);
  const panelId = `picture-${image.replace(/[^a-zA-Z0-9_-]/g, "-")}`;

  return (
    <div className="lg:flex lg:items-start lg:gap-5" ref={registerRef}>
      {/* Ecrã estreito: a barra presa, com a fotografia por baixo dela. */}
      <div className="lg:hidden">
        <div className="sticky top-0 z-10 -mx-1 mb-3 rounded-2xl border border-white/15 bg-[#12141c] px-3 py-2">
          <button
            type="button"
            onClick={() => setOpen((aberta) => !aberta)}
            aria-expanded={open}
            aria-controls={panelId}
            className="flex min-h-11 w-full items-center gap-3 text-left"
          >
            <img src={image} alt="" aria-hidden="true" className="h-9 w-9 shrink-0 rounded-lg object-cover" />
            <span className="flex-1 text-xs font-black uppercase tracking-widest text-white/80">
              {t(open ? "scriptHidePicture" : "scriptShowPicture")}
            </span>
            <ChevronDown
              size={18}
              aria-hidden="true"
              className={`text-white/80 transition-transform ${open ? "rotate-180" : ""}`}
            />
          </button>
        </div>
        <figure id={panelId} hidden={!open} className="mx-auto mb-4 w-fit max-w-full rounded-2xl border border-white/15 bg-black/20 p-3">
          <img src={image} alt={alt} className="mx-auto h-auto max-h-[40rem] w-auto max-w-full rounded-xl" />
        </figure>
      </div>

      {/* Ecrã largo: a fotografia na coluna do lado, presa ao topo. */}
      <figure className="hidden lg:block lg:w-[38%] lg:shrink-0 lg:sticky lg:top-0 rounded-2xl border border-white/15 bg-black/20 p-3">
        <img src={image} alt={alt} className="mx-auto h-auto max-h-[40rem] w-auto max-w-full rounded-xl" />
      </figure>

      <div className="min-w-0 flex-1 space-y-4">{children}</div>
    </div>
  );
};

/**
 * src/components/dashboard/profile/ProfileLevelDrawer.tsx
 *
 * A gaveta de um nível CEFR nas listas do Perfil, usada pelas três secções que
 * as têm: lições concluídas, exames de nível e avaliações de progresso. O
 * cabeçalho leva o nível, um resumo do que está lá dentro e a data por que a
 * gaveta está ordenada; o conteúdo entra como filhos.
 *
 * **Mostrar a data é parte da gaveta, e não um extra.** As listas do perfil
 * estão ordenadas da mais recente para a mais antiga, e uma lista ordenada por
 * uma data que não se vê lê-se como se estivesse por ordem nenhuma.
 *
 * **O cabeçalho leva `aria-label` escrito à mão.** O nome acessível de um botão
 * junta o texto dos filhos cortando os espaços das pontas de cada um, e três
 * `<span>` seguidos dão "A12 lessons18 Sept 2026". É o mesmo defeito que já
 * tinha sido corrigido nos cabeçalhos das unidades do Practice, e volta sempre
 * que um botão é montado a partir de pedaços.
 *
 * O estado de aberta ou fechada vive aqui. Cada gaveta é independente das
 * outras, e quem a desenha só decide se ela **nasce** aberta — a regra das
 * secções é só a primeira, que é a mais recente.
 *
 * A data e o id do painel são escritos pelo `lib/profileLists.ts`, que é de
 * onde as linhas de dentro das gavetas os lêem também.
 */
import React, { useState } from "react";
import { ChevronDown } from "lucide-react";
import { profileShortDate } from "../../../lib/profileLists";

/** Props do `ProfileLevelDrawer`. */
interface ProfileLevelDrawerProps {
  /** Código CEFR do nível, como aparece no cabeçalho ("A1"). */
  level: string;
  /** Linha curta com o que a gaveta tem dentro ("7 lições", "3 tentativas"). */
  summary: string;
  /** A data por que a gaveta está ordenada; null quando não há nenhuma. */
  date: string | null;
  /** Classe de cor do nível, para a secção manter a sua (emerald, amber, indigo). */
  accentClass: string;
  /** A gaveta nasce aberta. Só a primeira de cada secção o faz. */
  defaultOpen: boolean;
  /** Id do painel, para o `aria-controls` do cabeçalho. */
  panelId: string;
  /** O que a gaveta mostra quando está aberta. */
  children: React.ReactNode;
}

/** Cabeçalho que abre e fecha, e o painel com o conteúdo do nível. */
export const ProfileLevelDrawer: React.FC<ProfileLevelDrawerProps> = ({
  level,
  summary,
  date,
  accentClass,
  defaultOpen,
  panelId,
  children,
}) => {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div className="space-y-3">
      <button
        type="button"
        onClick={() => setOpen((aberta) => !aberta)}
        aria-expanded={open}
        aria-controls={panelId}
        aria-label={[level, summary, date ? profileShortDate(date) : null]
          .filter(Boolean)
          .join(" · ")}
        className="flex w-full min-h-11 items-center justify-between gap-4 rounded-2xl border border-white/10 bg-white/[0.03] px-6 py-3 text-left transition-colors hover:bg-white/5"
      >
        <span className="flex min-w-0 items-center gap-3">
          <span className={`text-sm font-black uppercase tracking-[0.2em] ${accentClass}`}>
            {level}
          </span>
          <span className="truncate text-xs font-bold uppercase tracking-widest text-white/80">
            {summary}
          </span>
        </span>
        <span className="flex shrink-0 items-center gap-4">
          {date && (
            <span className="text-xs font-bold uppercase tracking-widest text-white/80">
              {profileShortDate(date)}
            </span>
          )}
          <ChevronDown
            size={18}
            aria-hidden="true"
            className={`text-white/80 transition-transform ${open ? "rotate-180" : ""}`}
          />
        </span>
      </button>
      {/* `overflow-x-auto`: em ecrã estreito uma linha não cabe, e sem barra
          horizontal o que sobra fica cortado — a caixa de cada linha tem
          cantos redondos e corta o que passa deles. As linhas pedem
          `min-w-max` com `w-full`: em ecrã largo vale o 100% e o
          `justify-between` continua a afastar a data; em ecrã estreito vale
          a largura do conteúdo e a gaveta passa a andar de lado. */}
      <div id={panelId} hidden={!open} className="custom-scrollbar space-y-3 overflow-x-auto pl-3">
        {children}
      </div>
    </div>
  );
};

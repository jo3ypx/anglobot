/**
 * src/components/dashboard/profile/settings/SettingsSection.tsx
 *
 * Secção colapsável (acordeão) do modal de definições do perfil. Começa
 * fechada; o cabeçalho abre e fecha o conteúdo.
 *
 * A explicação do que a secção faz (`hint`) é desenhada aqui, logo a seguir ao
 * título e antes do conteúdo, igual em todas as secções: escrita em cada uma
 * delas, umas ficavam no fim do painel, outras não existiam, e a posição
 * mudava de secção para secção.
 *
 * O que é igual em todas é o **lugar**, não o peso: uma secção cuja acção não
 * se desfaz (`hintTone="danger"`) leva o aviso a vermelho, para não se ler como
 * uma nota informativa.
 */
import React, { useState } from "react";
import { ChevronDown, Check } from "lucide-react";

/** O que a secção precisa para se desenhar. */
interface SettingsSectionProps {
  /** Ícone à esquerda do título. */
  icon: React.ReactNode;
  /** Título da secção, já traduzido. */
  title: string;
  /**
   * Explicação do que a secção faz, já traduzida, desenhada por baixo do
   * título quando a secção está aberta.
   */
  hint?: string;
  /**
   * Peso do `hint`: "default" é uma explicação; "danger" é um aviso de uma
   * acção que não se desfaz, e sai a vermelho.
   */
  hintTone?: "default" | "danger";
  /** true mostra um visto verde junto à seta, mesmo com a secção fechada. */
  saved?: boolean;
  /** true abre a secção na primeira montagem. */
  defaultOpen?: boolean;
  /** Conteúdo da secção; só é desenhado com ela aberta. */
  children: React.ReactNode;
}

/**
 * O cabeçalho é um botão que alterna o estado aberto e anuncia-o por
 * `aria-expanded`; a seta roda meia volta quando abre. `defaultOpen` só conta
 * na primeira montagem — depois disso, quem manda é o clique.
 */
export const SettingsSection: React.FC<SettingsSectionProps> = ({
  icon,
  title,
  hint,
  hintTone = "default",
  saved = false,
  defaultOpen = false,
  children,
}) => {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div className="border-t border-white/10 pt-5 first:border-t-0 first:pt-0">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="min-h-11 min-w-11 w-full flex items-center justify-between gap-2 group"
      >
        <span className="flex items-center gap-2">
          {icon}
          <span className="text-xs font-black uppercase tracking-[0.2em] text-white/80 italic group-hover:text-white/80 transition-colors">
            {title}
          </span>
        </span>
        <span className="flex items-center gap-2 shrink-0">
          {saved && (
            <span className="flex items-center gap-1 text-emerald-300 text-xs font-black uppercase tracking-widest animate-in fade-in duration-200">
              <Check size={14} strokeWidth={3} aria-hidden="true" />
            </span>
          )}
          <ChevronDown
            size={18}
            className={`text-white/80 transition-transform duration-300 ${
              open ? "rotate-180 text-indigo-300" : ""
            }`}
          />
        </span>
      </button>
      {open && (
        <div className="mt-4 space-y-3 animate-in fade-in slide-in-from-top-1 duration-200">
          {hint && (
            <p
              className={`px-1 text-xs font-medium leading-relaxed ${
                hintTone === "danger" ? "text-red-300/90" : "text-white/80"
              }`}
            >
              {hint}
            </p>
          )}
          {children}
        </div>
      )}
    </div>
  );
};

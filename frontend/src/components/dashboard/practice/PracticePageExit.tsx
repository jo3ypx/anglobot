/**
 * src/components/dashboard/practice/PracticePageExit.tsx
 *
 * A saída das páginas dos cartões do Practice. O X do cabeçalho e o botão do
 * meio da página são a mesma acção, e por isso nunca aparecem os dois na mesma
 * página:
 *
 * - com conteúdo à vista, a saída é o `PracticeCloseButton` do cabeçalho;
 * - sem conteúdo, o cabeçalho não leva X e a saída é o botão do
 *   `PracticeEmptyState`, ao pé da explicação de não haver nada.
 *
 * As duas peças partilham o rótulo `practiceBackToHub`, e cada página escolhe
 * entre elas pela mesma condição com que escolhe o que desenhar no corpo.
 */
import React from "react";
import { ArrowLeft, X } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";

/** O X do cabeçalho, no mesmo sítio em todas as páginas do Practice. */
export const PracticeCloseButton: React.FC<{
  /** Sair da página e voltar ao hub do Practice. */
  onLeave: () => void;
}> = ({ onLeave }) => {
  const { t } = useTranslation();
  return (
    <button
      type="button"
      onClick={onLeave}
      aria-label={t("practiceBackToHub")}
      title={t("practiceBackToHub")}
      className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-white/40 bg-white/5 text-white/80 transition-colors hover:bg-white/10 hover:text-white"
    >
      <X size={20} aria-hidden="true" />
    </button>
  );
};

/**
 * O estado vazio de uma página do Practice: cartão com ícone, o porquê de não
 * haver nada, e o botão de voltar ao hub — a única saída da página enquanto
 * este estado estiver à vista.
 */
export const PracticeEmptyState: React.FC<{
  /** Ícone do topo do cartão. */
  icon: React.ReactNode;
  /** Título por cima do texto; omitido nos estados que só têm a mensagem. */
  title?: string;
  /** A mensagem em si. */
  body: string;
  /** Anuncia a mensagem como erro (`role="alert"`), e não como estado normal. */
  alert?: boolean;
  /** Sair da página e voltar ao hub do Practice. */
  onLeave: () => void;
}> = ({ icon, title, body, alert = false, onLeave }) => {
  const { t } = useTranslation();
  return (
    <div className="rounded-3xl border border-white/10 bg-black/20 p-10 text-center">
      <div className="mb-4 flex justify-center text-white/60" aria-hidden="true">
        {icon}
      </div>
      {title && <h2 className="mb-2 text-lg font-bold text-white">{title}</h2>}
      <p {...(alert ? { role: "alert" } : {})} className="mx-auto max-w-md text-sm text-white/80">
        {body}
      </p>
      <button type="button" onClick={onLeave} className="practice-cta-btn mx-auto">
        <ArrowLeft size={16} aria-hidden="true" />
        {t("practiceBackToHub")}
      </button>
    </div>
  );
};

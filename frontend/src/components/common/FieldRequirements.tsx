/**
 * src/components/common/FieldRequirements.tsx
 *
 * Ajuda dos campos de formulário, em duas peças:
 *
 * - `FieldRequirements`: a lista de regras de um campo, cada uma a ficar
 *   verde com um visto quando é cumprida, e uma linha opcional (`note`) com
 *   as regras que existem mas que o campo não consegue verificar. Aparece
 *   quando o campo está em foco ou já tem texto, e desaparece quando todas as
 *   regras estão cumpridas — deixa de ser ajuda e passa a ser ruído.
 * - `FieldHint`: uma linha de ajuda por baixo do campo. Com `error` fica
 *   vermelha e mostra o erro em vez da dica, para não haver duas linhas de
 *   texto a dizer coisas diferentes ao mesmo tempo.
 */
import React from "react";
import { Check, Circle } from "lucide-react";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import type { PasswordRequirement } from "../../lib/passwordRules";

/** Props do `FieldRequirements`. */
interface FieldRequirementsProps {
  /** Regras do campo (lib/passwordRules.ts). */
  rules: PasswordRequirement[];
  /** Mostrar a lista (campo em foco ou com texto). */
  show: boolean;
  /** Identificador para o `aria-describedby` do campo. */
  id?: string;
  /**
   * Linha por baixo da lista, para as regras que existem mas que o campo não
   * verifica. Sem visto nem círculo: um item que nunca fica verde lê-se como
   * uma regra por cumprir e é pior do que não estar lá.
   */
  note?: string;
}

/**
 * Lista as regras com visto (cumprida) ou círculo (por cumprir). A lista sai
 * do ecrã quando `show` é falso ou quando todas as regras já estão cumpridas,
 * mas o contentor com o `id` fica **sempre** no DOM: é dele que o campo
 * depende no `aria-describedby`, e um `id` que aparece e desaparece deixa a
 * referência pendurada. Vazio, o `empty:hidden` não lhe dá caixa nenhuma.
 * O `aria-live="polite"` faz o leitor de ecrã anunciar cada mudança.
 */
export const FieldRequirements: React.FC<FieldRequirementsProps> = ({ rules, show, id, note }) => {
  const { t } = useTranslation();
  /** Todas as regras cumpridas — a lista deixa de ser desenhada. */
  const allMet = rules.every((rule) => rule.met);

  return (
    <div id={id} className="empty:hidden" aria-live="polite">
      {show && !allMet && (
        <>
          <ul className="mt-2 space-y-1">
            {rules.map((rule) => (
              <li
                key={rule.key}
                className={`flex items-center gap-2 text-xs ${
                  rule.met ? "text-emerald-300" : "text-white/80"
                }`}
              >
                {rule.met ? (
                  <Check size={14} aria-hidden="true" />
                ) : (
                  <Circle size={14} aria-hidden="true" />
                )}
                <span>{t(rule.key)}</span>
              </li>
            ))}
          </ul>
          {note && <p className="mt-2 text-xs text-white/80">{note}</p>}
        </>
      )}
    </div>
  );
};

/** Props do `FieldHint`. */
interface FieldHintProps {
  /** Erro do campo; tem prioridade sobre a dica. */
  error?: string | null;
  /** Dica, mostrada quando não há erro e `show` é verdadeiro. */
  hint?: string;
  /** Mostrar a dica (por omissão, sim). */
  show?: boolean;
  /** Identificador para o `aria-describedby` do campo. */
  id?: string;
}

/**
 * Desenha uma linha só: o erro a vermelho quando existe, senão a dica. Sem
 * erro e sem dica (ou com `show` falso) não desenha nada.
 */
export const FieldHint: React.FC<FieldHintProps> = ({ error, hint, show = true, id }) => {
  if (error) {
    return (
      <p id={id} className="auth-error-text" aria-live="polite">
        {error}
      </p>
    );
  }
  if (!hint || !show) return null;
  return (
    <p id={id} className="mt-2 text-xs text-white/80">
      {hint}
    </p>
  );
};

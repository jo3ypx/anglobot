/**
 * src/components/dashboard/profile/settings/PasswordField.tsx
 *
 * Campo de password da secção "Mudar password": botão para mostrar ou
 * esconder o texto (`aria-pressed`) e mensagem de erro por baixo, ligada ao
 * campo (`aria-invalid`, `aria-describedby`).
 */
import React, { useId } from "react";
import { Eye, EyeOff } from "lucide-react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";

/** Props do `PasswordField`. */
interface PasswordFieldProps {
  /** Texto escrito no campo. */
  value: string;
  /** Chamado a cada alteração do texto. */
  onChange: (value: string) => void;
  /** true mostra o texto da password. */
  visible: boolean;
  /** Alterna entre mostrar e esconder o texto. */
  onToggleVisible: () => void;
  /** Texto de exemplo, usado também como nome acessível do campo. */
  placeholder: string;
  /** Valor do `autocomplete`, para o gestor de passwords do browser. */
  autoComplete: "current-password" | "new-password";
  /** Mensagem de erro do campo; com erro, a borda fica vermelha. */
  error?: string;
  /** Outro elemento que descreve o campo (a lista de requisitos da password). */
  describedBy?: string;
}

/**
 * Desenha o campo com o botão do olho à direita e, com erro, a mensagem por
 * baixo já ligada ao campo por `aria-describedby`.
 */
export const PasswordField: React.FC<PasswordFieldProps> = ({
  value,
  onChange,
  visible,
  onToggleVisible,
  placeholder,
  autoComplete,
  error,
  describedBy,
}) => {
  const { t } = useTranslation();
  /** Id da mensagem de erro, gerado para não colidir entre campos. */
  const errorId = useId();
  /** Ids que descrevem o campo: o erro e, quando existe, a lista de requisitos. */
  const described = [error ? errorId : "", describedBy ?? ""].filter(Boolean).join(" ") || undefined;
  return (
    <div>
      <div className="relative">
        <input
          type={visible ? "text" : "password"}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          aria-label={placeholder}
          aria-invalid={!!error}
          aria-describedby={described}
          autoComplete={autoComplete}
          className={`w-full px-5 py-4 pr-12 bg-white/5 border rounded-2xl text-white text-sm font-medium placeholder:text-white/80 placeholder:italic outline-none focus:bg-white/10 transition-all ${
            error
              ? "border-red-500/60 focus:border-red-500"
              : "border-white/40 focus:border-indigo-500/50"
          }`}
        />
        <button
          type="button"
          onClick={onToggleVisible}
          aria-label={visible ? t("hidePassword") : t("showPassword")}
          aria-pressed={visible}
          className="min-h-11 min-w-11 absolute right-4 top-1/2 -translate-y-1/2 text-white/80 hover:text-white transition-all"
        >
          {visible ? <EyeOff size={18} aria-hidden="true" /> : <Eye size={18} aria-hidden="true" />}
        </button>
      </div>
      {error && (
        <p id={errorId} role="alert" className="text-red-300 text-xs font-medium px-2 mt-1.5">
          {error}
        </p>
      )}
    </div>
  );
};

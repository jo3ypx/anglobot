/**
 * src/components/dashboard/profile/settings/SettingsErrorRow.tsx
 *
 * Linha de erro (ícone e mensagem a vermelho) dentro de uma secção das
 * definições do perfil. É anunciada ao aparecer (`role="alert"`) e, com `id`,
 * o campo a que se refere aponta para ela (`aria-describedby`).
 */
import React from "react";
import { AlertCircle } from "lucide-react";

/** O que a linha de erro precisa de receber. */
interface SettingsErrorRowProps {
  /** A mensagem já traduzida. */
  message: string;
  /** O `id` do parágrafo, para o campo lhe poder apontar com aria-describedby. */
  id?: string;
}

/**
 * Desenha a mensagem com um ícone à esquerda. O ícone fica `aria-hidden`
 * porque o `role="alert"` já faz o leitor de ecrã ler o texto quando a linha
 * aparece.
 */
export const SettingsErrorRow: React.FC<SettingsErrorRowProps> = ({ message, id }) => (
  <div role="alert" className="alert-row-danger">
    <AlertCircle size={16} className="text-red-300 shrink-0" aria-hidden="true" />
    <p id={id} className="text-red-300 text-xs font-medium">
      {message}
    </p>
  </div>
);

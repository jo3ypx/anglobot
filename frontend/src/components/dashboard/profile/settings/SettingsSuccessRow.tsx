/**
 * src/components/dashboard/profile/settings/SettingsSuccessRow.tsx
 *
 * Linha de sucesso (escudo e mensagem a verde) dentro de uma secção das
 * definições do perfil.
 */
import React from "react";
import { ShieldCheck } from "lucide-react";

/** O que a linha de sucesso precisa de receber. */
interface SettingsSuccessRowProps {
  /** A mensagem já traduzida. */
  message: string;
}

/**
 * Desenha a mensagem com um escudo à esquerda.
 *
 * `role="status"` e não `role="alert"`: o leitor de ecrã lê a confirmação
 * quando acaba o que está a ler, em vez de interromper. Sem papel nenhum, uma
 * operação sensível — a sessão terminada em todos os dispositivos, a
 * palavra-passe mudada — era confirmada só a quem vê o ecrã.
 */
export const SettingsSuccessRow: React.FC<SettingsSuccessRowProps> = ({ message }) => (
  <div role="status" className="flex items-center gap-3 p-4 rounded-2xl border border-emerald-500/20 bg-emerald-500/5">
    <ShieldCheck size={18} className="text-emerald-300 shrink-0" />
    <p className="text-emerald-300/80 text-xs font-medium leading-relaxed">
      {message}
    </p>
  </div>
);

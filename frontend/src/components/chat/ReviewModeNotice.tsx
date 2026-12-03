/**
 * src/components/chat/ReviewModeNotice.tsx
 *
 * Aviso do modo revisão: a conversa mostrada é a gravada e não pode ser
 * continuada.
 */
import React from "react";
import { AlertBanner } from "../common/AlertBanner";
import { useTranslation } from "../../hooks/i18n/useTranslation";

/**
 * A mesma faixa do aviso de actualizar a página
 * (components/common/AlertBanner.tsx), no tom neutro: aqui não há nada em
 * risco, só o estado do ecrã. Não recebe propriedades: quem decide se aparece
 * é o ecrã do chat, quando está a mostrar uma conversa gravada.
 */
export const ReviewModeNotice: React.FC = () => {
  const { t } = useTranslation();
  return (
    <div className="px-4 pt-3">
      <AlertBanner tone="neutral" message={t("reviewModeReadOnly")} />
    </div>
  );
};

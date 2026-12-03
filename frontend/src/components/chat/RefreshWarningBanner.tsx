/**
 * src/components/chat/RefreshWarningBanner.tsx
 *
 * Aviso, no topo da lição e do Progress Check, de que actualizar a página
 * perde o progresso. Pode ser fechado; volta a aparecer quando o chat é
 * montado de novo.
 */
import React, { useState } from "react";
import { AlertBanner } from "../common/AlertBanner";
import { useTranslation } from "../../hooks/i18n/useTranslation";

/**
 * A faixa de aviso da app (components/common/AlertBanner.tsx) no tom de
 * gravidade, com um botão de fechar. O estado de fechado vive no próprio
 * componente e não é guardado: desmontar e voltar a montar mostra-o outra vez.
 */
export const RefreshWarningBanner: React.FC = () => {
  const { t } = useTranslation();
  const [dismissed, setDismissed] = useState(false);

  if (dismissed) return null;

  return <AlertBanner tone="warning" message={t("refreshWarning")} onDismiss={() => setDismissed(true)} />;
};

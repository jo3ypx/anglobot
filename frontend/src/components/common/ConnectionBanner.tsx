/**
 * src/components/common/ConnectionBanner.tsx
 *
 * A faixa que diz que a app não está a chegar ao servidor, e que diz quando
 * voltou. Montada uma vez em App.tsx, por cima de qualquer página.
 *
 * Faixa e não modal: um modal tira ao aluno a possibilidade de reler o ecrã
 * enquanto espera, e não há nada que ele possa fazer na caixa que não possa
 * fazer com a faixa à vista. Fica presa no topo e não se pode fechar enquanto
 * a ligação não voltar — um aviso que se fecha com o problema por resolver
 * deixa o aluno outra vez em frente a botões que não respondem.
 *
 * Nada é reenviado quando a ligação volta (lib/connection.ts diz porquê). O
 * aviso de reposta desaparece sozinho, e é o aluno que volta a carregar.
 */
import React from "react";
import { AlertBanner } from "./AlertBanner";
import { useConnection } from "../../hooks/system/useConnection";
import { useTranslation } from "../../hooks/i18n/useTranslation";

/** Desenha a faixa quando a ligação está em baixo ou acabou de voltar. */
export const ConnectionBanner: React.FC = () => {
  const { state } = useConnection();
  const { t } = useTranslation();

  if (state === "online") return null;

  return (
    <div className="pointer-events-none fixed inset-x-0 top-0 z-[60] flex justify-center px-4 pt-4">
      <div className="pointer-events-auto w-full max-w-2xl">
        <AlertBanner
          message={state === "offline" ? t("connectionLost") : t("connectionBack")}
          tone={state === "offline" ? "warning" : "neutral"}
        />
      </div>
    </div>
  );
};

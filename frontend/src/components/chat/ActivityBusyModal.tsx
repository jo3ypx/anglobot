/**
 * src/components/chat/ActivityBusyModal.tsx
 *
 * O aviso de que a conta já tem uma actividade aberta noutro separador ou
 * noutro dispositivo, mostrado pelo cartão que tentou abrir outra.
 *
 * É o par do `ActivityGate`, que barra na rota: este barra antes de a página
 * sequer mudar, e por isso tem botão de fechar — o aluno fica onde estava. O
 * texto é o mesmo nos dois, para quem chega por um caminho ou pelo outro ler a
 * mesma coisa.
 */
import React from "react";
import { AlertModal } from "../common/AlertModal";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { ACTIVITY_NAME_KEY } from "./activityNames";
import type { ActivityKind } from "../../lib/activityLock";

/** Props do `ActivityBusyModal`. */
interface ActivityBusyModalProps {
  /** A actividade aberta noutro lado; null fecha o aviso. */
  busyWith: ActivityKind | null;
  /** Fecha o aviso. */
  onClose: () => void;
}

/** Desenha o aviso com o nome da actividade que está aberta. */
export const ActivityBusyModal: React.FC<ActivityBusyModalProps> = ({ busyWith, onClose }) => {
  const { t } = useTranslation();
  return (
    <AlertModal
      isOpen={busyWith !== null}
      onClose={onClose}
      title={t("activityBusyTitle")}
      body={t("activityBusyBody").replace(
        "{activity}",
        busyWith ? t(ACTIVITY_NAME_KEY[busyWith]) : "",
      )}
      labelledBy="activity-busy-title"
    />
  );
};

/**
 * src/components/dashboard/practice/word/SavedWordModals.tsx
 *
 * As palavras guardadas da Word of the Day, vistas no cartão *Guardados*: o
 * modal *Ver* (o mesmo WordEntry da página da palavra, com
 * *Conversar sobre ela* e *Retirar*) e a confirmação do *Retirar*
 * (DELETE /api/vocabulary/<id>/ — a palavra do dia não volta, por isso pede
 * confirmação).
 */
import React from "react";
import { MessageSquare, Trash2 } from "lucide-react";
import { Modal } from "../../../common/Modal";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import { WordEntry } from "./WordEntry";
import type { SavedWord } from "../../../../lib/savedWord";

/** Classes comuns aos botões destes modais. */
const actionClass =
  "flex min-h-11 items-center justify-center gap-2 rounded-2xl border px-5 py-3 text-sm font-black uppercase tracking-wider transition-colors active:scale-95 disabled:cursor-not-allowed disabled:opacity-60";

/**
 * Modal com a entrada completa de uma palavra guardada, mais os botões de
 * conversar sobre ela e de a retirar dos guardados.
 */
export const ViewSavedWordModal: React.FC<{
  /** Palavra a mostrar; null mantém o modal fechado. */
  word: SavedWord | null;
  /** Fecha o modal. */
  onClose: () => void;
  /** Pede a remoção da palavra (abre a confirmação). */
  onRemove: (word: SavedWord) => void;
  /** Abre o free talk sobre esta palavra. */
  onChat: (word: SavedWord) => void;
}> = ({ word, onClose, onRemove, onChat }) => {
  const { t } = useTranslation();
  return (
    <Modal isOpen={word !== null} onClose={onClose} closeOnOverlayClick labelledBy="saved-word-title" size="wide">
      {word && (
        <div className="space-y-6">
          <WordEntry
            titleId="saved-word-title"
            entry={{
              ...word.details,
              word: word.word,
              level: word.level,
              variant: word.variant,
              definitions: word.definitions,
              examples: word.examples,
            }}
          />
          <div className="flex flex-col gap-3 sm:flex-row">
            <button
              type="button"
              onClick={() => onChat(word)}
              className={`${actionClass} flex-1 border-indigo-400/40 bg-indigo-700 text-white hover:bg-indigo-800`}
            >
              <MessageSquare size={16} aria-hidden="true" />
              {t("talkAboutWord")}
            </button>
            <button
              type="button"
              onClick={() => onRemove(word)}
              className={`${actionClass} flex-1 border-red-400/40 bg-red-500/10 text-red-200 hover:bg-red-500/20`}
            >
              <Trash2 size={16} aria-hidden="true" />
              {t("removeWord")}
            </button>
            <button
              type="button"
              onClick={onClose}
              className={`${actionClass} flex-1 border-white/40 bg-white/10 text-white hover:bg-white/20`}
            >
              {t("close")}
            </button>
          </div>
        </div>
      )}
    </Modal>
  );
};

/** Confirmação antes de retirar uma palavra dos guardados. */
export const RemoveSavedWordModal: React.FC<{
  /** Palavra a retirar; null mantém o modal fechado. */
  word: SavedWord | null;
  /** O pedido de remoção está a decorrer; bloqueia os botões e o fecho. */
  busy: boolean;
  /** O último pedido falhou; mostra o aviso. */
  failed: boolean;
  /** Confirma a remoção. */
  onConfirm: () => void;
  /** Fecha sem remover. */
  onCancel: () => void;
}> = ({ word, busy, failed, onConfirm, onCancel }) => {
  const { t } = useTranslation();
  return (
    <Modal isOpen={word !== null} onClose={busy ? undefined : onCancel} labelledBy="remove-word-title" size="compact">
      <div className="centered-block-md">
        <div className="icon-badge-lg">
          <Trash2 size={26} className="text-red-200" aria-hidden="true" />
        </div>
        <h2 id="remove-word-title" className="section-title">
          {t("removeWordTitle")}
        </h2>
        <p className="muted-hint-text">
          {t("removeWordConfirm").split("{word}").map((part, index) => (
            <React.Fragment key={index}>
              {index > 0 && (
                <b lang="en" className="text-white">
                  {word?.word}
                </b>
              )}
              {part}
            </React.Fragment>
          ))}
        </p>
        {failed && (
          <p role="alert" className="text-sm font-bold text-red-200">
            {t("removeWordFailed")}
          </p>
        )}
        <div className="mt-2 flex w-full flex-col gap-3">
          <button type="button" onClick={onConfirm} disabled={busy} className="min-h-11 cta-btn-primary">
            {t("removeWord")}
          </button>
          <button type="button" onClick={onCancel} disabled={busy} className="min-h-11 cta-btn-secondary">
            {t("cancel")}
          </button>
        </div>
      </div>
    </Modal>
  );
};

/**
 * src/components/chat/NoticeRegion.tsx
 *
 * Região dos avisos do chat que não interrompem (lib/noticeStore.ts): fixa
 * junto ao topo do ecrã, por baixo dos modais, fora do texto dos exercícios.
 * Não tira o foco e os avisos só desaparecem quando o aluno os fecha ou
 * quando o problema se resolve. A região está sempre montada, com
 * role="status", para o leitor de ecrã anunciar os avisos novos sem
 * interromper o que está a ler.
 */
import React, { useSyncExternalStore } from "react";
import { AlertTriangle, X } from "lucide-react";
import { closeNotice, getNotices, subscribeNotices } from "../../lib/noticeStore";
import { useTranslation } from "../../hooks/i18n/useTranslation";

/**
 * Lê a lista de avisos directamente do armazém e volta a desenhar a cada
 * mudança. A região ocupa a largura toda mas não apanha o rato; só cada aviso
 * o apanha, para não tapar o que está por baixo. Cada aviso tem o ícone, o
 * texto traduzido pela sua chave e um botão de fechar.
 */
export const NoticeRegion: React.FC = () => {
  const { t } = useTranslation();
  const notices = useSyncExternalStore(subscribeNotices, getNotices);

  return (
    <div
      role="status"
      aria-live="polite"
      className="pointer-events-none fixed inset-x-0 top-4 z-[150] flex flex-col items-center gap-2 px-4"
    >
      {notices.map((notice) => (
        <div
          key={notice.id}
          className="pointer-events-auto flex w-full max-w-xl items-center gap-3 rounded-2xl border border-amber-300/60 bg-[rgba(10,14,26,0.92)] py-2 pl-4 pr-2 shadow-2xl backdrop-blur-xl"
        >
          <AlertTriangle size={18} aria-hidden="true" className="shrink-0 text-amber-300" />
          <p className="flex-1 text-base font-medium leading-snug text-white/90">{t(notice.messageKey)}</p>
          <button
            type="button"
            onClick={() => closeNotice(notice.id)}
            aria-label={t("close")}
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-white/40 text-white transition-colors hover:bg-white/10"
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>
      ))}
    </div>
  );
};

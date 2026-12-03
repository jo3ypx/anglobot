/**
 * src/components/chat/ChatEntryGate.tsx
 *
 * A porta de entrada de qualquer conversa: uma lição, um Progress Check, um
 * exame de nível, uma conversa livre ou uma aula de exercícios do Practice.
 * Decide **antes** de o ecrã existir, e por duas razões.
 *
 * A primeira é a moderação: com a conta bloqueada o servidor recusa todas as
 * conversas (403 `chat_blocked`), e abrir o ecrã para o aluno descobrir isso
 * ao escrever gasta-lhe o tempo e uma chamada ao modelo para a saudação.
 *
 * A segunda é o ferrolho de actividade: a mesma conta não corre duas
 * actividades ao mesmo tempo, em separadores ou em dispositivos diferentes,
 * porque as duas escrevem no mesmo progresso e a segunda grava por cima da
 * primeira.
 *
 * Envolve o `ChatInterface` em vez de viver lá dentro, e é de propósito:
 * barrado, o `ChatInterface` **não é montado de todo**, e por isso o
 * `useChatOpening` nunca corre. Um bloqueio por dentro teria de atravessar
 * todos os hooks antes de decidir, e a conversa já teria começado a abrir.
 *
 * A decisão é tomada à montagem, e não no \"I'm ready\": dois separadores
 * parados no ecrã da explicação ainda não criaram sessão nenhuma, e é esse o
 * caso que custa caro — o primeiro a começar o exame vê a tentativa cancelada
 * pelo guard de integridade assim que o aluno muda para o segundo separador, e
 * o exame tem sete dias de espera.
 *
 * Os cartões fazem a mesma pergunta antes de navegarem, para o aluno ser
 * barrado sem sair da página onde está. Esta porta é a que apanha quem entra
 * por um URL guardado, por um refresh ou por um caminho que não passe por um
 * cartão.
 */
import React, { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { RouteLoader } from "../common/RouteLoader";
import { ChatBlockedModal } from "./ChatBlockedModal";
import { useChatBlockGate } from "../../hooks/chat/useChatBlockGate";
import { useActivityLock } from "../../hooks/system/useActivityLock";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { ACTIVITY_NAME_KEY } from "./activityNames";
import type { ActivityKind } from "../../lib/activityLock";

/** Props do `ChatEntryGate`. */
interface ChatEntryGateProps {
  /** A actividade que esta rota abre. */
  activity: ActivityKind;
  /** O ecrã da actividade, montado só quando a porta deixa passar. */
  children: React.ReactNode;
}

/** Deixa passar, espera pela decisão, ou desenha o motivo da recusa. */
export const ChatEntryGate: React.FC<ChatEntryGateProps> = ({ activity, children }) => {
  const chatGate = useChatBlockGate();
  const { busyWith, decided: activityDecided } = useActivityLock(activity);
  const { t } = useTranslation();
  const navigate = useNavigate();

  // A moderação é lida uma vez à entrada. O `useChatBlockGate` só escreve o
  // `blocked` numa verificação explícita, e é essa que aqui se faz.
  const [moderationDecided, setModerationDecided] = useState(false);
  const asked = useRef(false);
  const { checkBeforeEntering } = chatGate;

  useEffect(() => {
    if (asked.current) return;
    asked.current = true;
    void checkBeforeEntering().finally(() => setModerationDecided(true));
  }, [checkBeforeEntering]);

  // Conta bloqueada: o aviso é o mesmo dos cartões, e fechá-lo sai da conversa
  // em vez de a revelar por trás.
  if (moderationDecided && chatGate.blocked) {
    return (
      <ChatBlockedModal
        isOpen
        blockedUntil={chatGate.blockedUntil}
        activity={activity}
        onClose={() => navigate("/dashboard/lessons")}
      />
    );
  }

  if (busyWith) {
    return (
      <div className="flex min-h-screen items-center justify-center p-6">
        <div
          role="alertdialog"
          aria-labelledby="activity-busy-title"
          className="w-full max-w-lg rounded-2xl border border-white/15 bg-white/5 p-8 text-center"
        >
          <h1 id="activity-busy-title" className="text-xl font-black text-white">
            {t("activityBusyTitle")}
          </h1>
          <p className="mt-4 text-white/80">
            {t("activityBusyBody").replace("{activity}", t(ACTIVITY_NAME_KEY[busyWith]))}
          </p>
          <button
            type="button"
            onClick={() => navigate("/dashboard/lessons")}
            className="mt-8 min-h-11 w-full rounded-[2rem] bg-indigo-700 p-5 text-xs font-black uppercase tracking-widest text-white transition-all hover:bg-indigo-800 active:scale-95"
          >
            {t("backToLessons")}
          </button>
        </div>
      </div>
    );
  }

  if (!moderationDecided || !activityDecided) return <RouteLoader />;

  return <>{children}</>;
};

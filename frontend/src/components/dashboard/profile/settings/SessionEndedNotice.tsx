/**
 * src/components/dashboard/profile/settings/SessionEndedNotice.tsx
 *
 * Mensagem mostrada depois de mudar a password, com o botão para sair
 * (PasswordSection.tsx é o único que a usa).
 *
 * A sessão já está cortada do lado do servidor quando esta linha aparece: o
 * change_password chama end_all_sessions e a view apaga o cookie
 * (services/account/password.py, views/account/auth.py). O botão limpa o
 * browser e leva à página de entrada; qualquer pedido que o ecrã faça
 * entretanto é recusado com session_ended.
 */
import React from "react";
import { SettingsSuccessRow } from "./SettingsSuccessRow";
import { useAuth } from "../../../../hooks/auth/useAuth";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";

/** O que o aviso precisa para se desenhar. */
interface SessionEndedNoticeProps {
  /** Texto de sucesso, já traduzido, mostrado por cima do botão. */
  message: string;
}

/**
 * Linha de sucesso mais um botão que chama o `logout` do contexto de
 * autenticação, para limpar o que ficou no browser.
 */
export const SessionEndedNotice: React.FC<SessionEndedNoticeProps> = ({ message }) => {
  const { t } = useTranslation();
  const { logout } = useAuth();
  return (
    <div className="flex flex-col gap-3">
      <SettingsSuccessRow message={message} />
      <button
        onClick={() => logout()}
        className="w-full py-3 bg-emerald-800 hover:bg-emerald-800 text-white font-black rounded-2xl uppercase text-xs tracking-widest active:scale-95 transition-all"
      >
        {t("logout")}
      </button>
    </div>
  );
};

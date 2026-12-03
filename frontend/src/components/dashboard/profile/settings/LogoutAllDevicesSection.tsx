/**
 * src/components/dashboard/profile/settings/LogoutAllDevicesSection.tsx
 *
 * Secção "Terminar sessão em todos os dispositivos" das definições do
 * perfil, com um passo de confirmação.
 */
import React from "react";
import { Loader2, LogOut } from "lucide-react";
import { SettingsSection } from "./SettingsSection";
import { SettingsErrorRow } from "./SettingsErrorRow";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import type { UseLogoutAllDevicesReturn } from "../../../../hooks/dashboard/profile/settings/useLogoutAllDevices";

/** Props da `LogoutAllDevicesSection`. */
interface LogoutAllDevicesSectionProps {
  /** Estado e acções do terminar sessão em todos (`useLogoutAllDevices`). */
  settings: UseLogoutAllDevicesReturn;
}

/**
 * Desenha o texto explicativo e o botão. Ao carregar, o botão dá lugar ao par
 * cancelar/confirmar; só a confirmação faz o pedido.
 */
export const LogoutAllDevicesSection: React.FC<LogoutAllDevicesSectionProps> = ({
  settings,
}) => {
  const { t } = useTranslation();
  return (
    <SettingsSection
      icon={<LogOut size={16} className="text-indigo-300" />}
      title={t("logoutAllDevices")}
      hint={t("logoutAllDevicesDesc")}
    >
      {settings.logoutAllError && (
        <SettingsErrorRow message={settings.logoutAllError} />
      )}
      {!settings.showLogoutAllConfirm ? (
        <button
          type="button"
          onClick={() => settings.setShowLogoutAllConfirm(true)}
          className="w-full py-4 bg-white/5 border border-white/40 text-white/80 font-black rounded-2xl uppercase text-xs tracking-[0.2em] hover:bg-white/10 hover:text-red-300 transition-all"
        >
          {t("logoutAllDevicesButton")}
        </button>
      ) : (
        <div className="flex gap-3">
          <button
            type="button"
            onClick={() => settings.setShowLogoutAllConfirm(false)}
            className="flex-1 py-4 bg-white/5 border border-white/40 text-white/80 font-bold rounded-2xl uppercase text-xs tracking-widest hover:bg-white/10 transition-all"
          >
            {t("cancel")}
          </button>
          <button
            type="button"
            onClick={settings.handleLogoutAllDevices}
            disabled={settings.isLoggingOutAll}
            className="flex-1 py-4 bg-red-800 text-white font-black rounded-2xl uppercase text-xs tracking-[0.2em] hover:bg-red-800 transition-all disabled:opacity-40 disabled:pointer-events-none flex items-center justify-center gap-2"
          >
            {settings.isLoggingOutAll ? (
              <Loader2 size={14} className="animate-spin" />
            ) : (
              t("confirmLogoutAllDevices")
            )}
          </button>
        </div>
      )}
    </SettingsSection>
  );
};

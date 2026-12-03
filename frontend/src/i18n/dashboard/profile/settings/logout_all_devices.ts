/**
 * src/i18n/dashboard/profile/settings/logout_all_devices.ts
 *
 * Secção "Terminar sessão em todos os dispositivos" das definições do perfil.
 */
import type { SupportedLanguage } from "../../../language";

/** Textos da secção de terminar sessão em todos os dispositivos. */
export const settingsLogoutAllDevicesTranslations: Record<string, Record<SupportedLanguage, string>> = {
  logoutAllDevices: {
    "en-GB": "Log out everywhere",
    "en-US": "Log out everywhere",
    "pt-PT": "Terminar sessão em todos os dispositivos",
    "pt-BR": "Encerrar sessão em todos os dispositivos",
    es: "Cerrar sesión en todos los dispositivos",
  },
  logoutAllDevicesDesc: {
    "en-GB": "Sign out of your account on every device, including this one. Useful if you think someone else has access to your account",
    "en-US": "Sign out of your account on every device, including this one. Useful if you think someone else has access to your account",
    "pt-PT": "Termina a sessão em todos os dispositivos, incluindo este. Útil se achares que outra pessoa tem acesso à tua conta",
    "pt-BR": "Encerre a sessão em todos os dispositivos, incluindo este. Isso é útil caso você ache que outra pessoa tenha acesso à sua conta",
    es: "Cierra sesión en tu cuenta en todos los dispositivos, incluido este. Esto resulta útil si crees que otra persona tiene acceso a tu cuenta",
  },
  logoutAllDevicesButton: {
    "en-GB": "Log out everywhere",
    "en-US": "Log out everywhere",
    "pt-PT": "Terminar todas as sessões",
    "pt-BR": "Encerrar todas as sessões",
    es: "Cerrar todas las sesiones",
  },
  confirmLogoutAllDevices: {
    "en-GB": "Yes, log out everywhere",
    "en-US": "Yes, log out everywhere",
    "pt-PT": "Sim, terminar todas as sessões",
    "pt-BR": "Sim, encerrar todas as sessões",
    es: "Sí, cerrar todas las sesiones",
  },
  logoutAllDevicesFailed: {
    "en-GB": "Could not log out other devices. Please try again",
    "en-US": "Could not log out other devices. Please try again",
    "pt-PT": "Não foi possível terminar a sessão noutros dispositivos. Por favor, tenta novamente",
    "pt-BR": "Não foi possível encerrar a sessão noutros dispositivos. Por favor, tente novamente",
    es: "No se ha podido cerrar la sesión en otros dispositivos. Por favor, inténtalo de nuevo",
  },
};

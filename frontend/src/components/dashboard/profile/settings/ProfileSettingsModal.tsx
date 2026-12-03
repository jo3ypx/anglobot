/**
 * src/components/dashboard/profile/settings/ProfileSettingsModal.tsx
 *
 * Modal de definições do perfil, em dez secções que se gravam sozinhas:
 * nome, nome de utilizador, língua da app, língua materna, voz do bot,
 * password, autenticação em dois passos, terminar sessão em todos os
 * dispositivos, exportar dados e apagar conta.
 *
 * Os hooks das secções são chamados aqui, fora do `Modal`, para o estado
 * sobreviver à animação de saída. O que ficou escrito e não foi gravado é
 * descartado ao fechar (`handleClose`): os campos do nome voltam aos valores
 * do perfil e os da password ficam vazios. As restantes secções gravam-se no
 * próprio clique e não têm nada por confirmar.
 */
import React, { useCallback } from "react";
import { Settings as SettingsIcon } from "lucide-react";
import { Modal } from "../../../common/Modal";
import { AlertModal } from "../../../common/AlertModal";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import type { UserProfile } from "../../../../hooks/dashboard/profile/profileTypes";
import { useNameSettings } from "../../../../hooks/dashboard/profile/settings/useNameSettings";
import { useUsernameSettings } from "../../../../hooks/dashboard/profile/settings/useUsernameSettings";
import { useLanguageSettings } from "../../../../hooks/dashboard/profile/settings/useLanguageSettings";
import { useVoiceSettings } from "../../../../hooks/dashboard/profile/settings/useVoiceSettings";
import { usePasswordChange } from "../../../../hooks/dashboard/profile/settings/usePasswordChange";
import { useTwoFactor } from "../../../../hooks/dashboard/profile/settings/useTwoFactor";
import { useLogoutAllDevices } from "../../../../hooks/dashboard/profile/settings/useLogoutAllDevices";
import { useDataExport } from "../../../../hooks/dashboard/profile/settings/useDataExport";
import { useAccountDeletion } from "../../../../hooks/dashboard/profile/settings/useAccountDeletion";
import { NameSection } from "./NameSection";
import { UsernameSection } from "./UsernameSection";
import { LanguageSection } from "./LanguageSection";
import {
  UI_LANGUAGE_IDS,
  NATIVE_LANGUAGE_IDS,
} from "../../../../lib/languageMeta";
import { VoiceSection } from "./VoiceSection";
import { PasswordSection } from "./PasswordSection";
import { TwoFactorSection } from "./TwoFactorSection";
import { LogoutAllDevicesSection } from "./LogoutAllDevicesSection";
import { ExportDataSection } from "./ExportDataSection";
import { DeleteAccountSection } from "./DeleteAccountSection";

/** Props do `ProfileSettingsModal`. */
interface ProfileSettingsModalProps {
  /** Modal visível. */
  isOpen: boolean;
  /** Fechar o modal. */
  onClose: () => void;
  /** Perfil actual; null enquanto ainda não carregou. */
  profile: UserProfile | null;
  /** Escreve o perfil de volta na página, depois de uma gravação. */
  setProfile: React.Dispatch<React.SetStateAction<UserProfile | null>>;
  /** Variante activa; decide as vozes e a bandeira do inglês. */
  activeVariant: "UK" | "US";
  /** Voz gravada para a variante activa. */
  currentVoice: string;
  /** Escreve a voz escolhida de volta na página. */
  setCurrentVoice: (voice: string) => void;
}

/**
 * Monta os hooks de cada definição e desenha as secções todas, umas a seguir
 * às outras, dentro do mesmo modal.
 */
export const ProfileSettingsModal: React.FC<ProfileSettingsModalProps> = ({
  isOpen,
  onClose,
  profile,
  setProfile,
  activeVariant,
  currentVoice,
  setCurrentVoice,
}) => {
  const { t } = useTranslation();

  const nameSettings = useNameSettings(profile, setProfile);
  const usernameSettings = useUsernameSettings(profile, setProfile);
  // Duas secções de língua, independentes: a da interface e a materna.
  const uiLanguageSettings = useLanguageSettings(profile, setProfile, "ui_language");
  const nativeLanguageSettings = useLanguageSettings(profile, setProfile, "native_language");
  const voiceSettings = useVoiceSettings(activeVariant, currentVoice, setCurrentVoice);
  const passwordChange = usePasswordChange();
  const twoFactor = useTwoFactor(
    () => setProfile((prev) => (prev ? { ...prev, two_factor_enabled: true } : prev)),
    () => setProfile((prev) => (prev ? { ...prev, two_factor_enabled: false } : prev)),
  );
  const logoutAllDevices = useLogoutAllDevices();
  const dataExport = useDataExport();
  const accountDeletion = useAccountDeletion();

  const { discardNameChanges } = nameSettings;
  const { discardUsernameChanges } = usernameSettings;
  const { discardPasswordChanges } = passwordChange;

  /** Fecha o modal deitando fora as edições que não chegaram a ser gravadas. */
  const handleClose = useCallback(() => {
    discardNameChanges();
    discardUsernameChanges();
    discardPasswordChanges();
    onClose();
  }, [discardNameChanges, discardUsernameChanges, discardPasswordChanges, onClose]);

  return (
    <>
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      labelledBy="profile-settings-modal-title"
      showCloseButton
    >
      {/* O cabeçalho é o dos modais de consulta: medalhão, título em
          `section-title` e o X do próprio Modal, para não haver dois feitios de
          botão de fechar na app. */}
      <div className="mb-8 flex items-center gap-4">
        <div className="resource-icon-badge-indigo">
          <SettingsIcon size={22} aria-hidden="true" />
        </div>
        <h2 id="profile-settings-modal-title" className="section-title">
          {t("settings")}
        </h2>
      </div>

      <div className="flex-1">
        <NameSection settings={nameSettings} />
        <UsernameSection settings={usernameSettings} />
        <LanguageSection
          settings={uiLanguageSettings}
          activeVariant={activeVariant}
          titleKey="uiLanguage"
          languageIds={UI_LANGUAGE_IDS}
          hintKey="uiLanguageHint"
        />
        <LanguageSection
          settings={nativeLanguageSettings}
          activeVariant={activeVariant}
          titleKey="nativeLanguageSetting"
          languageIds={NATIVE_LANGUAGE_IDS}
          hintKey="nativeLanguageHint"
        />
        <VoiceSection
          settings={voiceSettings}
          activeVariant={activeVariant}
          currentVoice={currentVoice}
        />
        <PasswordSection settings={passwordChange} />
        <TwoFactorSection
          twoFactor={twoFactor}
          twoFactorEnabled={profile?.two_factor_enabled ?? false}
        />
        <LogoutAllDevicesSection settings={logoutAllDevices} />
        <ExportDataSection settings={dataExport} />
        <DeleteAccountSection settings={accountDeletion} />
      </div>
    </Modal>
    {/* Alertas de sucesso do nome, do nome de utilizador, da língua e da voz:
        abrem ao gravar e fecham com o clique do utilizador. */}
    <AlertModal
      isOpen={nameSettings.nameSaved}
      onClose={() => nameSettings.setNameSaved(false)}
      title={t("nameSavedModalTitle")}
      body={t("nameSavedModalBody")}
      labelledBy="name-saved-modal-title"
      variant="success"
    />
    <AlertModal
      isOpen={usernameSettings.usernameSaved}
      onClose={() => usernameSettings.setUsernameSaved(false)}
      title={t("usernameSavedModalTitle")}
      body={t("usernameSavedModalBody")}
      labelledBy="username-saved-modal-title"
      variant="success"
    />
    <AlertModal
      isOpen={uiLanguageSettings.languageSaved || nativeLanguageSettings.languageSaved}
      onClose={() => {
        uiLanguageSettings.setLanguageSaved(false);
        nativeLanguageSettings.setLanguageSaved(false);
      }}
      title={t("languageSavedModalTitle")}
      body={t("languageSavedModalBody")}
      labelledBy="language-saved-modal-title"
      variant="success"
    />
    {/* Alerta de erro quando o nome, a língua ou a voz não foram gravados. */}
    <AlertModal
      isOpen={
        nameSettings.nameSaveFailed ||
        uiLanguageSettings.languageSaveFailed ||
        nativeLanguageSettings.languageSaveFailed ||
        voiceSettings.voiceSaveFailed
      }
      onClose={() => {
        nameSettings.setNameSaveFailed(false);
        uiLanguageSettings.setLanguageSaveFailed(false);
        nativeLanguageSettings.setLanguageSaveFailed(false);
        voiceSettings.setVoiceSaveFailed(false);
      }}
      title={t("saveFailedModalTitle")}
      body={t("saveFailedModalBody")}
      labelledBy="settings-save-failed-modal-title"
    />
    <AlertModal
      isOpen={voiceSettings.voiceSaved}
      onClose={() => voiceSettings.setVoiceSaved(false)}
      title={t("voiceSavedModalTitle")}
      body={t("voiceSavedModalBody")}
      labelledBy="voice-saved-modal-title"
      variant="success"
    />
    </>
  );
};

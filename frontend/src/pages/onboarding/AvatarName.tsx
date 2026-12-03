/**
 * src/pages/onboarding/AvatarName.tsx
 *
 * O passo do onboarding onde o aluno escolhe a fotografia, o nome, o apelido e
 * o nome de utilizador. O estado e as validações estão em
 * hooks/onboarding/useAvatarNameForm.ts; os requisitos do nome de utilizador
 * são desenhados pelo FieldRequirements e vêm de lib/passwordRules.ts.
 */
import React from "react";
import { Camera, Plus, ChevronLeft, Check, X, Loader2 } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useOnboarding } from "@/hooks/onboarding/useOnboarding";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { useAvatarNameForm } from "../../hooks/onboarding/useAvatarNameForm";
import { useConnection } from "../../hooks/system/useConnection";
import { FieldRequirements } from "../../components/common/FieldRequirements";
import { USERNAME_MAX_LENGTH, usernameRequirements } from "../../lib/passwordRules";

/* ─── COMPONENTE ───────────────────────────────────────────────────────────── */

/** O passo da fotografia, do nome, do apelido e do nome de utilizador. */
const AvatarName: React.FC = () => {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const {
    setFirstName: setCtxFirstName,
    setLastName: setCtxLastName,
    setUsername: setCtxUsername,
    setAvatar,
    resetStep,
  } = useOnboarding();

  /* ─── LÓGICA DO FORMULÁRIO — extraída para useAvatarNameForm.ts ─────────── */
  const {
    firstName,
    lastName,
    username,
    usernameStatus,
    usernameError,
    avatarPreview,
    avatarError,
    isUploadingAvatar,
    fileInputRef,
    canContinue,
    setFirstName,
    setLastName,
    handleUsernameChange,
    handleAvatarChange,
    handleContinue,
  } = useAvatarNameForm();

  // Este passo é o único da configuração inicial que precisa do servidor
  // para avançar: confirma o nome de utilizador e envia a fotografia. Os
  // outros escrevem as escolhas no browser e navegam, e continuam a
  // funcionar sem rede. Sem ligação, o botão diz porque não avança, em vez
  // de ficar activo e não responder.
  const { offline } = useConnection();

  const handleAvatarKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInputRef.current?.click();
    }
  };

  const onContinueClick = () => {
    void handleContinue(setCtxFirstName, setCtxLastName, setCtxUsername, setAvatar);
  };

  const hasAvatar = !!avatarPreview;

  /* ─── DESENHO ───────────────────────────────────────────────────────────── */
  return (
    <div className="relative w-full max-w-5xl mx-auto flex items-center justify-center min-h-[60vh] gap-12 px-4">
      <button
        onClick={() => {
          resetStep("native-language");
          navigate("/onboarding/native-language", { replace: true });
        }}
        aria-label={t("goBack")}
        className="min-h-11 min-w-11 onboarding-back-btn"
      >
        <ChevronLeft size={48} strokeWidth={1.5} aria-hidden="true" />
      </button>

      <div className="flex-1 max-w-2xl space-y-10 animate-in fade-in zoom-in duration-700">
        <div className="text-center">
          <h1 className="onboarding-title">
            {t("niceToMeetYou")}
          </h1>
          <h2 className="text-white/80 text-2xl font-medium italic">
            {t("letsKnowEachOther")}
          </h2>
        </div>

        <div className="space-y-8">
          {/* ── AVATAR ──────────────────────────────────────────────────── */}
          <div className="flex flex-col items-center gap-4">
            <label
              htmlFor="avatar-upload"
              className="text-xs font-black uppercase tracking-[0.3em] text-indigo-200"
            >
              {t("yourPhoto")} <span className="text-red-300">*</span>
            </label>
            <div
              role="button"
              tabIndex={0}
              aria-label={t("yourPhoto")}
              aria-invalid={avatarError ? true : undefined}
              aria-describedby="avatar-message"
              className="relative group cursor-pointer focus:outline-none focus-visible:ring-4 focus-visible:ring-indigo-500/40 rounded-full"
              onClick={() => fileInputRef.current?.click()}
              onKeyDown={handleAvatarKeyDown}
            >
              <div className="w-36 h-36 rounded-full border-2 border-dashed border-white/20 bg-white/[0.02] flex items-center justify-center group-hover:border-indigo-500/50 group-hover:bg-indigo-500/5 transition-all duration-500 overflow-hidden">
                {avatarPreview ? (
                  <img
                    src={avatarPreview}
                    alt={t("yourPhoto")}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <Camera
                    size={40}
                    className="text-white/80 group-hover:text-indigo-300 transition-colors"
                    aria-hidden="true"
                  />
                )}
              </div>
              <div className="absolute bottom-1 right-1 w-10 h-10 bg-indigo-600 rounded-full flex items-center justify-center border-4 border-[#0a0a0a] shadow-lg group-hover:scale-110 group-hover:bg-indigo-500 transition-all">
                <Plus size={20} className="text-white" aria-hidden="true" />
              </div>
            </div>
            <input
              ref={fileInputRef}
              id="avatar-upload"
              type="file"
              accept="image/*"
              className="sr-only"
              onChange={handleAvatarChange}
            />
            {/* A linha de erro substitui a dica, como nos campos do
                formulário: diz o motivo da recusa — tipo, tamanho, ficheiro
                ilegível ou envio falhado — em vez de um aviso genérico. */}
            <p
              id="avatar-message"
              role={avatarError ? "alert" : undefined}
              className={`text-sm text-center empty:hidden ${
                avatarError ? "font-bold text-red-300" : "text-white/80"
              }`}
            >
              {avatarError ? t(avatarError) : !hasAvatar ? t("photoHelps") : ""}
            </p>
          </div>

          {/* ── FIRST + LAST NAME ────────────────────────────────────────── */}
          <div className="flex flex-col gap-3">
            <span
              id="name-group-label"
              className="text-xs font-black uppercase tracking-[0.3em] text-indigo-200 ml-2"
            >
              {t("yourName")} <span className="text-red-300">*</span>
              <span className="text-white/80 font-normal normal-case tracking-normal ml-2 text-xs">
                ({t("lastNameOptional")})
              </span>
            </span>
            <div className="flex gap-4">
              <input
                type="text"
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                placeholder={t("firstName")}
                aria-label={t("firstName")}
                className="flex-1 p-6 bg-white/[0.03] backdrop-blur-md border border-white/40 rounded-[2rem] text-xl text-white placeholder:text-white/80 placeholder:italic focus:outline-none focus:border-indigo-500/40 transition-all shadow-inner"
              />
              <input
                type="text"
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                placeholder={`${t("lastName")} (${t("optional")})`}
                aria-label={`${t("lastName")} (${t("optional")})`}
                className="flex-1 p-6 bg-white/[0.03] backdrop-blur-md border border-white/40 rounded-[2rem] text-xl text-white placeholder:text-white/80 placeholder:italic focus:outline-none focus:border-indigo-500/40 transition-all shadow-inner"
              />
            </div>
          </div>

          {/* ── USERNAME ─────────────────────────────────────────────────── */}
          {/* Username, com verificação de disponibilidade. */}
          <div className="flex flex-col gap-3">
            <span
              id="username-group-label"
              className="text-xs font-black uppercase tracking-[0.3em] text-indigo-200 ml-2"
            >
              {t("username")} <span className="text-red-300">*</span>
            </span>
            <div className="relative">
              {/* z-10: o input tem backdrop-blur e, por baixo dele, o "@"
                  aparecia como uma mancha branca desfocada. */}
              <span
                className="pointer-events-none absolute left-6 top-1/2 z-10 -translate-y-1/2 select-none text-lg font-bold text-white/80"
                aria-hidden="true"
              >
                @
              </span>
              <input
                type="text"
                value={username}
                onChange={(e) => handleUsernameChange(e.target.value)}
                placeholder={t("usernamePlaceholderExample")}
                aria-label={t("username")}
                aria-describedby="username-status username-rules"
                aria-invalid={usernameStatus === "taken" || usernameStatus === "invalid"}
                maxLength={USERNAME_MAX_LENGTH}
                className={`w-full pl-10 pr-14 py-6 bg-white/[0.03] backdrop-blur-md border rounded-[2rem] text-xl text-white placeholder:text-white/80 placeholder:italic focus:outline-none transition-all shadow-inner ${
                  usernameStatus === "available"
                    ? "border-emerald-500/40 focus:border-emerald-500/60"
                    : usernameStatus === "taken" || usernameStatus === "invalid"
                      ? "border-red-500/40 focus:border-red-500/60"
                      : "border-white/40 focus:border-indigo-500/40"
                }`}
              />
              <div className="absolute right-6 top-1/2 -translate-y-1/2">
                {usernameStatus === "checking" && (
                  <Loader2 size={16} className="animate-spin text-white/80" aria-hidden="true" />
                )}
                {usernameStatus === "available" && (
                  <Check size={16} className="text-emerald-300" aria-hidden="true" />
                )}
                {(usernameStatus === "taken" || usernameStatus === "invalid") && (
                  <X size={16} className="text-red-300" aria-hidden="true" />
                )}
              </div>
            </div>
            {/* O resultado da verificação: uma região viva ligada ao campo
                (a verificar, disponível, ocupado ou inválido). */}
            <p
              id="username-status"
              aria-live="polite"
              className={`text-sm empty:hidden ${usernameStatus === "available" ? "text-emerald-300" : usernameStatus === "checking" ? "text-white/80" : "text-red-300"}`}
            >
              {usernameStatus === "checking"
                ? t("usernameChecking")
                : usernameStatus === "available"
                  ? `@${username.toLowerCase()} ${t("usernameAvailable")}`
                  : usernameStatus === "taken" || usernameStatus === "invalid"
                    ? usernameError
                    : ""}
            </p>
            {/* Regras do username enquanto o campo está em uso; saem quando
                estão cumpridas (components/common/FieldRequirements.tsx). */}
            <FieldRequirements
              rules={usernameRequirements(username)}
              show={usernameStatus !== "available"}
              id="username-rules"
            />
          </div>

          {/* ── CONTINUE ─────────────────────────────────────────────────── */}
          <button
            onClick={onContinueClick}
            disabled={!canContinue || offline}
            className="min-h-11 min-w-11 w-full p-8 bg-indigo-700 hover:bg-indigo-800 disabled:bg-white/5 disabled:text-white/80 disabled:cursor-not-allowed text-white text-xs font-black uppercase tracking-widest rounded-[2rem] transition-all active:scale-95"
          >
            {offline
              ? t("offlineActionBlocked")
              : isUploadingAvatar
                ? t("saving")
                : t("continueJourney")}
          </button>
        </div>
      </div>

      <div className="onboarding-back-btn-spacer" />
    </div>
  );
};

export default AvatarName;

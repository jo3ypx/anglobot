/**
 * src/components/dashboard/Sidebar.tsx
 *
 * Barra lateral do dashboard: navegação, troca de variante do inglês
 * (VariantSwitchModal), avatar e nome do utilizador, reporte de problemas
 * e logout.
 */
import React, { useCallback, useRef, useState, useSyncExternalStore } from "react";
import {
  GraduationCap,
  MessageCircle,
  User,
  LogOut,
  Check,
  X,
  AlertTriangle,
} from "lucide-react";
import logo from "../../assets/logo.png";
import { useAuth } from "@/hooks/auth/useAuth";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { useSidebarData } from "../../hooks/dashboard/sidebar/useSidebarData";
import { useVariantSwitch } from "../../hooks/dashboard/sidebar/useVariantSwitch";
import { useBugReport } from "../../hooks/dashboard/sidebar/useBugReport";
import type { EnglishVariant } from "../../hooks/dashboard/sidebar/sidebarTypes";
import { VariantSwitchModal } from "./sidebar/VariantSwitchModal";
import { LogoutModal } from "./sidebar/LogoutModal";
import { BugReportModal } from "./sidebar/BugReportModal";
import { MODAL_LOADING_DURATION } from "../common/Modal";
import { UserAvatar } from "../common/UserAvatar";
import { FlagIcon } from "../common/FlagIcon";
import { ENGLISH_META_BY_VARIANT } from "../../lib/languageMeta";
import { useDialogFocus } from "../../hooks/ui/useDialogFocus";

/** Props da `Sidebar`. */
interface SidebarProps {
  /** Separador do dashboard em que o aluno está. */
  activeTab: string;
  /** Muda de separador. */
  setActiveTab: (tab: string) => void;
  /** Barra lateral aberta; só conta em ecrã pequeno. */
  isSidebarOpen: boolean;
  /** Abre ou fecha a barra lateral. */
  setSidebarOpen: (isOpen: boolean) => void;
}

// Ecrã pequeno: a barra lateral fica escondida atrás do botão de menu (o
// breakpoint lg do Tailwind, 1024 px).
const SMALL_SCREEN = "(max-width: 1023px)";
/**
 * Liga `onChange` às mudanças do breakpoint e devolve a função que o desliga.
 * Sem `matchMedia` não subscreve nada.
 */
function subscribeSmallScreen(onChange: () => void) {
  if (typeof window === "undefined" || !window.matchMedia) return () => {};
  const query = window.matchMedia(SMALL_SCREEN);
  query.addEventListener?.("change", onChange);
  return () => query.removeEventListener?.("change", onChange);
}
/** O ecrã está abaixo do breakpoint; false fora do browser. */
const isSmallScreen = () => typeof window !== "undefined" && !!window.matchMedia?.(SMALL_SCREEN).matches;

/**
 * Desenha o logótipo, os separadores, o bloco do aluno com a variante e a
 * saída. Em ecrã grande fica sempre à vista; em ecrã pequeno é uma gaveta que
 * se comporta como diálogo.
 */
const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  setActiveTab,
  isSidebarOpen,
  setSidebarOpen,
}) => {
  const { logout } = useAuth();
  const { t } = useTranslation();

  // Em ecrã pequeno, aberta, a barra lateral é um diálogo: o foco
  // entra, fica preso, Esc fecha e volta ao botão de menu; fechada, sai da
  // ordem do Tab (inert), porque está fora do ecrã.
  const small = useSyncExternalStore(subscribeSmallScreen, isSmallScreen, () => false);
  const asideRef = useRef<HTMLElement>(null);
  const closeSidebar = useCallback(() => setSidebarOpen(false), [setSidebarOpen]);
  const menuButton = useCallback(() => document.getElementById("sidebar-menu-button"), []);
  useDialogFocus(asideRef, small && isSidebarOpen, closeSidebar, menuButton);

  const [userMeta, setUserMeta] = useState({
    first_name: "",
    last_name: "",
    username: "",
    avatar: null as string | null,
  });
  const [activeVariant, setActiveVariant] = useState<EnglishVariant>("UK");
  const [variantStates, setVariantStates] = useState<
    Record<EnglishVariant, { initialized: boolean; bot_voice: string }>
  >({
    UK: { initialized: false, bot_voice: "" },
    US: { initialized: false, bot_voice: "" },
  });
  const [showLogoutModal, setShowLogoutModal] = useState(false);
  const [logoutLoading, setLogoutLoading] = useState(false);

  const bugReport = useBugReport();

  useSidebarData(setActiveVariant, setVariantStates, setUserMeta);

  const {
    modalStep,
    switchFailed,
    pendingVariant,
    selectedVoice,
    playingId,
    setSelectedVoice,
    handleVariantClick,
    applySwitch,
    playPreview,
    closeModal,
  } = useVariantSwitch(
    activeVariant,
    variantStates,
    setActiveVariant,
    setVariantStates,
  );

  const handleConfirmLogout = async () => {
    setLogoutLoading(true);
    setTimeout(async () => {
      await logout();
    }, MODAL_LOADING_DURATION);
  };

  const fullName = [userMeta.first_name, userMeta.last_name]
    .filter(Boolean)
    .join(" ");

  const menuItems = [
    { id: "lessons", icon: <GraduationCap size={22} />, label: t("lessons") },
    { id: "practice", icon: <MessageCircle size={22} />, label: t("practice") },
    { id: "profile", icon: <User size={22} />, label: t("profile") },
  ];

  return (
    <>
      <aside
        ref={asideRef}
        tabIndex={-1}
        inert={small && !isSidebarOpen}
        {...(small && isSidebarOpen ? { role: "dialog", "aria-modal": true, "aria-label": t("mainMenu") } : {})}
        className={`fixed inset-y-0 left-0 z-50 w-72 transition-transform duration-300 ease-in-out lg:relative lg:translate-x-0 ${
          isSidebarOpen ? "translate-x-0" : "-translate-x-full"
        } shrink-0`}
      >
        <div className="h-full flex flex-col bg-white/10 backdrop-blur-3xl border-r border-white/10 shadow-2xl relative">
          {/* Fora da camada que faz scroll, para continuar no sítio quando o
              menu é percorrido. O `flex` centra o ✕ nos 44 px do alvo de
              toque, que o padding sozinho não faz. */}
          <button
            onClick={() => setSidebarOpen(false)}
            aria-label={t("closeMenu")}
            className="min-h-11 min-w-11 lg:hidden absolute top-4 right-4 z-10 flex items-center justify-center p-2 text-white/80 hover:text-white bg-white/5 rounded-lg border border-white/40"
          >
            <X size={18} />
          </button>

          {/* O menu percorre-se quando não cabe: sem isto, num ecrã baixo o
              fim da barra — a fotografia, o nome e o botão de sair — ficava
              fora do alcance. */}
          <div className="custom-scrollbar flex min-h-0 flex-1 flex-col overflow-y-auto p-8">
          <div className="flex items-center justify-center mb-10 mt-4">
            <button
              type="button"
              onClick={() => setActiveTab("lessons")}
              aria-label={t("goToLessons")}
              className="min-h-11 min-w-11 flex items-center justify-center rounded-xl"
            >
              <img src={logo} alt="AngloBot" className="max-h-16" />
            </button>
          </div>

          <nav className="flex-1 space-y-2 flex flex-col">
            {menuItems.map((item) => (
              <button
                key={item.id}
                onClick={() => {
                  setActiveTab(item.id);
                  setSidebarOpen(false);
                }}
                aria-current={activeTab === item.id ? "page" : undefined}
                className={`w-full flex items-center gap-4 p-4 rounded-xl font-bold text-lg transition-all ${
                  activeTab === item.id
                    ? "bg-indigo-500/25 text-white shadow-lg border border-indigo-400/40"
                    : "text-white/90 hover:bg-white/5 hover:text-white"
                }`}
              >
                {item.icon} <span>{item.label}</span>
              </button>
            ))}

            <div className="mt-8 pt-6 border-t border-white/5">
              <span className="px-4 text-xs font-black text-white/85 uppercase tracking-[0.2em] block mb-4 italic">
                {t("englishVariantLabel")}
              </span>
              <div className="flex justify-around bg-black/20 p-2 rounded-2xl border border-white/5">
                {(["UK", "US"] as EnglishVariant[]).map((v) => {
                  const isActive = activeVariant === v;
                  const isStarted = variantStates[v].initialized;
                  const variantName = t(v === "UK" ? "variantNameUK" : "variantNameUS");
                  // O nome diz a variante e o estado.
                  const variantTitle = isActive
                    ? `${variantName} — ${t("variantActive")}`
                    : isStarted
                      ? `${variantName} — ${t("variantStarted")}`
                      : t(v === "UK" ? "startBritishEnglish" : "startAmericanEnglish");
                  return (
                    <button
                      key={v}
                      onClick={() => handleVariantClick(v)}
                      aria-label={variantTitle}
                      aria-pressed={isActive}
                      className={`min-h-11 min-w-11 relative p-2 rounded-xl transition-all ${
                        isActive
                          ? "bg-indigo-500 shadow-lg scale-105"
                          : "opacity-40 grayscale hover:grayscale-0 hover:opacity-100"
                      }`}
                      title={variantTitle}
                    >
                      <FlagIcon countryCode={ENGLISH_META_BY_VARIANT[v].countryCode} size={32} className="rounded-sm shadow-none" />
                      {isActive && (
                        <div className="absolute -top-1 -right-1 bg-white text-indigo-700 rounded-full p-0.5 shadow-md">
                          <Check size={8} strokeWidth={4} />
                        </div>
                      )}
                      {!isActive && isStarted && (
                        <div className="absolute -top-1 -right-1 w-2.5 h-2.5 bg-emerald-400 rounded-full border border-black" />
                      )}
                    </button>
                  );
                })}
              </div>
            </div>
          </nav>

          <div className="pt-6 border-t border-white/10 flex flex-col items-center gap-5">
            <div className="flex flex-col items-center gap-3">
              <div className="w-20 h-20 rounded-full border-2 border-indigo-500/50 overflow-hidden shadow-xl shrink-0">
                <UserAvatar
                  src={userMeta.avatar}
                  firstName={userMeta.first_name}
                  lastName={userMeta.last_name}
                  username={userMeta.username}
                  alt={t("avatarAlt")}
                  initialsClassName="text-2xl"
                />
              </div>
              <div className="flex flex-col items-center text-center gap-0.5">
                <span className="text-white font-black text-base uppercase tracking-tight leading-tight">
                  {fullName || t("studentFallbackName")}
                </span>
                {userMeta.username && (
                  <span className="text-indigo-200 text-xs font-bold tracking-widest bg-indigo-950/40 border border-indigo-400/20 rounded-full px-2.5 py-0.5">
                    @{userMeta.username}
                  </span>
                )}
              </div>
            </div>
            <button
              onClick={() => setShowLogoutModal(true)}
              className="min-h-11 min-w-11 flex items-center justify-center gap-2 px-6 py-2 rounded-full text-red-200 border border-red-400/20 font-bold text-xs uppercase hover:bg-red-500/10 transition-all"
            >
              <LogOut size={14} /> <span>{t("logout")}</span>
            </button>
            <button
              onClick={bugReport.openBugReportModal}
              className="min-h-11 min-w-11 flex items-center justify-center gap-2 px-6 py-2 rounded-full text-white/80 border border-white/40 font-bold text-xs uppercase hover:bg-white/5 hover:text-white transition-all"
            >
              <AlertTriangle size={14} /> <span>{t("reportProblem")}</span>
            </button>
          </div>
          </div>
        </div>
      </aside>

      {/* ── Modal de troca de variante / voz ──────────────────────────────── */}
      <VariantSwitchModal
        modalStep={modalStep}
        switchFailed={switchFailed}
        pendingVariant={pendingVariant}
        selectedVoice={selectedVoice}
        playingId={playingId}
        setSelectedVoice={setSelectedVoice}
        applySwitch={applySwitch}
        playPreview={playPreview}
        closeModal={closeModal}
      />

      {isSidebarOpen && (
        <div
          className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* ── Modal de logout ────────────────────────────────────────────────── */}
      <LogoutModal
        isOpen={showLogoutModal}
        loading={logoutLoading}
        onConfirm={handleConfirmLogout}
        onCancel={() => setShowLogoutModal(false)}
      />

      {/* ── Modal de report a problem ──────────────────────────────────────── */}
      <BugReportModal {...bugReport} />
    </>
  );
};

export default Sidebar;

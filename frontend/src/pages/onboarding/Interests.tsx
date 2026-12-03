/**
 * src/pages/onboarding/Interests.tsx
 *
 * Último passo do onboarding: escolha de interesses e modal de entrada no
 * teste de nivelamento.
 */
import { API_BASE_URL } from "../../lib/api";
import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Modal } from "../../components/common/Modal";
import { useOnboarding } from "@/hooks/onboarding/useOnboarding";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import {
  ChevronLeft,
  Check,
  Book,
  Clapperboard,
  Dog,
  Plane,
  Utensils,
  Music,
  Gamepad2,
  Code,
  MessageSquareText,
  Loader2,
} from "lucide-react";
import { interestLabel } from "../../lib/interestLabels";
import { interestsMissingText } from "../../lib/interestsRule";

/* ─── MAPA DE ÍCONES ─────────────────────────────────────────────────────────── */
// Componente Lucide de cada nome de ícone vindo do backend.
const ICON_MAP: Record<
  string,
  React.FC<{ size?: number; className?: string }>
> = {
  Book,
  Clapperboard,
  Dog,
  Plane,
  Utensils,
  Music,
  Gamepad2,
  Code,
};

// Um interesse do catálogo (GET /api/interests/), ou da lista local de reserva.
interface InterestOption {
  /** Identificador do interesse, que é o que é gravado no perfil. */
  slug: string;
  /** Nome mostrado no botão. */
  label: string;
  /** Nome do ícone no mapa de ícones desta página. */
  icon: string;
}

/** O passo dos interesses: pede o catálogo e guarda os que o aluno escolher. */
const Interests: React.FC = () => {
  const navigate = useNavigate();
  const { data, setInterests, resetStep } = useOnboarding();
  const { t } = useTranslation();

  const [topics, setTopics] = useState<InterestOption[]>([]);
  const [topicsLoading, setTopicsLoading] = useState(true);
  const [selected, setSelected] = useState<string[]>([]);
  const [showModal, setShowModal] = useState(false);
  const [isRedirecting, setIsRedirecting] = useState(false);
  // O browser recusou guardar o snapshot do onboarding: sem ele o
  // PlacementGuard não deixa entrar no teste, por isso mostra-se a razão em
  // vez de navegar.
  const [storageBlocked, setStorageBlocked] = useState(false);

  // Interesses do catálogo (GET /api/interests/), pedidos ao montar.
  useEffect(() => {
    const fetchInterests = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/interests/`);
        if (!res.ok) throw new Error();
        const data: InterestOption[] = await res.json();
        setTopics(data);
      } catch {
        // Sem resposta da API, usa a lista local com os mesmos slugs.
        setTopics([
          { slug: "books", label: "Books", icon: "Book" },
          {
            slug: "entertainment",
            label: "Entertainment",
            icon: "Clapperboard",
          },
          { slug: "animals", label: "Animals", icon: "Dog" },
          { slug: "travels", label: "Travels", icon: "Plane" },
          { slug: "food", label: "Food", icon: "Utensils" },
          { slug: "music", label: "Music", icon: "Music" },
          { slug: "gaming", label: "Gaming", icon: "Gamepad2" },
          { slug: "tech", label: "Technology", icon: "Code" },
        ]);
      } finally {
        setTopicsLoading(false);
      }
    };
    fetchInterests();
  }, []);

  const toggleTopic = (slug: string) => {
    setSelected((prev) =>
      prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug],
    );
  };

  const handleConfirmAssessment = () => {
    setStorageBlocked(false);
    setInterests(selected);

    // Guarda as escolhas dos cinco passos: a página do placement é montada
    // fora do OnboardingProvider e o useOnboardingCompletion lê-as daqui no
    // fim do teste. O PlacementGuard (App.tsx) exige esta chave para deixar
    // entrar, por isso sem ela não se avança — navegar na mesma devolvia o
    // aluno ao primeiro passo, sem explicação e sem saída. Confirma-se a
    // escrita relendo a chave: um setItem pode falhar em silêncio.
    let guardado: boolean;
    try {
      sessionStorage.setItem(
        "anglobot_onboarding",
        JSON.stringify({
          variant: data.variant ?? "UK",
          nativeLanguage: data.nativeLanguage ?? null,
          // A resposta ao modal do primeiro passo. Sem ela, a gravação
          // final não sabe distinguir "a minha língua é o português" de
          // "quero a aplicação em português", que são duas escolhas.
          useNativeUI: data.useNativeUI === true,
          interests: selected,
          botVoice: data.botVoice ?? null,
          firstName: data.firstName ?? "",
          lastName: data.lastName ?? "",
          username: data.username ?? "",
        }),
      );
      guardado = sessionStorage.getItem("anglobot_onboarding") !== null;
    } catch {
      guardado = false;
    }

    if (!guardado) {
      setStorageBlocked(true);
      return;
    }

    setIsRedirecting(true);
    setTimeout(() => {
      setIsRedirecting(false);
      setShowModal(false);
      navigate("/onboarding/placement", { replace: true });
    }, 1800);
  };

  return (
    <>
      <Modal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        loading={isRedirecting}
        loadingTitle={t("enteringAssessment")}
        loadingSubtitle={t("preparingEnvironment")}
        labelledBy="interests-modal-title"
      >
        <div className="relative z-10 flex flex-col items-center gap-6 text-center">
          <div className="w-16 h-16 bg-indigo-500/20 rounded-[2rem] flex items-center justify-center border border-indigo-500/30">
            <MessageSquareText
              size={32}
              className="text-indigo-300"
              aria-hidden="true"
            />
          </div>
          <h2
            id="interests-modal-title"
            className="section-title"
          >
            {t("languageAssessment")}
          </h2>
          <ul className="text-left space-y-3 w-full">
            <li className="onboarding-bullet-line">
              <span
                className="text-indigo-300 mt-0.5 shrink-0"
                aria-hidden="true"
              >
                •
              </span>
              {t("assessmentPoint1")}
            </li>
            <li className="onboarding-bullet-line">
              <span
                className="text-indigo-300 mt-0.5 shrink-0"
                aria-hidden="true"
              >
                •
              </span>
              {t("assessmentPoint2")}
            </li>
            <li className="onboarding-bullet-line">
              <span
                className="text-indigo-300 mt-0.5 shrink-0"
                aria-hidden="true"
              >
                •
              </span>
              {t("assessmentPoint3")}
            </li>
          </ul>
          {storageBlocked && (
            <p
              id="storage-blocked-warning"
              role="alert"
              className="w-full text-center text-sm font-bold text-red-300"
            >
              {t("storageBlocked")}
            </p>
          )}
          <div className="flex flex-col sm:flex-row w-full gap-4 mt-2">
            {/* Desactivado com o armazenamento bloqueado: sem ele o teste não
                pode começar, e um botão que reage ao toque sem fazer nada é
                pior do que um botão cinzento — quem não vê carrega, sente-o
                responder e não ouve nada, porque o aviso já estava no ecrã e
                não é anunciado outra vez. */}
            <button
              onClick={handleConfirmAssessment}
              disabled={storageBlocked}
              aria-describedby={storageBlocked ? "storage-blocked-warning" : undefined}
              className="flex-1 py-5 bg-indigo-700 hover:bg-indigo-800 disabled:bg-white/5 disabled:text-white/80 disabled:cursor-not-allowed disabled:hover:bg-white/5 text-white font-black rounded-2xl uppercase text-xs tracking-widest active:scale-95 disabled:active:scale-100 transition-all"
            >
              {t("letsDoIt")}
            </button>
            <button
              onClick={() => setShowModal(false)}
              className="flex-1 py-5 bg-white/5 hover:bg-white/10 text-white/80 hover:text-white font-bold rounded-2xl uppercase text-xs tracking-widest transition-all"
            >
              {t("notYet")}
            </button>
          </div>
        </div>
      </Modal>

      <div className="relative w-full max-w-6xl mx-auto flex items-center justify-center min-h-[70vh] gap-12 px-4">
        <button
          onClick={() => {
            resetStep("voice-selection");
            navigate("/onboarding/voice-selection", { replace: true });
          }}
          aria-label={t("goBack")}
          className="min-h-11 min-w-11 onboarding-back-btn"
        >
          <ChevronLeft size={48} strokeWidth={1.5} aria-hidden="true" />
        </button>

        <div className="flex-1 max-w-4xl space-y-12 animate-in fade-in zoom-in duration-700">
          <div className="text-center">
            <h1 className="onboarding-title">
              {t("yourInterests")}
            </h1>
            <h2 className="onboarding-subtitle">
              {t("interestsSubtitle")}
            </h2>
            <div className="inline-block px-4 py-1 bg-indigo-500/10 border border-indigo-500/20 rounded-full mt-8">
              <p className="text-xs font-black uppercase tracking-[0.3em] text-indigo-200 italic">
                {t("choose2orMore")}
              </p>
            </div>
          </div>

          <div className="max-w-3xl mx-auto">
            {topicsLoading ? (
              <div className="flex items-center justify-center py-20">
                <Loader2
                  size={32}
                  className="text-indigo-300 animate-spin"
                  aria-hidden="true"
                />
                <span className="sr-only">{t("loading")}</span>
              </div>
            ) : (
              <div
                className="grid grid-cols-2 md:grid-cols-4 gap-8 mb-16"
                role="group"
                aria-label={t("yourInterests")}
              >
                {topics.map((topic) => {
                  const Icon = ICON_MAP[topic.icon] ?? Code;
                  const isSelected = selected.includes(topic.slug);
                  return (
                    <button
                      key={topic.slug}
                      onClick={() => toggleTopic(topic.slug)}
                      aria-pressed={isSelected}
                      className="min-h-11 min-w-11 flex flex-col items-center group"
                    >
                      <div
                        className={`relative w-24 h-24 md:w-28 md:h-28 rounded-full border-2 flex items-center justify-center transition-all duration-500 ${
                          isSelected
                            ? "bg-indigo-600 border-indigo-400 shadow-[0_0_40px_rgba(99,102,241,0.3)] scale-110"
                            : "bg-white/[0.03] border-white/10 hover:border-white/30 group-hover:scale-105 backdrop-blur-md"
                        }`}
                        aria-hidden="true"
                      >
                        <Icon
                          size={isSelected ? 44 : 36}
                          className={`transition-all duration-500 ${
                            isSelected
                              ? "text-white"
                              : "text-white/80 group-hover:text-white/80"
                          }`}
                        />
                        {isSelected && (
                          <div className="absolute -top-1 -right-1 w-8 h-8 bg-white text-indigo-700 rounded-full flex items-center justify-center shadow-lg animate-in zoom-in duration-300">
                            <Check size={18} strokeWidth={3} />
                          </div>
                        )}
                      </div>
                      <span
                        className={`mt-5 text-sm font-black italic uppercase tracking-widest transition-colors ${
                          isSelected
                            ? "text-white"
                            : "text-white/80 group-hover:text-white/90"
                        }`}
                      >
                        {interestLabel(topic.slug, topic.label, t)}
                      </span>
                    </button>
                  );
                })}
              </div>
            )}

            {/* "Escolhe pelo menos 2": diz quantos faltam e liga-se ao botão.
                Fica numa linha própria, com espaço dos dois lados: colada ao
                botão lia-se como um rótulo dele e não como o aviso que é. */}
            <p
              id="interests-hint"
              aria-live="polite"
              className="mt-2 mb-4 text-center text-sm font-bold text-indigo-200 empty:hidden"
            >
              {interestsMissingText(selected.length, t)}
            </p>
            <button
              onClick={() => setShowModal(true)}
              aria-describedby="interests-hint"
              disabled={interestsMissingText(selected.length, t) !== ""}
              className="min-h-11 min-w-11 w-full p-8 bg-indigo-700 hover:bg-indigo-800 disabled:bg-white/5 disabled:text-white/80 disabled:cursor-not-allowed text-white text-xs font-black uppercase tracking-widest rounded-[2.2rem] transition-all active:scale-95"
            >
              {t("finishConfiguration")}
            </button>
          </div>
        </div>

        <div className="onboarding-back-btn-spacer" />
      </div>
    </>
  );
};

export default Interests;

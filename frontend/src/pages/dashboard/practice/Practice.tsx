/**
 * src/pages/dashboard/practice/Practice.tsx
 *
 * O hub do Practice: os dez cartões (Suggested for You, Chat Freely, Word of
 * the Day, Guardados e os seis skills). Cada cartão navega para a sua página,
 * excepto o Chat Freely, que abre o free talk na própria página.
 */
import React, { Suspense, lazy, useState, useEffect } from "react";
import { createPortal } from "react-dom";
import { useNavigate, useLocation } from "react-router-dom";
import PageTransition from "../../../components/transitions/PageTransition";
import PageHeader from "../../../components/dashboard/PageHeader";
import { useChatBlockGate } from "../../../hooks/chat/useChatBlockGate";
import { ActivityBusyModal } from "../../../components/chat/ActivityBusyModal";
import { useActivityLock } from "../../../hooks/system/useActivityLock";
import { ChatBlockedModal } from "../../../components/chat/ChatBlockedModal";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import MeshBackground from "../../../components/common/MeshBackground";
import { fillHistoryBuffer } from "../../../lib/historyBuffer";
import { notifyUrlChanged } from "../../../lib/urlChange";
import { useStudyClockHold } from "../../../hooks/study/studyClockScope";
import {
  ArrowRight,
  BookA,
  BookOpen,
  BookmarkCheck,
  CalendarDays,
  Headphones,
  MessageSquare,
  Mic,
  PenLine,
  Sparkles,
  SpellCheck,
} from "lucide-react";

// Num pedaço à parte, como em App.tsx: o free talk só é aberto por quem toca
// no cartão Chat Freely, e o motor da conversa não pertence ao pedaço desta
// página, que é desenhada sempre que se abre o Practice.
const ChatInterface = lazy(async () => {
  // Os textos das conversas vêm com ele, como no appPage() de App.tsx.
  const texts = import("../../../i18n/appTranslations");
  const page = import("../../../components/chat/ChatInterface");
  await texts;
  return page;
});

/** O hub do Practice: os cartões e para onde cada um leva. */
/**
 * Cartões do hub que acabam numa conversa: os seis skills levam à aula de
 * exercícios, as sugestões abrem um exercício ou uma conversa livre, e o
 * "chat" é o próprio free talk. Com a conta bloqueada, nenhum abre.
 */
const CHAT_CARDS = new Set([
  "suggestions",
  "chat",
  "grammar",
  "vocabulary",
  "writing",
  "reading",
  "listening",
  "speaking",
]);

const Practice: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { t } = useTranslation();

  const [isChatOpen, setIsChatOpen] = useState(false);

  // O chat abre por cima da grelha sem navegar, por isso o caminho que o
  // relógio de estudo vê continua a ser `/dashboard/practice`, que não é uma
  // página de estudo. Enquanto a conversa estiver aberta, o relógio é seguro
  // à mão.
  useStudyClockHold(isChatOpen);

  // A porta do free talk: o cartão da conversa livre não abre com a conta
  // bloqueada.
  const chatGate = useChatBlockGate();
  // A porta das actividades: a conta não corre duas ao mesmo tempo
  // (hooks/system/useActivityLock.ts). O cartão da conversa livre abre o
  // chat **por cima da grelha**, sem mudar de rota (handleOpenChat), e por
  // isso a porta de entrada das rotas (ChatEntryGate) nunca o vê: aqui é a
  // única verificação que ele tem.
  const activityGate = useActivityLock(null);

  // Abre o chat em portal quando se entra directamente em /free-talk.
  // Lógica dentro de uma função definida no effect e chamada de seguida
  // (evita setState no corpo literal do effect). O pathname muda ao longo da
  // vida do componente, por isso o effect é necessário.
  useEffect(() => {
    const run = () => {
      if (location.pathname.includes("free-talk")) {
        setIsChatOpen(true);
      }
    };
    run();
  }, [location.pathname]);

  /**
   * Abre o free talk por cima do hub e escreve o URL do cartão no histórico.
   *
   * @param path Caminho do cartão ("/dashboard/practice/free-talk").
   */
  const handleOpenChat = (path: string) => {
    setIsChatOpen(true);
    // O URL muda sem passar pelo React Router, para não haver re-render nem
    // animação de página.
    window.history.pushState(null, "", path);
    // Este pushState é invisível para o GlobalBackBlocker (que observa o
    // useLocation() do Router), por isso o buffer de histórico é preenchido
    // aqui pela mesma técnica (ver lib/historyBuffer.ts).
    fillHistoryBuffer();
    // Pela mesma razão, o título do separador também não se actualizava
    // sozinho: ficava no do hub em vez do da conversa livre.
    notifyUrlChanged();
  };

  // Chamado pela ChatInterface quando o utilizador confirma a saída. Usa
  // replaceState em vez de navegar, para a PageTransition não animar.
  const handleCloseChat = () => {
    setIsChatOpen(false);
    window.history.replaceState(null, "", "/dashboard/practice");
    // Repõe o título do separador no do hub (ver handleOpenChat).
    notifyUrlChanged();
  };

  // Se o utilizador sair do free-talk pelo histórico nativo, este listener
  // repõe a interface em sincronia com o URL. Só activo enquanto o chat está
  // aberto.
  useEffect(() => {
    if (!isChatOpen) return;
    const handlePop = () => {
      if (!window.location.pathname.includes("free-talk")) {
        setIsChatOpen(false);
      }
    };
    window.addEventListener("popstate", handlePop);
    return () => window.removeEventListener("popstate", handlePop);
  }, [isChatOpen]);

  // Cartões do Practice: todos navegam para a sua página, excepto o "chat",
  // que abre em portal por cima do dashboard.
  //
  // Os ícones dos seis skills são os mesmos dos steps das lições
  // (components/chat/lesson/lessonStepMeta.ts): uma lista só, para o mesmo
  // skill não ter uma cara em cada sítio. Os quatro cartões que não são skills
  // levam um ícone que nenhum deles usa.
  const practiceOptions = [
    {
      id: "suggestions",
      title: t("suggestedForYou"),
      desc: t("suggestedForYouDesc"),
      icon: <Sparkles size={24} className="text-fuchsia-300" />,
      path: "/dashboard/practice/suggestions",
    },
    {
      id: "chat",
      title: t("chatFreely"),
      desc: t("chatFreelyDesc"),
      icon: <MessageSquare size={24} className="text-indigo-300" />,
      path: "/dashboard/practice/free-talk",
    },
    {
      id: "word",
      title: t("wordOfTheDay"),
      desc: t("wordOfTheDayDesc"),
      icon: <CalendarDays size={24} className="text-amber-300" />,
      path: "/dashboard/practice/word-of-the-day",
    },
    {
      id: "grammar",
      title: t("myGrammar"),
      desc: t("myGrammarDesc"),
      icon: <SpellCheck size={24} className="text-rose-300" />,
      path: "/dashboard/practice/grammar",
    },
    {
      id: "vocabulary",
      title: t("myVocabulary"),
      desc: t("myVocabularyDesc"),
      icon: <BookA size={24} className="text-sky-300" />,
      path: "/dashboard/practice/vocabulary",
    },
    {
      id: "writing",
      title: t("myWriting"),
      desc: t("myWritingDesc"),
      icon: <PenLine size={24} className="text-teal-300" />,
      path: "/dashboard/practice/writing",
    },
    {
      id: "speaking",
      title: t("mySpeaking"),
      desc: t("mySpeakingDesc"),
      icon: <Mic size={24} className="text-orange-300" />,
      path: "/dashboard/practice/speaking",
    },
    {
      id: "listening",
      title: t("myListening"),
      desc: t("myListeningDesc"),
      icon: <Headphones size={24} className="text-sky-300" />,
      path: "/dashboard/practice/listening",
    },
    {
      id: "reading",
      title: t("myReading"),
      desc: t("myReadingDesc"),
      icon: <BookOpen size={24} className="text-emerald-300" />,
      path: "/dashboard/practice/reading",
    },
    {
      // O 10.º cartão: tudo o que o aluno guardou.
      id: "saved",
      title: t("savedCardTitle"),
      desc: t("savedCardDesc"),
      icon: <BookmarkCheck size={24} className="text-lime-300" />,
      path: "/dashboard/practice/saved",
    },
  ];

  const ChatPortalContent = (
    // z-40: acima do conteúdo do dashboard e sempre abaixo de qualquer
    // Modal.tsx (z-[200]). Os dois usam createPortal para document.body, por
    // isso a ordem é decidida pelo z-index, não pela posição no código.
    <div className="fixed inset-0 z-40 w-screen h-screen bg-[#1A1C26] overflow-hidden">
      <MeshBackground>
        <div className="h-full w-full">
          {/* fallback={null}: quem mostra o estado é o FreeTalkLoadingModal
              da própria conversa. */}
          <Suspense fallback={null}>
            <ChatInterface purpose="free-talk" onExit={handleCloseChat} />
          </Suspense>
        </div>
      </MeshBackground>
    </div>
  );

  return (
    <>
      <PageTransition>
        <div className="w-full mt-4 lg:mt-10 text-white pb-32">
          <div className="w-full px-6 md:px-12 max-w-7xl mx-auto mb-16">
            <PageHeader title={t("practice")} description={t("practiceDesc")} />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8 max-w-5xl mx-auto px-6">
            {practiceOptions.map((card, i) => (
              <button
                key={i}
                onClick={() => {
                  // Os cartões que levam a uma conversa confirmam o bloqueio
                  // antes de abrir: uma conta bloqueada recebe o aviso e não
                  // entra. São os seis skills, que acabam na aula de
                  // exercícios, as sugestões, que abrem um exercício ou uma
                  // conversa livre, e o próprio free talk. A palavra do dia e
                  // os guardados são páginas, e a conversa delas tem a sua
                  // própria porta.
                  if (!CHAT_CARDS.has(card.id)) {
                    navigate(card.path);
                    return;
                  }
                  void chatGate
                    .checkBeforeEntering()
                    .then((canEnter) => {
                      if (!canEnter) return false;
                      // Só o cartão da conversa livre abre uma conversa aqui;
                      // os outros levam a uma página de listagem, que não é
                      // uma actividade e não toma o ferrolho.
                      if (card.id !== "chat") return true;
                      return activityGate.checkBeforeEntering("free-talk");
                    })
                    .then((canEnter) => {
                      if (!canEnter) return;
                      if (card.id === "chat") handleOpenChat(card.path);
                      else navigate(card.path);
                    });
                }}
                className="min-h-11 min-w-11 group relative p-10 bg-[#2A2D3E]/95 border border-white/40 rounded-[2.5rem]
                         backdrop-blur-md shadow-[inset_0_1px_0_rgba(255,255,255,0.08)] text-left transition-all
                         hover:bg-[#2A2D3E] active:scale-[0.98] flex flex-col gap-6 disabled:opacity-50"
              >
                <div className="w-14 h-14 rounded-2xl bg-white/5 border border-white/10 flex items-center justify-center shadow-inner group-hover:scale-110 transition-transform">
                  {card.icon}
                </div>
                <div>
                  <h2 className="text-2xl font-black mb-2 text-white tracking-tighter uppercase italic">
                    {card.title}
                  </h2>
                  <p className="text-gray-300 text-sm font-medium leading-relaxed">
                    {card.desc}
                  </p>
                </div>
                <div className="absolute bottom-10 right-10 opacity-0 group-hover:opacity-100 group-hover:translate-x-2 transition-all text-white/80">
                  <ArrowRight size={24} />
                </div>
              </button>
            ))}
          </div>
        </div>
      </PageTransition>

      <ChatBlockedModal
        isOpen={chatGate.blocked}
        blockedUntil={chatGate.blockedUntil}
        onClose={chatGate.dismiss}
      />
      <ActivityBusyModal busyWith={activityGate.busyWith} onClose={activityGate.dismiss} />

      {isChatOpen && createPortal(ChatPortalContent, document.body)}
    </>
  );
};

export default Practice;

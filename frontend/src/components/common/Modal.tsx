/**
 * src/components/common/Modal.tsx
 *
 * Modal partilhado da app, renderizado num portal: animação de entrada e
 * saída, foco preso no diálogo e reposto ao fechar, Escape e clique fora
 * opcionais, botão back do browser bloqueado enquanto está aberto, estado de
 * carregamento com ModalLoader, e o áudio do seu conteúdo cortado ao fechar.
 */
import React, { useEffect, useRef } from "react";
import { focusableIn } from "../../hooks/ui/useDialogFocus";
import { createPortal } from "react-dom";
import { Loader2, X } from "lucide-react";
import { useModalTransition } from "../../hooks/ui/useModalTransition";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { useBackBlocked } from "../../lib/historyBuffer";
import { stopAllAudio } from "../../lib/audioBus";

/* ─── LOADING DURATION ──────────────────────────────────────────────────────── */

/** Duração mínima, em ms, dos modais de carregamento da app. */
export const MODAL_LOADING_DURATION = 1800;

/* ─── MODAL LOADER ──────────────────────────────────────────────────────────── */

/** Props do `ModalLoader`. */
interface ModalLoaderProps {
  /** Texto grande do centro do ecrã de carregamento. */
  title: string;
  /** Linha pequena por baixo do título. */
  subtitle?: string;
}

/**
 * Camada opaca que cobre o interior do diálogo enquanto `loading` está activo:
 * roda, título e subtítulo opcional.
 */
export const ModalLoader: React.FC<ModalLoaderProps> = ({
  title,
  subtitle,
}) => (
  <div className="absolute inset-0 bg-[#1A1C26] z-50 flex flex-col items-center justify-center animate-in fade-in duration-300 rounded-[3rem]">
    <div className="relative">
      <Loader2 size={64} className="text-indigo-300 animate-spin" />
      <div className="absolute inset-0 blur-xl bg-indigo-500/20 animate-pulse" />
    </div>
    <h2 className="text-2xl font-black text-white uppercase italic tracking-tighter mt-6 animate-pulse">
      {title}
    </h2>
    {subtitle && (
      <p className="text-indigo-200 text-xs font-bold uppercase tracking-[0.3em] mt-2">
        {subtitle}
      </p>
    )}
  </div>
);

/* ─── BASE MODAL ────────────────────────────────────────────────────────────── */

/** Props do `Modal`. */
interface ModalProps {
  /** Modal visível; a falso o conteúdo sai do DOM depois da animação de saída. */
  isOpen: boolean;
  /** Fechar o modal. Sem ele, o Escape e o clique fora não fazem nada. */
  onClose?: () => void;
  /** Clicar fora do diálogo chama `onClose`. */
  closeOnOverlayClick?: boolean;
  /** Mostrar o `ModalLoader` por cima do conteúdo. */
  loading?: boolean;
  /** Título do ecrã de carregamento; "A carregar…" quando omitido. */
  loadingTitle?: string;
  /** Subtítulo do ecrã de carregamento. */
  loadingSubtitle?: string;
  /** Conteúdo do diálogo. */
  children: React.ReactNode;
  /**
   * id do elemento que dá nome ao diálogo (normalmente o título), para
   * `aria-labelledby`.
   */
  labelledBy?: string;
  /**
   * true mostra um botão X no canto (só com `onClose`). Serve modais com uma
   * acção principal que precisam de uma saída explícita; os de alerta não o
   * usam.
   *
   * O botão é desenhado aqui, fora do contentor com scroll, porque a barra é
   * pintada por cima do conteúdo do contentor a que pertence e um X dentro dos
   * `children` ficava por baixo dela. O afastamento à direita é o padding do
   * diálogo mais a largura da barra (`--scrollbar-size`): a barra fica junto
   * ao limite da caixa de conteúdo, e sem isso o X ficava em cima dela.
   */
  showCloseButton?: boolean;
  /**
   * Largura do diálogo. Quatro medidas para a app inteira, para os modais não
   * ficarem cada um com a sua:
   * - "compact": avisos, confirmações e resultados (max-w-lg);
   * - "standard": o normal, com formulários e texto (max-w-xl);
   * - "wide": conteúdo de consulta com tabelas, diálogos e imagens
   *   (max-w-3xl);
   * - "full": o conteúdo de uma lição, que no "wide" ainda ficava espremido
   *   (max-w-5xl).
   */
  size?: ModalSize;
}

/** Nomes das larguras possíveis do diálogo. */
export type ModalSize = "compact" | "standard" | "wide" | "full";

/** Largura máxima (classe Tailwind) de cada medida. */
const SIZE_CLASS: Record<ModalSize, string> = {
  compact: "max-w-lg",
  standard: "max-w-xl",
  wide: "max-w-3xl",
  full: "max-w-5xl",
};

/**
 * Desenha o diálogo num portal em `document.body`, por cima de uma camada
 * escura, e trata do resto: bloqueio do scroll do `<body>`, bloqueio do back
 * do browser, foco preso dentro do diálogo e reposto ao fechar, Escape, e o
 * clique fora quando `closeOnOverlayClick` está ligado.
 */
export const Modal: React.FC<ModalProps> = ({
  isOpen,
  onClose,
  closeOnOverlayClick = false,
  loading = false,
  loadingTitle,
  loadingSubtitle,
  children,
  labelledBy,
  showCloseButton = false,
  size = "standard",
}) => {
  const { t } = useTranslation();
  /** O `<div role="dialog">`, onde o foco fica preso. */
  const dialogRef = useRef<HTMLDivElement>(null);
  /** Elemento com o foco antes de o modal abrir, para lho devolver ao fechar. */
  const previouslyFocusedElement = useRef<HTMLElement | null>(null);

  // `shouldRender` mantém o modal montado durante a animação de saída (200 ms);
  // `isClosing` troca as classes de entrada pelas de saída.
  const { shouldRender, isClosing } = useModalTransition(isOpen, 200);

  /** Clique na camada escura: fecha, se `closeOnOverlayClick` estiver ligado. */
  const handleOverlayClick = () => {
    if (closeOnOverlayClick && onClose) onClose();
  };

  // ─── ÁUDIO ─── O conteúdo de um modal toca áudio (o clip de uma ficha, a
  // leitura em voz alta, o leitor de um exercício). Fechado o modal, esse áudio
  // não tem mais nada no ecrã que o pare, por isso é cortado aqui — fonte
  // registada no audioBus ou voz do browser.
  useEffect(() => {
    if (!shouldRender) return;
    return () => stopAllAudio();
  }, [shouldRender]);

  // ─── BODY SCROLL LOCK ─── Enquanto o modal está montado (incluindo a animação
  // de saída), o <body> não faz scroll; só o interior do diálogo.
  useEffect(() => {
    if (!shouldRender) return;
    const originalOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = originalOverflow;
    };
  }, [shouldRender]);

  // ─── O QUE FICA POR BAIXO ─── O conteúdo da página fica inerte enquanto o
  // diálogo está aberto: sem isto, o prender do foco guarda o teclado mas o
  // que está por trás continua a existir para um leitor de ecrã e para uma
  // ferramenta automática, que passa a contar os erros do formulário de baixo
  // e devolve números inflacionados. O portal do diálogo é filho do <body> e
  // não da raiz, por isso não se torna inerte a si próprio.
  useEffect(() => {
    if (!shouldRender) return;
    const root = document.getElementById("root");
    if (!root) return;
    root.setAttribute("inert", "");
    return () => {
      root.removeAttribute("inert");
    };
  }, [shouldRender]);

  /* ─── BOTÃO BACK DO BROWSER ─────────────────────────────────────────────── */
  // Com um modal aberto, o back do browser sai da página por baixo dele e
  // deixa o ecrã num estado que a aplicação não escolheu. O GlobalBackBlocker
  // (App.tsx) enche o histórico a cada mudança de rota, mas abrir um modal não
  // muda a rota e o colchão pode já ter sido gasto: aqui é reenchido enquanto
  // o modal estiver aberto.
  useBackBlocked(isOpen);

  /* ─── FOCUS MANAGEMENT + ESCAPE KEY + FOCUS TRAP ───────────────────────── */
  // O onClose mais recente, lido pelo teclado: o efeito corre só quando o
  // modal abre ou fecha, e um re-render do pai (um onClose novo a cada render)
  // não volta a pôr o foco no primeiro botão.
  const onCloseRef = useRef(onClose);
  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    if (!isOpen) return;

    // Elemento com o foco antes de o modal abrir, para o repor ao fechar.
    previouslyFocusedElement.current = document.activeElement as HTMLElement;

    // Põe o foco dentro do diálogo.
    const dialogEl = dialogRef.current;
    (dialogEl ? (focusableIn(dialogEl)[0] ?? dialogEl) : null)?.focus();

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && onCloseRef.current) {
        onCloseRef.current();
        return;
      }
      if (e.key !== "Tab") return;
      const container = dialogRef.current;
      if (!container) return;
      // Os focáveis lidos a cada Tab: um modal que carrega o conteúdo depois
      // de abrir, ou que muda de passo, continua a prender o foco.
      const focusables = focusableIn(container);
      if (focusables.length === 0) {
        e.preventDefault();
        container.focus();
        return;
      }
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      const current = document.activeElement;
      if (e.shiftKey && (current === first || !container.contains(current))) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && (current === last || !container.contains(current))) {
        e.preventDefault();
        first.focus();
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      // Devolve o foco ao elemento que abriu o modal.
      previouslyFocusedElement.current?.focus();
    };
  }, [isOpen]);

  // Depois da animação de saída, o conteúdo sai do DOM (não fica na árvore de
  // acessibilidade).
  if (!shouldRender) return null;

  return createPortal(
    <div
      className={`modal-overlay z-[200] p-3 sm:p-6 bg-black/80 ${
        isClosing
          ? "animate-out fade-out duration-200 pointer-events-none"
          : "animate-in fade-in duration-200"
      }`}
      onClick={handleOverlayClick}
    >
      {/* O diálogo tem altura máxima de 85vh; o conteúdo faz scroll num
          contentor interno e o padding fica na moldura exterior. */}
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={labelledBy}
        tabIndex={-1}
        className={`relative w-full ${SIZE_CLASS[size]} max-h-[85vh] min-h-[280px] bg-[#1A1C26] border border-white/10 rounded-[3rem] shadow-2xl outline-none overflow-hidden flex flex-col p-6 sm:p-10 ${
          isClosing
            ? "animate-out zoom-out fade-out duration-200"
            : "animate-in zoom-in fade-in duration-200"
        }`}
        onClick={(e) => e.stopPropagation()}
      >
        {loading && (
          <ModalLoader title={loadingTitle ?? t("loadingEllipsis")} subtitle={loadingSubtitle} />
        )}
        {showCloseButton && onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label={t("close")}
            className="modal-close-btn right-[calc(1.5rem+var(--scrollbar-size))] sm:right-[calc(2.5rem+var(--scrollbar-size))] z-10 flex h-11 w-11 items-center justify-center"
          >
            <X size={20} aria-hidden="true" />
          </button>
        )}
        {/* O espaço da scrollbar fica reservado dos dois lados, para o conteúdo
            ficar centrado com e sem scroll. O recuo lateral é o mesmo com e sem
            o botão X: separa o texto da barra de scroll.

            A justificação alinha o corpo de todos os modais pelas duas margens,
            num sítio só. Apanha os parágrafos e não os títulos, que são `<h2>`,
            nem os rótulos dos botões. O `hyphens-auto` com o `lang` do
            documento evita os espaços largos que a justificação abre numa caixa
            estreita.

            O `:not(.text-center_p)` deixa de fora os parágrafos que estão
            dentro de um bloco centrado. Um `text-align` posto no antepassado
            chega por herança, e a herança perde para qualquer regra que acerte
            no próprio parágrafo: sem esta excepção, um modal que centra o seu
            conteúdo via-o justificado à mesma. */}
        <div className="flex-1 min-h-0 overflow-y-auto custom-scrollbar [scrollbar-gutter:stable_both-edges] px-4 [&_p:not(.text-center_p)]:text-justify [&_p]:hyphens-auto">
          {children}
        </div>
      </div>
    </div>,
    document.body,
  );
};

/**
 * src/tests/components.test.tsx
 *
 * Testes de componentes do roadmap, do cabeçalho do chat, do AlertModal e do
 * Modal:
 * Connector, ChatHeader (temporizador do placement), ProgressCheckCard
 * (bloqueado, modal de avisos, verificação do microfone antes de começar —
 * browser sem gravação, sem microfone, permissão recusada — e concluído sem
 * revisão) e Modal.
 */

import { afterEach, describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent, within, waitFor, cleanup } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import React from "react";

/* ─── ChatHeader ───────────────────────────────────────────────────────────── */

describe("ChatHeader", () => {
  const timerProps = { examTimerSeconds: 754, examTimerTotal: 20 * 60, examTimerProgress: 37 };

  it("shows the timer in the placement, as in the exam and the progress check", async () => {
    const { default: ChatHeader } = await import("../components/chat/ChatHeader");
    // O placement conta 20 minutos e termina o teste sozinho ao fim desse
    // tempo: o relógio tem de estar à vista, como nos outros testes.
    for (const mode of ["assessment", "exam", "progress_check"] as const) {
      const { unmount } = render(<ChatHeader title="Test" mode={mode} {...timerProps} />);
      expect(screen.getByText("12:34")).toBeInTheDocument();
      unmount();
    }
  });

  it("does not show a timer in the lesson or in free talk", async () => {
    const { default: ChatHeader } = await import("../components/chat/ChatHeader");
    for (const mode of ["lesson", "free-talk"] as const) {
      const { unmount } = render(<ChatHeader title="Test" mode={mode} {...timerProps} />);
      expect(screen.queryByText("12:34")).toBeNull();
      unmount();
    }
  });
});

/* ─── AlertModal ───────────────────────────────────────────────────────────── */

describe("AlertModal", () => {
  afterEach(cleanup);

  it("uses the app's primary action colour on the main button", async () => {
    const { AlertModal } = await import("../components/common/AlertModal");
    render(
      <AlertModal
        isOpen
        onClose={() => {}}
        title="Email verified"
        body="You can now log in."
        cta={{ label: "Log in", onClick: () => {} }}
      />,
    );
    // o cinzento translúcido anterior lia-se como botão já premido
    expect(screen.getByRole("button", { name: "Log in" })).toHaveClass("cta-btn-primary");
  });
});

/* ─── Connector ────────────────────────────────────────────────────────────── */

describe("Connector", () => {
  it("renders with completed style", async () => {
    const { Connector } = await import(
      "../components/dashboard/roadmap/Connector"
    );
    const { container } = render(<Connector completed />);
    expect(container.firstChild).toHaveClass("border-emerald-500/40");
  });

  it("renders with default style when not completed", async () => {
    const { Connector } = await import(
      "../components/dashboard/roadmap/Connector"
    );
    const { container } = render(<Connector />);
    expect(container.firstChild).toHaveClass("border-white/8");
  });

  it("renders tall variant", async () => {
    const { Connector } = await import(
      "../components/dashboard/roadmap/Connector"
    );
    const { container } = render(<Connector tall />);
    expect(container.firstChild).toHaveClass("h-20");
  });
});

/* ─── ProgressCheckCard ────────────────────────────────────────────────────── */

// O ProgressCheckCard consulta a disponibilidade (cooldown) e as feature
// flags através de pedidos autenticados. vi.mock é elevado para o topo do
// módulo pelo Vitest e aplica-se a todo o ficheiro; os restantes
// componentes testados aqui não usam estes hooks.
// Uma só função para todos os renders, como o useAuthFetch verdadeiro: uma
// função nova em cada render faria correr outra vez os efeitos que dependem
// dela.
const { stableAuthFetch } = vi.hoisted(() => ({
  stableAuthFetch: vi.fn(),
}));
vi.mock("../hooks/auth/useAuthFetch", () => ({
  useAuthFetch: () => stableAuthFetch,
}));
stableAuthFetch.mockResolvedValue({ ok: true, json: () => Promise.resolve({ available: true }) });
vi.mock("../hooks/system/useFeatureFlags", () => ({
  useFeatureFlags: () => ({ mobile_progress_check_unlocked: false, loading: false }),
}));

/** O que o cartão do Progress Check precisa de receber para se desenhar. */
const progressCheckProps = { label: "Unit Check", level: "A1", unitCode: "A1_U1", variant: "UK" };

/**
 * Simula o microfone. A verificação exige getUserMedia e MediaRecorder (que o
 * jsdom não tem): `withRecorder` false simula um browser que não consegue
 * gravar; `error` faz o getUserMedia falhar com esse nome (por exemplo,
 * "NotFoundError" sem microfone ligado, "NotAllowedError" com a permissão
 * recusada).
 */
function mockMicrophone({ withRecorder, error }: { withRecorder: boolean; error?: string }) {
  const getUserMedia = error
    ? vi.fn().mockRejectedValue(Object.assign(new Error(error), { name: error }))
    : vi.fn().mockResolvedValue({ getTracks: () => [] });
  Object.defineProperty(navigator, "mediaDevices", {
    configurable: true,
    value: { getUserMedia },
  });
  if (withRecorder) vi.stubGlobal("MediaRecorder", class {});
}

/** Abre o cartão actual, confirma o modal de avisos e devolve o onStart. */
async function startCurrentProgressCheck() {
  const { ProgressCheckCard } = await import(
    "../components/dashboard/roadmap/ProgressCheckCard"
  );
  const onStart = vi.fn();
  render(
    <MemoryRouter>
      <ProgressCheckCard {...progressCheckProps} status="current" onStart={onStart} />
    </MemoryRouter>,
  );
  fireEvent.click(screen.getByRole("button"));
  const warning = screen.getByRole("dialog");
  fireEvent.click(within(warning).getAllByRole("button")[0]);
  return onStart;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("ProgressCheckCard", () => {
  it("disables button when locked", async () => {
    const { ProgressCheckCard } = await import(
      "../components/dashboard/roadmap/ProgressCheckCard"
    );
    const onStart = vi.fn();

    render(
      <MemoryRouter>
        <ProgressCheckCard {...progressCheckProps} status="locked" onStart={onStart} />
      </MemoryRouter>,
    );

    const button = screen.getByRole("button");
    expect(button).toBeDisabled();
    fireEvent.click(button);
    expect(onStart).not.toHaveBeenCalled();
  });

  it("opens the Before You Begin modal when current, then calls onStart on confirm", async () => {
    const { ProgressCheckCard } = await import(
      "../components/dashboard/roadmap/ProgressCheckCard"
    );
    const onStart = vi.fn();
    // O botão de confirmação verifica o microfone antes de chamar onStart.
    mockMicrophone({ withRecorder: true });

    render(
      <MemoryRouter>
        <ProgressCheckCard {...progressCheckProps} status="current" onStart={onStart} />
      </MemoryRouter>,
    );

    const button = screen.getByRole("button");
    expect(button).not.toBeDisabled();
    fireEvent.click(button);
    // O primeiro clique abre o modal de avisos, como no exame final.
    expect(onStart).not.toHaveBeenCalled();

    const dialog = screen.getByRole("dialog");
    const confirmButton = within(dialog).getAllByRole("button")[0];
    fireEvent.click(confirmButton);
    await waitFor(() => expect(onStart).toHaveBeenCalledTimes(1));
  });

  it("does not start when the browser cannot record audio (no MediaRecorder)", async () => {
    mockMicrophone({ withRecorder: false });
    const onStart = await startCurrentProgressCheck();
    await waitFor(() =>
      expect(screen.getByText(/This browser can't record audio/)).toBeInTheDocument(),
    );
    expect(onStart).not.toHaveBeenCalled();
  });

  it("does not start without a microphone and says none was detected (NotFoundError)", async () => {
    mockMicrophone({ withRecorder: true, error: "NotFoundError" });
    const onStart = await startCurrentProgressCheck();
    await waitFor(() =>
      expect(screen.getByText(/We couldn't detect a microphone on this device/)).toBeInTheDocument(),
    );
    expect(onStart).not.toHaveBeenCalled();
  });

  it("does not start when microphone access is blocked (NotAllowedError)", async () => {
    mockMicrophone({ withRecorder: true, error: "NotAllowedError" });
    const onStart = await startCurrentProgressCheck();
    await waitFor(() =>
      expect(screen.getByText(/Microphone access was blocked/)).toBeInTheDocument(),
    );
    expect(onStart).not.toHaveBeenCalled();
  });

  it("shows no button when already completed — progress checks and exams are never reviewable", async () => {
    const { ProgressCheckCard } = await import(
      "../components/dashboard/roadmap/ProgressCheckCard"
    );
    const onStart = vi.fn();

    render(
      <MemoryRouter>
        <ProgressCheckCard {...progressCheckProps} status="completed" onStart={onStart} />
      </MemoryRouter>,
    );

    // O Progress Check e o exame nunca se revêem: concluído só mostra o
    // estado, sem nenhum botão.
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
    expect(onStart).not.toHaveBeenCalled();
  });
});

/* ─── Modal ────────────────────────────────────────────────────────────────── */

describe("Modal", () => {
  it("renders children when open", async () => {
    const { Modal } = await import("../components/common/Modal");

    render(
      <Modal isOpen>
        <p>Modal content</p>
      </Modal>,
    );

    expect(screen.getByText("Modal content")).toBeInTheDocument();
  });

  it("does not render children when closed", async () => {
    const { Modal } = await import("../components/common/Modal");

    render(
      <Modal isOpen={false}>
        <p>Modal content</p>
      </Modal>,
    );

    expect(screen.queryByText("Modal content")).not.toBeInTheDocument();
  });
});

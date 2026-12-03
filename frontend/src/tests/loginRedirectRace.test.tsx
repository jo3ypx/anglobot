/**
 * src/tests/loginRedirectRace.test.tsx
 *
 * A guarda das rotas públicas e a página de autenticação decidem as duas para
 * onde ir depois de um login. O `lib/loginTransition.ts` existe para a guarda
 * ceder a vez, e é verificado em dois momentos: antes de perguntar ao servidor
 * e outra vez quando a resposta chega.
 *
 * O segundo é o que importa aqui. O login é aceite **enquanto** o pedido da
 * guarda corre: ela partiu com o travão desligado e, sem a segunda
 * verificação, navega na mesma. O resultado observado era um primeiro login a
 * ir a `/onboarding` duas vezes — uma pela guarda, outra pelo AuthHome — com
 * o percurso até ao primeiro passo a ser feito do princípio das duas vezes.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import type { ReactNode } from "react";

/** O estado de sessão que a guarda lê; sempre com sessão iniciada. */
const auth = {
  isAuthenticated: true,
  isLoading: false,
  accessToken: "a.b.c",
  refreshAccessToken: vi.fn(async () => "a.b.c"),
};

vi.mock("@/hooks/auth/useAuth", () => ({ useAuth: () => auth }));
// A marca de "já houve sessão neste browser" decide só o momento do desenho;
// com ela a guarda espera pela decisão em vez de mostrar o formulário.
vi.mock("../lib/sessionHint", () => ({ hasSessionHint: () => true }));
vi.mock("../lib/onboardingLock", () => ({ onboardingActiveElsewhere: () => false }));

/** Resolve-se à mão, para o login poder acontecer a meio do pedido. */
let soltarPerfil: (() => void) | null = null;

/**
 * Desenha a guarda com um destino visível, para se saber se ela navegou.
 */
async function montar(): Promise<void> {
  const { default: PublicRoute } = await import("../components/auth/PublicRoute");
  const Wrapper = ({ children }: { children: ReactNode }) => <>{children}</>;
  render(
    <MemoryRouter initialEntries={["/login"]}>
      <Routes>
        <Route element={<PublicRoute />}>
          <Route path="/login" element={<Wrapper>formulário</Wrapper>} />
        </Route>
        <Route path="/onboarding" element={<Wrapper>a guarda navegou</Wrapper>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("o redireccionamento da guarda das rotas públicas", () => {
  beforeEach(() => {
    vi.resetModules();
    vi.stubGlobal(
      "fetch",
      vi.fn(
        () =>
          new Promise<Response>((resolve) => {
            soltarPerfil = () =>
              resolve(
                new Response(JSON.stringify({ onboarding_completed: false }), { status: 200 }),
              );
          }),
      ),
    );
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    soltarPerfil = null;
  });

  it("cede a vez quando o login acontece a meio do pedido do perfil", async () => {
    const { beginLoginTransition, endLoginTransition } = await import("../lib/loginTransition");
    endLoginTransition();

    await montar();
    // O pedido do perfil já partiu, com o travão desligado.
    await waitFor(() => expect(soltarPerfil).not.toBeNull());

    // O login é aceite agora: é esta a janela que a primeira verificação,
    // sozinha, não cobre.
    beginLoginTransition();
    soltarPerfil?.();

    // A guarda não navega: quem leva o aluno ao destino é o AuthHome.
    await waitFor(() => expect(screen.queryByText("formulário")).not.toBeNull());
    expect(screen.queryByText("a guarda navegou")).toBeNull();
    endLoginTransition();
  });

  it("redirecciona quando não há login a decorrer", async () => {
    const { endLoginTransition } = await import("../lib/loginTransition");
    endLoginTransition();

    await montar();
    await waitFor(() => expect(soltarPerfil).not.toBeNull());
    soltarPerfil?.();

    // Sem travão, a guarda continua a fazer o que sempre fez.
    await waitFor(() => expect(screen.queryByText("a guarda navegou")).not.toBeNull());
  });
});

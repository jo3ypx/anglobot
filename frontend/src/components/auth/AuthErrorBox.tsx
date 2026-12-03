/**
 * src/components/auth/AuthErrorBox.tsx
 *
 * A caixa de erro geral dos formulários de autenticação: registo, entrada,
 * segundo passo, reenvio da confirmação e as duas páginas da reposição de
 * password.
 *
 * Ela vive por cima do formulário, e os formulários são altos — o do registo
 * tem endereço, password, confirmação, termos e desafio anti-robô. Submeter
 * com o ecrã a meio deixava o aviso fora da vista: a página não reagia ao
 * clique em lado nenhum que se estivesse a olhar, e a razão estava lá em cima.
 *
 * Por isso a caixa faz duas coisas ao aparecer:
 *
 *  - **traz-se à vista**, com `scrollIntoView`, respeitando *reduzir
 *    movimento* — com a preferência ligada o salto é instantâneo em vez de
 *    deslizado;
 *  - **recebe o foco** (`tabIndex={-1}`), o que a anuncia a quem usa leitor de
 *    ecrã e põe o Tab seguinte no princípio do formulário, e não onde estava.
 *
 * O `role="alert"` sozinho não chegava: anuncia o texto, mas não mexe no ecrã
 * de quem vê, e uma mensagem repetida não é anunciada outra vez porque o
 * elemento não é remontado. A `key` do texto resolve isso — mudando a
 * mensagem, o elemento é novo e volta a ser anunciado.
 */
import React, { useEffect, useRef } from "react";

/** Props da `AuthErrorBox`. */
interface AuthErrorBoxProps {
  /** A mensagem a mostrar; vazia ou nula não desenha nada. */
  message: string | null | undefined;
}

/** Desenha o aviso, traz-se à vista e recebe o foco quando aparece. */
export const AuthErrorBox: React.FC<AuthErrorBoxProps> = ({ message }) => {
  const boxRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!message) return;
    const box = boxRef.current;
    if (!box) return;
    const reducedMotion =
      typeof window !== "undefined" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    box.scrollIntoView({
      behavior: reducedMotion ? "auto" : "smooth",
      block: "center",
    });
    // `preventScroll`: o salto acima já pôs a caixa no sítio certo, e o foco
    // não deve voltar a deslocar a página.
    box.focus({ preventScroll: true });
  }, [message]);

  if (!message) return null;

  return (
    <div
      key={message}
      ref={boxRef}
      role="alert"
      tabIndex={-1}
      className="auth-error-box focus:outline-none focus-visible:ring-4 focus-visible:ring-red-500/30"
    >
      {message}
    </div>
  );
};

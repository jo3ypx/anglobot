/**
 * src/components/common/RouteErrorBoundary.tsx
 *
 * Apanha o que rebente ao montar uma página e desenha uma mensagem no lugar
 * dela, em vez de deixar o React desmontar a árvore e ficar o ecrã em branco.
 *
 * O caso que obriga a isto é o pedaço de código de uma página que não chega:
 * as páginas de trás da autenticação são carregadas quando a rota é aberta
 * (App.tsx), e sem rede o `import()` rejeita. Um `React.lazy` que rejeita
 * lança durante o render, e sem uma barreira acima dele não há nada a apanhar
 * a excepção.
 *
 * A barreira vive no pedaço inicial, e as duas chaves que mostra
 * (`networkError` e `retry`) estão numa área de textos que viaja com ele
 * (i18n/common/common.ts), por isso continua a funcionar quando o que falhou
 * foi precisamente o resto.
 *
 * O botão recarrega a página: um pedaço que falhou fica marcado como falhado
 * no módulo, e voltar a pedi-lo dentro da mesma sessão devolve o mesmo erro.
 *
 * `translate` em vez do `useTranslation`: isto é um componente de classe, que
 * é a única forma de apanhar um erro de render em React, e não pode usar
 * hooks. O `translate` lê a língua activa no momento da chamada.
 */
import React from "react";
import { useLocation } from "react-router-dom";
import { translate } from "../../i18n/translate";

/** O que a barreira precisa de receber. */
interface RouteErrorBoundaryProps {
  /** A página, ou o que a for desenhar. */
  children: React.ReactNode;
  /** O caminho actual, que é o que limpa o estado de falha ao mudar. */
  pathname: string;
}

/** Houve um erro por baixo? */
interface RouteErrorBoundaryState {
  /** true depois de uma excepção, enquanto a mensagem estiver no ecrã. */
  failed: boolean;
  /** O caminho a que o estado de falha pertence. */
  pathname: string;
}

/** Apanha a excepção e desenha a mensagem. */
class ErrorBoundary extends React.Component<
  RouteErrorBoundaryProps,
  RouteErrorBoundaryState
> {
  constructor(props: RouteErrorBoundaryProps) {
    super(props);
    this.state = { failed: false, pathname: props.pathname };
  }

  /** Passa o componente para o estado de falha quando algo rebenta abaixo. */
  static getDerivedStateFromError(): Pick<RouteErrorBoundaryState, "failed"> {
    return { failed: true };
  }

  /**
   * Limpa a falha quando o caminho muda, mantendo o componente montado.
   *
   * É aqui e não numa `key` nova: uma chave que acompanhe o caminho faz o
   * React descartar e refazer tudo o que está por baixo a cada navegação — a
   * barreira é a primeira coisa dentro do BrowserRouter (App.tsx), por isso
   * por baixo dela está a árvore de rotas inteira e o estado dos providers
   * montados dentro das rotas, como o OnboardingProvider
   * (context/OnboardingContext.tsx).
   */
  static getDerivedStateFromProps(
    props: RouteErrorBoundaryProps,
    state: RouteErrorBoundaryState,
  ): RouteErrorBoundaryState | null {
    if (props.pathname === state.pathname) return null;
    return { failed: false, pathname: props.pathname };
  }

  /**
   * Deixa o erro no registo do browser. Sem isto a excepção era engolida e
   * quem fosse diagnosticar não tinha por onde começar.
   */
  componentDidCatch(error: Error) {
    console.error("[RouteErrorBoundary]", error);
  }

  render() {
    if (!this.state.failed) return this.props.children;

    return (
      <div
        role="alert"
        className="flex min-h-screen w-full flex-col items-center justify-center gap-6 p-8 text-center"
      >
        <p className="max-w-md text-lg font-medium text-white">
          {translate("networkError")}
        </p>
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="min-h-11 min-w-11 rounded-2xl border border-white/40 bg-white/5 px-8 py-3 text-xs font-black uppercase tracking-[0.2em] text-white transition-colors hover:bg-white/10"
        >
          {translate("retry")}
        </button>
      </div>
    );
  }
}

/**
 * A barreira, com o caminho actual.
 *
 * O caminho entra por propriedade: o estado de falha de um componente de
 * classe não se limpa sozinho ao navegar, e é a mudança desta propriedade que
 * o repõe sem desmontar o que a barreira contém.
 */
export const RouteErrorBoundary: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const location = useLocation();
  return (
    <ErrorBoundary pathname={location.pathname}>{children}</ErrorBoundary>
  );
};

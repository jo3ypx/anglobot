/**
 * src/context/AuthContext.tsx
 *
 * Provider da autenticação: access token em memória, refresh pelo cookie
 * httpOnly (com um único pedido de refresh de cada vez), login com 2FA,
 * logout e verificação periódica da sessão.
 *
 * **Só o botão de sair termina a sessão.** Uma renovação que não obtenha
 * resposta utilizável — rede em baixo, 500, corpo ilegível — insiste e deixa a
 * sessão intacta; só um 401, em que o servidor recebeu o token e o recusou,
 * conta como sessão acabada. É o que faz um recarregamento da página nunca
 * expulsar ninguém.
 */
import {
  useCallback,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import {
  getProfileLanguage,
  setProfileLanguage,
  setLearningVariant,
  type RawLanguageChoice,
} from "../i18n/language";
import { apiFetch } from "../lib/api";
import { announceAuthChange } from "../lib/tabSync";
import { markIntentionalLogout } from "../lib/intentionalLogout";
import { AuthContext } from "./authContextObject";
import { AuthRequestError } from "../lib/authRequestError";
import { readApiError } from "../lib/apiErrors";
import { clearLocalStorageKeepingAuthLanguage } from "../pages/auth/authLanguageStorage";
import { forgetSession, rememberSession } from "../lib/sessionHint";

/* ─── CONSTANTS ────────────────────────────────────────────────────────────── */

// Singleton de refresh — garante que só um pedido de refresh corre de cada vez.
// Se já há um refresh em curso, os outros esperam pelo mesmo resultado.
let _refreshPromise: Promise<string | null> | null = null;

/**
 * Desfecho de um pedido de renovação.
 *
 * A distinção entre `rejected` e `unavailable` é o que impede um problema
 * passageiro de terminar a sessão. Só o `rejected` — o servidor recebeu o
 * token e recusou-o — é definitivo; um cabo desligado, um 500 ou uma resposta
 * ilegível deixam a sessão onde está e a tentativa seguinte resolve.
 */
type RefreshOutcome =
  | { kind: "ok"; access: string; userId: number | null }
  | { kind: "rejected" }
  | { kind: "unavailable" };

/** Tentativas e espera entre elas, em ms, para os desfechos `unavailable`. */
const REFRESH_BACKOFF_MS = [1000, 2000, 4000, 8000];

/**
 * Espera, em ms, antes de repetir uma renovação que o servidor recusou.
 *
 * Um 401 na renovação nem sempre quer dizer que a sessão acabou. Com
 * `ROTATE_REFRESH_TOKENS` e `BLACKLIST_AFTER_ROTATION` ligados, dois
 * separadores a renovar ao mesmo tempo fazem o segundo chegar com o token
 * que o primeiro acabou de rodar, e esse leva 401 — mas o cookie no browser
 * **já é o novo**, porque o servidor não o apaga nas renovações falhadas.
 * Uma segunda tentativa com esse cookie passa.
 *
 * Sem esta repetição, o separador que perde a corrida termina a sessão dos
 * dois e apaga o sessionStorage, incluindo a configuração inicial a meio. A
 * espera é curta de propósito: é só o tempo de a resposta do outro separador
 * ter gravado o cookie.
 */
const REFRESH_REJECTED_RETRY_MS = 400;

/* ─── TYPES ────────────────────────────────────────────────────────────────── */

/** Quem está autenticado neste separador, e se isso já se sabe. */
interface AuthState {
  /** Id da conta, lido do access token; null sem sessão. */
  userId: number | null;
  /** O access token, só em memória; null sem sessão. */
  accessToken: string | null;
  /** true com um access token válido em mãos. */
  isAuthenticated: boolean;
  /** true enquanto a reposição da sessão ao carregar a página decorre. */
  isLoading: boolean;
}

/** O que o provider dá a quem consome o contexto da autenticação. */
export interface AuthContextType extends AuthState {
  /** true quando a sessão caducou e o aviso deve aparecer. */
  sessionExpired: boolean;
  /**
   * Autentica com as credenciais e devolve os tokens ou o pedido de 2FA.
   *
   * @param identifier Nome de utilizador ou email.
   * @param password A password da conta.
   * @param hcaptchaToken Prova do captcha, quando o servidor a exige.
   */
  login: (
    identifier: string,
    password: string,
    hcaptchaToken?: string,
  ) => Promise<LoginResult>;
  /**
   * Fecha um login que ficou à espera do segundo passo.
   *
   * @param twoFactorToken O token intermédio devolvido pelo login.
   * @param code O código de seis dígitos da app autenticadora.
   */
  completeTwoFactorLogin: (
    twoFactorToken: string,
    code: string,
  ) => Promise<string>;
  /** Assume uma sessão já emitida noutro sítio, como no registo. */
  loginWithTokens: (access: string, userId: number) => void;
  /** Termina a sessão e limpa o que ficou guardado no browser. */
  logout: () => Promise<void>;
  /** Pede um access token novo pelo cookie; null quando a sessão já não serve. */
  refreshAccessToken: () => Promise<string | null>;
}

// Resultado do login: tokens emitidos, ou 2FA pendente. Com 2FA activo, POST
// /api/token/ devolve {two_factor_required, two_factor_token}; o token
// intermédio dura 5 minutos e só prova que a password foi validada, sem dar
// acesso.
export type LoginResult =
  | { status: "success"; accessToken: string }
  | { status: "two_factor_required"; twoFactorToken: string };

/* ─── HELPERS ──────────────────────────────────────────────────────────────── */

/** O id da conta guardado no access token; null se o token não se ler. */
function userIdFromToken(token: string): number | null {
  try {
    const payload = JSON.parse(atob(token.split(".")[1]));
    return payload.user_id ?? null;
  } catch {
    return null;
  }
}

/** Faz um pedido de renovação e classifica o que aconteceu. */
async function requestRefresh(): Promise<RefreshOutcome> {
  let res: Response;
  try {
    res = await apiFetch("/api/auth/refresh/", { method: "POST" });
  } catch {
    // Não houve resposta: rede em baixo, servidor em baixo, pedido cortado.
    return { kind: "unavailable" };
  }

  if (res.status === 401) return { kind: "rejected" };
  if (!res.ok) return { kind: "unavailable" };

  try {
    const data = await res.json();
    if (typeof data?.access !== "string") return { kind: "unavailable" };
    return {
      kind: "ok",
      access: data.access,
      userId: data.user_id ?? userIdFromToken(data.access),
    };
  } catch {
    return { kind: "unavailable" };
  }
}

/**
 * Repete a renovação enquanto o desfecho for `unavailable`, com esperas
 * crescentes, e repete **uma vez** uma recusa, pela razão explicada em
 * `REFRESH_REJECTED_RETRY_MS`. Só uma segunda recusa é definitiva.
 */
async function refreshWithRetries(waits: number[]): Promise<RefreshOutcome> {
  let outcome = await requestRefresh();
  for (const wait of waits) {
    if (outcome.kind !== "unavailable") break;
    await new Promise((resolve) => setTimeout(resolve, wait));
    outcome = await requestRefresh();
  }
  if (outcome.kind === "rejected") {
    await new Promise((resolve) => setTimeout(resolve, REFRESH_REJECTED_RETRY_MS));
    outcome = await requestRefresh();
  }
  return outcome;
}

/* ─── LANGUAGE HELPER ────────────────────────────────────────────────────────── */

/**
 * Põe a interface na língua e na variante da conta, lidas do perfil. Usado
 * logo a seguir a um login e à reposição da sessão.
 */
async function applyProfileLanguage(accessToken: string): Promise<void> {
  try {
    const res = await apiFetch("/api/auth/me/", { token: accessToken });
    if (!res.ok) return;
    const data = await res.json();
    // A interface segue `ui_language`, e não a língua materna: são duas
    // escolhas independentes desde o primeiro passo do onboarding, onde o
    // aluno diz qual é a sua língua e, a seguir, se quer a aplicação nela.
    const lang = data.ui_language as RawLanguageChoice | null;
    setProfileLanguage(lang ?? null);
    // A mesma resposta traz a variante activa, que decide entre en-GB e en-US
    // quando a interface está em inglês.
    const variant = data.active_variant as "UK" | "US" | undefined;
    if (variant) setLearningVariant(variant);
  } catch {
    // Sem resposta, a língua da interface fica como estava.
  }
}

/* ─── PROVIDER ─────────────────────────────────────────────────────────────── */

/** Guarda a sessão e dá a toda a app o que ela precisa para se autenticar. */
export const AuthProvider = ({ children }: { children: ReactNode }) => {
  // O access token só existe em memória (nunca em localStorage nem num cookie
  // legível). O refresh token está num cookie httpOnly gerido pelo backend, que
  // o JavaScript não consegue ler.
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [userId, setUserId] = useState<number | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [sessionExpired, setSessionExpired] = useState(false);

  /* ─── REPOSIÇÃO DA SESSÃO AO MONTAR ──────────────────────────────────────── */
  // Ao carregar a página, pede um access token novo com o cookie httpOnly.
  // O browser envia o cookie sozinho; não é preciso token nenhum em JS.
  //
  // É este efeito que corre quando o utilizador recarrega a página, e por isso
  // ele nunca termina a sessão: perante uma falha passageira insiste, e perante
  // uma recusa do servidor limita-se a ficar sem token, sem apagar nada do que
  // está guardado. Quem termina a sessão é o botão de sair.
  useEffect(() => {
    const rehydrate = async () => {
      // Usar o mesmo singleton de refresh para evitar race conditions
      // com componentes que chamam refreshAccessToken antes do rehydrate terminar
      if (_refreshPromise) {
        await _refreshPromise;
        setIsLoading(false);
        return;
      }

      _refreshPromise = (async () => {
        const outcome = await refreshWithRetries(REFRESH_BACKOFF_MS);
        if (outcome.kind !== "ok") {
          // Só o "rejected" é definitivo: o servidor recebeu o token e
          // recusou-o, e a marca de lib/sessionHint.ts deixa de corresponder
          // a uma sessão. É a única coisa que este caminho apaga; o resto do
          // que está guardado fica. Um "unavailable" não mexe em nada.
          if (outcome.kind === "rejected") forgetSession();
          return null;
        }
        setAccessToken(outcome.access);
        setUserId(outcome.userId);
        rememberSession();
        await applyProfileLanguage(outcome.access);
        return outcome.access;
      })().finally(() => {
        _refreshPromise = null;
        setIsLoading(false);
      });

      await _refreshPromise;
    };

    rehydrate();
  }, []);

  /* ─── LOGIN ──────────────────────────────────────────────────────────────── */
  /* ─── Aplica um login bem sucedido ao estado (partilhado entre login()
     normal e completeTwoFactorLogin(), que chegam aqui a partir de dois
     endpoints diferentes mas terminam da mesma forma). ─────────────────── */
  const applySuccessfulLogin = useCallback(
    async (accessToken: string, userIdFromBody?: number) => {
      setAccessToken(accessToken);
      setUserId(userIdFromBody ?? userIdFromToken(accessToken));
      setSessionExpired(false);
      rememberSession();
      await applyProfileLanguage(accessToken);
      return accessToken;
    },
    [],
  );

  const login = useCallback(
    async (
      identifier: string,
      password: string,
      hcaptchaToken?: string,
    ): Promise<LoginResult> => {
      // POST /api/token/ (CookieTokenObtainPairView): verifica o hCaptcha,
      // valida as credenciais (username ou email), exige email verificado e
      // grava o refresh token num cookie httpOnly. Devolve { access, user_id }
      // ou, com 2FA activo, { two_factor_required, two_factor_token } (ver
      // completeTwoFactorLogin).
      const res = await apiFetch("/api/token/", {
        method: "POST",
        json: {
          username: identifier,
          password,
          hcaptcha_token: hcaptchaToken ?? "",
        },
      });

      if (!res.ok) {
        // O bloqueio do django-axes (429) responde sem corpo JSON.
        const body = await readApiError(res);
        throw new AuthRequestError(body.code ?? (res.status === 429 ? "throttled" : undefined));
      }

      const data = await res.json();

      if (data.two_factor_required) {
        return { status: "two_factor_required", twoFactorToken: data.two_factor_token };
      }

      const accessToken: string = data.access;
      await applySuccessfulLogin(accessToken, data.user_id);
      return { status: "success", accessToken };
    },
    [applySuccessfulLogin],
  );

  /* ─── 2º passo do login com 2FA — ver views/account/two_factor.py:
     two_factor_login_verify_view. Mesmo formato de resposta que o login
     normal (access no corpo, refresh no cookie httpOnly). ───────────────── */
  const completeTwoFactorLogin = useCallback(
    async (twoFactorToken: string, code: string): Promise<string> => {
      const res = await apiFetch("/api/auth/2fa/login-verify/", {
        method: "POST",
        json: { two_factor_token: twoFactorToken, code },
      });

      if (!res.ok) {
        const body = await readApiError(res);
        throw new AuthRequestError(body.code ?? (res.status === 429 ? "throttled" : undefined));
      }

      const data = await res.json();
      return applySuccessfulLogin(data.access, data.user_id);
    },
    [applySuccessfulLogin],
  );

  /* ─── LOGIN WITH TOKENS ──────────────────────────────────────────────────── */
  // Usado depois do registo: o cookie de refresh já foi gravado pela resposta do
  // backend, só falta guardar o access token em memória.
  const loginWithTokens = useCallback((access: string, uid: number) => {
    setAccessToken(access);
    setUserId(uid);
    rememberSession();
  }, []);

  /* ─── LOGOUT ─────────────────────────────────────────────────────────────── */
  const logout = useCallback(async () => {
    // 1. Invalida o refresh token no backend e apaga o cookie.
    try {
      await apiFetch("/api/auth/logout/", { method: "POST" });
    } catch {
      // O estado local é limpo mesmo que o pedido falhe.
    }

    // 2. Limpa o estado em memória, guardando antes a língua da interface,
    // que o ecrã de login mantém.
    const interfaceLanguage = getProfileLanguage();
    setAccessToken(null);
    setUserId(null);
    setProfileLanguage(null);

    // 3. Limpa sessionStorage (dados do onboarding, estados das avaliações).
    try {
      sessionStorage.clear();
    } catch {
      /* silent */
    }

    // 4. Limpa o localStorage (a marca de onboarding activo e o resto), menos a
    // língua das páginas de autenticação, que fica a da conta que saiu.
    clearLocalStorageKeepingAuthLanguage(interfaceLanguage);

    // 5. Marca o logout como intencional, para o ProtectedRoute não mostrar o
    // aviso de saída, e avisa os outros separadores deste browser, que de outro
    // modo ficariam com ecrãs de uma conta já terminada (lib/tabSync.ts).
    markIntentionalLogout();
    announceAuthChange("logged-out");

    // 6. Recarrega a página em /login com window.location.replace: descarta todo
    // o estado React e tira as páginas autenticadas do histórico.
    window.location.replace("/login");
  }, []);

  /* ─── REFRESH ACCESS TOKEN ───────────────────────────────────────────────── */
  // Só uma recusa do servidor — 401, o token foi recebido e não serve — termina
  // a sessão. Rede em baixo, 500 ou resposta ilegível deixam o access token
  // onde está e a chamada seguinte tenta outra vez.
  const refreshAccessToken = useCallback(async (): Promise<string | null> => {
    // Se já há um refresh em curso, reutilizar o mesmo promise
    // evita race conditions com ROTATE_REFRESH_TOKENS=True
    if (_refreshPromise) return _refreshPromise;

    _refreshPromise = (async () => {
      const outcome = await refreshWithRetries(REFRESH_BACKOFF_MS);

      if (outcome.kind === "ok") {
        setAccessToken(outcome.access);
        setUserId(outcome.userId);
        setSessionExpired(false);
        return outcome.access;
      }

      if (outcome.kind === "unavailable") {
        // Sem resposta utilizável. A sessão fica intacta.
        return null;
      }

      // O servidor recusou o token: a sessão acabou mesmo.
      // A língua da interface é a excepção: fica. Ou é a da conta que
      // expirou, ou é a que o visitante escolheu no selector das páginas
      // de autenticação, e essa é dele e não da sessão. É a mesma língua
      // que o clearLocalStorageKeepingAuthLanguage guarda abaixo.
      const interfaceLanguage = getProfileLanguage();
      setSessionExpired(true);
      // A marca de lib/sessionHint.ts sai com o
      // clearLocalStorageKeepingAuthLanguage() abaixo, que limpa o
      // localStorage todo menos a língua.
      setAccessToken(null);
      setUserId(null);
      try {
        sessionStorage.clear();
      } catch {
        /* silent */
      }
      clearLocalStorageKeepingAuthLanguage(interfaceLanguage);
      return null;
    })().finally(() => {
      // Limpar o singleton após conclusão para permitir refreshes futuros
      _refreshPromise = null;
    });

    return _refreshPromise;
  }, []);

  /* ─── POLLING DE SESSÃO ─────────────────────────────────────────────────── */
  // Verifica a sessão a cada 60 segundos (detecta, por exemplo, um logout noutro
  // separador ou a limpeza dos cookies). Usa refreshAccessToken, com o mesmo
  // singleton do resto da app: com ROTATE_REFRESH_TOKENS e
  // BLACKLIST_AFTER_ROTATION, dois refresh em paralelo fariam um deles falhar
  // com a sessão válida. Só uma recusa do servidor marca sessionExpired, e aí o
  // ProtectedRoute/OnboardingLayout redirecciona para /login; uma resposta
  // inutilizável — sem rede, ou 5xx — deixa a sessão intacta e espera pela
  // passagem seguinte.
  useEffect(() => {
    if (!isLoading && accessToken === null) return;

    const POLL_INTERVAL = 60_000;

    const poll = async () => {
      await refreshAccessToken();
    };

    const interval = setInterval(poll, POLL_INTERVAL);
    return () => clearInterval(interval);
  }, [isLoading, accessToken, refreshAccessToken]);

  /* ─── DERIVED ────────────────────────────────────────────────────────────── */
  const isAuthenticated = accessToken !== null && userId !== null;

  return (
    <AuthContext.Provider
      value={{
        userId,
        accessToken,
        isAuthenticated,
        isLoading,
        sessionExpired,
        login,
        completeTwoFactorLogin,
        loginWithTokens,
        logout,
        refreshAccessToken,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

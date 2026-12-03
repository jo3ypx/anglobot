/**
 * src/lib/api.ts
 *
 * Camada base de comunicação com o backend AngloBot.
 *
 * Contém:
 *   - API_BASE_URL: prefixo dos pedidos ao backend;
 *   - prefixos das pastas de media;
 *   - buildAuthHeader: valor do cabeçalho Authorization;
 *   - apiFetch: fetch com JSON e autenticação.
 *
 * Uso:
 *   import { API_BASE_URL, apiFetch } from "@/lib/api";
 *
 *   // Pedido simples
 *   const res = await apiFetch("/api/auth/me/", { token });
 *
 *   // Com opções
 *   const res = await apiFetch("/api/progress/init/", {
 *     token,
 *     method: "POST",
 *     body: JSON.stringify({ variant: "UK" }),
 *   });
 */

import { reportNetworkFailure, reportNetworkSuccess } from "./connection";

// ─── BASE URL ─────────────────────────────────────────────────────────────────
// Em desenvolvimento, o Vite proxy redireciona /api/* para o Django (porta 8000).
// O VITE_API_BASE_URL deve estar vazio em dev (usa o proxy) ou apontar para o
// backend real em produção (ex: https://api.anglobot.app).
//
// ⚠️ Se VITE_API_BASE_URL=http://localhost:5173 (aponta para o próprio Vite),
// os pedidos vão para o proxy correctamente — mas o valor ideal em dev é
// deixar a variável vazia ("") para que o URL seja relativo (/api/...).
export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") ?? "";

// ─── MEDIA PATHS ──────────────────────────────────────────────────────────────
// Prefixos dos ficheiros de media servidos pelo backend (imagens/áudio dos
// exames, lições e progress checks). Usar sempre com API_BASE_URL:
//   `${API_BASE_URL}${LESSON_MEDIA_PATH}/${ficheiro}`
export const EXAM_MEDIA_PATH = "/exam-media";
// Imagens e áudio das lições do roadmap.
export const LESSON_MEDIA_PATH = "/roadmap-media/lesson";
// Imagens e áudio dos Progress Checks.
export const PROGRESS_CHECK_MEDIA_PATH = "/roadmap-media/progress-check";
// Ficheiros de apoio dos exercícios do banco do Practice (áudio dos listenings):
//   `${API_BASE_URL}${PRACTICE_MEDIA_PATH}/${media_folder}/${ficheiro}`
export const PRACTICE_MEDIA_PATH = "/roadmap-media/practice";

// ─── AUTH HEADER ──────────────────────────────────────────────────────────────
// Constrói o header Authorization a partir de um token Bearer.
// Devolve string vazia se não houver token — os pedidos sem auth
// são tratados pelo backend (401 → o AuthContext faz refresh).
function buildAuthHeader(token: string | null | undefined): string {
  return token ? `Bearer ${token}` : "";
}

// ─── API FETCH ────────────────────────────────────────────────────────────────
// Wrapper autenticado sobre fetch. Adiciona automaticamente:
//   - Authorization header se token disponível
//   - Content-Type: application/json (quando não é FormData)
//   - credentials: "include" (para o cookie httpOnly do refresh token)
//
// Não faz refresh automático — isso é responsabilidade do AuthContext.
// Os hooks chamam refreshAccessToken() antes de apiFetch se necessário.

/** As opções do fetch do browser, menos o `body`, que é redefinido abaixo. */
export interface ApiFetchOptions extends Omit<RequestInit, "body"> {
  /** Token Bearer; sem ele o pedido segue sem header Authorization. */
  token?: string | null;
  /** Corpo já pronto (FormData, texto, Blob). Exclusivo com `json`. */
  body?: BodyInit | null;
  /** Valor a enviar como JSON; é passado por `JSON.stringify` e ocupa o lugar de `body`. */
  json?: unknown;
}

/**
 * Faz o pedido a `${API_BASE_URL}${path}` com os headers montados acima.
 * Devolve a resposta tal como veio, sem a ler nem lançar por códigos de erro:
 * quem chama é que decide o que fazer com um 401 ou um 403.
 *
 * Pelo caminho regista o estado da ligação (lib/connection.ts), que é o que
 * alimenta o aviso de rede em baixo. Uma resposta que chega conta como rede de
 * pé, seja qual for o estado HTTP; só um `fetch` que rejeita conta como falha.
 * O erro é relançado tal e qual: quem chama continua a tratá-lo como antes.
 */
export async function apiFetch(
  path: string,
  options: ApiFetchOptions = {},
): Promise<Response> {
  const { token, json, body, headers: extraHeaders, ...rest } = options;

  const isFormData = body instanceof FormData;

  // Construir headers
  const headers: Record<string, string> = {};

  // Content-Type: só definir se não for FormData
  // (FormData define o seu próprio boundary automaticamente)
  if (!isFormData) {
    headers["Content-Type"] = "application/json";
  }

  // Authorization
  const auth = buildAuthHeader(token);
  if (auth) {
    headers["Authorization"] = auth;
  }

  // Headers adicionais do caller
  if (extraHeaders) {
    Object.assign(headers, extraHeaders);
  }

  // Body: json shorthand ou body directo
  const resolvedBody: BodyInit | null | undefined =
    json !== undefined ? JSON.stringify(json) : body;

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      credentials: "include",
      ...rest,
      headers,
      body: resolvedBody,
    });
    reportNetworkSuccess();
    return response;
  } catch (error) {
    // Um pedido cancelado de propósito (AbortController) não é falha de rede:
    // foi o ecrã a fechar ou o componente a desmontar.
    if (!(error instanceof DOMException && error.name === "AbortError")) {
      reportNetworkFailure();
    }
    throw error;
  }
}

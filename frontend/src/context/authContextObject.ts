/**
 * src/context/authContextObject.ts
 *
 * Objecto de contexto de autenticação (createContext), separado do
 * AuthProvider (context/AuthContext.tsx) e do hook useAuth
 * (hooks/auth/useAuth.ts), que o consomem ambos. AuthContextType fica
 * declarado em AuthContext.tsx.
 */
import { createContext } from "react";
import type { AuthContextType } from "./AuthContext";

/**
 * O contexto lido pelo useAuth. Começa em `undefined`, e é esse valor que
 * distingue um componente dentro do AuthProvider de um componente fora dele:
 * o useAuth lança erro quando o encontra.
 */
export const AuthContext = createContext<AuthContextType | undefined>(
  undefined,
);

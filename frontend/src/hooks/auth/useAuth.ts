/**
 * src/hooks/auth/useAuth.ts
 *
 * Hook de acesso ao contexto de autenticação, num ficheiro separado do
 * AuthProvider (context/AuthContext.tsx).
 */
import { useContext } from "react";
import type { AuthContextType } from "../../context/AuthContext";
import { AuthContext } from "../../context/authContextObject";

/**
 * Devolve o contexto de autenticação e lança erro se for chamado fora do
 * AuthProvider, em vez de devolver `undefined` e deixar o erro aparecer mais
 * à frente como um acesso a propriedade de indefinido.
 */
export const useAuth = (): AuthContextType => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside an AuthProvider");
  return ctx;
};
